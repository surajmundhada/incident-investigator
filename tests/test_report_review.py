import copy

import pytest
from investigator.agent.contracts import AgentState, Limits, ReportDraft, validate_references
from investigator.agent.review import report_review_flags
from investigator.agent.workflow import Investigator

REF = {"evidence_id": "a" * 32, "record_index": 0}


def source(records):
    return [
        {
            "id": "a" * 32,
            "source": "snapshot_log_adapter",
            "availability": "available",
            "records": records,
        }
    ]


def draft(text="Payment returned HTTP 503.", hypotheses=None):
    return ReportDraft.model_validate(
        {
            "summary": "Observed request behavior.",
            "observations": [{"text": text, "references": [REF]}],
            "hypotheses": hypotheses or [],
            "missing_evidence": [],
            "suggested_checks": [],
            "conclusion": "inconclusive",
        }
    )


def hypothesis(text, service="payment"):
    return {"explanation": text, "service": service, "supporting": [REF]}


def test_named_service_requires_direct_evidence_even_if_status_exists_elsewhere():
    evidence = source(
        [{"service": "payment", "status_code": 200}, {"service": "inventory", "status_code": 200}]
    )
    report = draft("Inventory returned HTTP 200.")
    with pytest.raises(ValueError, match="named-service"):
        validate_references(report, evidence, {"payment", "inventory"})
    report.observations[0].references[0].record_index = 1
    validate_references(report, evidence, {"payment", "inventory"})


def test_compound_hypothesis_cannot_borrow_inventory_citation_from_another_field():
    evidence = source(
        [{"service": "payment", "status_code": 503}, {"service": "inventory", "status_code": 200}]
    )
    report = draft(
        hypotheses=[hypothesis("Payment returned HTTP 503 while inventory returned 200.")]
    )
    report.observations.append(
        type(report.observations[0]).model_validate(
            {"text": "Inventory returned HTTP 200.", "references": [{**REF, "record_index": 1}]}
        )
    )
    with pytest.raises(ValueError, match="named-service"):
        validate_references(report, evidence, {"payment", "inventory"})
    report.hypotheses[0].supporting.append(
        type(report.hypotheses[0].supporting[0]).model_validate({**REF, "record_index": 1})
    )
    validate_references(report, evidence, {"payment", "inventory"})


def test_dependency_status_is_not_the_callers_own_response_status():
    evidence = source([{"service": "checkout", "dependency": "payment", "status_code": 503}])
    with pytest.raises(ValueError, match="named-service"):
        validate_references(draft("Checkout returned HTTP 503."), evidence, {"checkout", "payment"})
    validate_references(draft("Payment returned HTTP 503."), evidence, {"checkout", "payment"})
    validate_references(draft("Checkout logged HTTP 503."), evidence, {"checkout", "payment"})
    with pytest.raises(ValueError, match="named-service"):
        validate_references(draft("Payment logged HTTP 503."), evidence, {"checkout", "payment"})


def test_service_id_prefix_does_not_match_a_different_hyphenated_service():
    validate_references(
        draft("Payment-api returned HTTP 503."),
        source([{"service": "payment-api", "status_code": 503}]),
        {"payment", "payment-api"},
    )


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Short duration rules out a timeout.", True),
        ("Short duration cannot rule out a timeout.", False),
        ("Payment returned HTTP 503; timeout evidence is missing.", False),
    ],
)
def test_timeout_review_hint_does_not_turn_negated_exclusion_into_a_claim(text, expected):
    flags = report_review_flags(draft(text), source([{"service": "payment", "status_code": 503}]))
    assert any(r["code"] == "timeout_exclusion_needs_review" for r in flags) == expected


def test_successful_but_slow_hypothesis_is_flagged_not_rejected_or_rewritten():
    evidence = source(
        [{"service": "payment", "status_code": 200, "level": "INFO", "duration_ms": 5000}]
    )
    before = copy.deepcopy(evidence)
    report = draft(
        "Payment returned HTTP 200.",
        [hypothesis("Payment latency may be abnormal; the target latency is unknown.")],
    )
    validate_references(report, evidence, {"payment"})
    flags = report_review_flags(report, evidence)
    assert flags[0]["code"] == "successful_status_hypothesis_needs_review"
    assert flags[0]["field"] == "hypotheses.0"
    assert evidence == before
    assert len(report.hypotheses) == 1


def test_failed_status_hypothesis_is_not_flagged_as_success_only():
    report = draft(hypotheses=[hypothesis("Payment returned HTTP 503; the trigger is unknown.")])
    assert (
        report_review_flags(
            report, source([{"service": "payment", "status_code": 503, "level": "ERROR"}])
        )
        == []
    )


def test_saved_report_carries_code_owned_review_policy_and_findings():
    report = draft(
        "Payment returned HTTP 200.",
        [hypothesis("Payment may be slow; no latency objective was supplied.")],
    )
    state = AgentState(
        provider_id="groq:test",
        provider_origin="groq",
        prompt_hash="b" * 64,
        limits=Limits(),
        started_at=1.0,
        draft=report,
        phase="done",
        termination_reason="report_completed",
    )
    saved = Investigator.report(
        state, source([{"service": "payment", "status_code": 200, "level": "INFO"}])
    )
    assert saved["workflow_version"] == "bounded-investigator-v8"
    assert saved["review_policy_version"] == "report-review-v2"
    assert saved["review_flags"][0]["code"] == "successful_status_hypothesis_needs_review"
    payload = report.model_dump()
    payload["review_flags"] = []
    with pytest.raises(ValueError):
        ReportDraft.model_validate(payload)


def test_retention_drops_bad_observation_without_repairing_it():
    from investigator.agent.review import retain_checked_observations

    evidence = source([{"service": "payment", "status_code": 503}])
    report = draft()
    invalid = type(report.observations[0]).model_validate(
        {"text": "Inventory returned HTTP 200.", "references": [REF]}
    )
    report.observations.append(invalid)
    before = copy.deepcopy(report.model_dump())
    retained = retain_checked_observations(report, evidence, {"payment", "inventory"})
    assert len(retained) == 1
    assert retained[0].text == "Payment returned HTTP 503."
    assert report.model_dump() == before


def test_partial_report_excludes_unaccepted_summary_hypotheses_and_checks():
    observation = draft().observations[0]
    state = AgentState(
        provider_id="groq:test",
        provider_origin="groq",
        prompt_hash="b" * 64,
        limits=Limits(),
        started_at=1.0,
        phase="done",
        termination_reason="invalid_model_action",
        rejected_report=True,
        partial_observations=[observation],
    )
    result = Investigator.report(state, source([{"service": "payment", "status_code": 503}]))
    assert result["mode"] == "agent_partial"
    assert result["termination_reason"] == "invalid_model_action"
    assert result["conclusion"] == "inconclusive"
    assert len(result["observations"]) == 1
    assert result["hypotheses"] == []
    assert result["suggested_checks"] == []
    assert result["review_flags"][0]["code"] == "final_draft_rejected"
    assert "No hypothesis was accepted" in result["summary"]


def test_local_log_ownership_phrase_with_an_article_still_requires_local_source():
    evidence = source([{"service": "checkout", "dependency": "payment", "status_code": 503}])
    with pytest.raises(ValueError, match="named-service"):
        validate_references(draft("Payment logged an HTTP 503."), evidence, {"checkout", "payment"})


def test_graph_retains_checked_fields_without_recalling_provider_and_can_resume(repo, payload):
    from test_agent import ScriptedProvider, finish, prepare

    claim, incident, initial, tools = prepare(repo, payload)

    def bad_draft(context):
        action = finish(context)
        ref = action["arguments"]["observations"][0]["references"][0]
        action["arguments"]["summary"] = "Unaccepted model summary."
        action["arguments"]["observations"].append(
            {"text": "Payment returned HTTP 503.", "references": [ref]}
        )
        action["arguments"]["hypotheses"] = [
            {
                "service": "checkout",
                "explanation": "Inventory returned HTTP 200.",
                "supporting": [ref],
            }
        ]
        return action

    provider = ScriptedProvider([bad_draft])
    result = Investigator(repo, provider, tools).run(claim, incident, initial)
    assert provider.calls == 1
    assert result["mode"] == "agent_partial"
    assert len(result["observations"]) == 1
    assert result["hypotheses"] == []
    assert "Unaccepted model summary" not in result["summary"]
    assert repo.checkpoint(claim.investigation_id)["rejected_report"] is True
    assert len(repo.checkpoint(claim.investigation_id)["partial_observations"]) == 1
    resumed_provider = ScriptedProvider([])
    resumed = Investigator(repo, resumed_provider, tools).run(claim, incident, initial)
    assert resumed_provider.calls == 0
    assert resumed["observations"] == result["observations"]
    repo.finish(claim, resumed)
