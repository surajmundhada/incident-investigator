import json
from types import SimpleNamespace

import httpx
import pytest
from investigator.agent.contracts import Limits, ReportDraft
from investigator.agent.provider import ModelFailure
from investigator.report_provider import (
    GroqReportProvider,
    ReportReply,
    configured_report_provider,
    wire_schema,
)
from investigator.reporting import EvidenceReporter, evidence_report
from investigator.repository import LostLease
from test_agent import dependency_initial, prepare


def valid_draft(context):
    row = next(row for row in context["evidence"] if row.get("service") == "payment")
    return ReportDraft(
        summary="Payment returned an error; the underlying cause remains unconfirmed.",
        observations=[
            {
                "text": "Payment returned HTTP 503.",
                "references": [{"evidence_id": row["id"], "record_index": 0}],
            }
        ],
        hypotheses=[],
        missing_evidence=["Underlying cause unconfirmed."],
        suggested_checks=[],
        conclusion="inconclusive",
    )


class FakeReport:
    identity = "structured:test"
    origin = "mock_report"

    def __init__(self, outcome=None):
        self.calls = 0
        self.outcome = outcome

    def request(self, context, output_tokens):
        return context

    def invoke(self, request, seconds):
        self.calls += 1
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        draft = self.outcome(request) if callable(self.outcome) else valid_draft(request)
        return ReportReply(
            draft, {"input": 20, "output": 10, "thought": 0, "total": 30}, "test-served"
        )


def fixture(repo, payload):
    claim, incident, _, tools = prepare(repo, payload)
    return claim, incident, dependency_initial(repo, claim), tools


def test_default_report_is_useful_without_ai(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    report = EvidenceReporter(repo, tools).run(claim, incident, initial)
    assert report["mode"] == "evidence_report"
    assert report["analysis_status"] == "disabled"
    assert len(report["evidence_timeline"]) == 2
    assert report["observations"] and not report["hypotheses"]
    assert report["usage"]["model_calls"] == 0
    assert report["usage"]["policy_tool_calls_started"] == 1
    assert report["evidence_completeness"]["services"][0]["status"] == "collected"


def test_provider_failure_preserves_evidence_and_unknown_usage(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    provider = FakeReport(ModelFailure("provider_request_failed", status_code=503))
    report = EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert provider.calls == 1
    assert report["analysis_status"] == "unavailable"
    assert report["analysis_error"]["http_status"] == 503
    assert report["analysis_error"]["code"] == "provider_request_failed"
    assert report["observations"] and report["evidence_timeline"]
    assert report["usage"]["unknown_model_outcomes"] == 1
    assert report["hypotheses"] == []


def test_structured_report_is_checked_and_saved_without_tool_loop(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    provider = FakeReport()
    report = EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert report["mode"] == "structured_ai_report"
    assert report["analysis_status"] == "complete"
    assert report["usage"]["model_calls"] == 1
    assert report["usage"]["model_selected_tool_calls_started"] == 0
    assert len(report["evidence_timeline"]) == 2
    assert repo.checkpoint(claim.investigation_id)["completed_report"] == report
    again = EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert again == report and provider.calls == 1


def test_invalid_report_citations_keep_code_observations(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)

    def bad(context):
        draft = valid_draft(context)
        draft.observations[0].references[0].evidence_id = "f" * 32
        draft.summary = "UNACCEPTED MODEL SUMMARY"
        return draft

    report = EvidenceReporter(repo, tools, FakeReport(bad)).run(claim, incident, initial)
    assert report["analysis_status"] == "rejected"
    assert report["termination_reason"] == "invalid_report_references"
    assert "UNACCEPTED" not in json.dumps(report)
    assert report["observations"]


def test_interrupted_model_reservation_never_reissues(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    provider = FakeReport(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert repo.checkpoint(claim.investigation_id)["pending_model"]
    report = EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert provider.calls == 1
    assert report["analysis_status"] == "unknown"
    assert report["termination_reason"] == "interrupted_model_outcome_unknown"


def test_saved_dependency_read_reused_after_interruption(repo, payload, monkeypatch):
    claim, incident, initial, tools = fixture(repo, payload)
    original = repo.record_evidence

    def interrupt(claim, key, batch):
        saved = original(claim, key, batch)
        if key.startswith("report.logs."):
            raise RuntimeError("saved read interruption")
        return saved

    monkeypatch.setattr(repo, "record_evidence", interrupt)
    with pytest.raises(RuntimeError):
        EvidenceReporter(repo, tools).run(claim, incident, initial)
    monkeypatch.setattr(repo, "record_evidence", original)
    tools.logs.collect = lambda incident: pytest.fail("must reuse saved dependency read")
    report = EvidenceReporter(repo, tools).run(claim, incident, initial)
    assert report["usage"]["policy_tool_calls_started"] == 1
    assert report["evidence_completeness"]["services"][0]["status"] == "collected"


def test_cancellation_during_preparation_prevents_send(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    provider = FakeReport()

    def request(context, output_tokens):
        repo.cancel(claim.investigation_id)
        return context

    provider.request = request
    with pytest.raises(LostLease):
        EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert provider.calls == 0


def test_tool_budget_exposes_uncollected_dependency(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    report = EvidenceReporter(repo, tools, limits=Limits(tool_calls=1)).run(
        claim, incident, initial
    )
    assert report["evidence_completeness"]["services"][0]["status"] == "uncollected"
    assert any("not collected" in item for item in report["missing_evidence"])
    assert report["usage"]["tool_calls_started"] == 1


def test_json_wire_schema_has_only_closed_required_objects():
    def walk(value):
        if isinstance(value, dict):
            if value.get("type") == "object":
                assert value["additionalProperties"] is False
                assert set(value["required"]) == set(value["properties"])
            assert not ({"minLength", "maxLength", "pattern", "default"} & value.keys())
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(wire_schema())


def report_body(content):
    return {
        "model": "openai/gpt-oss-120b",
        "choices": [{"finish_reason": "stop", "message": {"content": content}}],
        "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
    }


def adapter(handler):
    return GroqReportProvider(
        "openai/gpt-oss-120b",
        "private-report-test-key",
        free_tier_confirmed=True,
        transport=httpx.MockTransport(handler),
    )


def test_report_adapter_sends_no_tools_and_redacts_key():
    provider = adapter(
        lambda request: httpx.Response(
            200,
            json=report_body(
                json.dumps(
                    {
                        "summary": "Observed behavior.",
                        "observations": [],
                        "hypotheses": [],
                        "missing_evidence": [],
                        "suggested_checks": [],
                        "conclusion": "inconclusive",
                    }
                )
            ),
        )
    )
    request = provider.request(
        {"incident": {"service": "checkout"}, "text": "private-report-test-key"}, 2048
    )
    assert "tools" not in request and "tool_choice" not in request
    assert "private-report-test-key" not in json.dumps(request)
    assert request["response_format"]["json_schema"]["strict"] is True
    assert provider.invoke(request, 10).draft.conclusion == "inconclusive"


@pytest.mark.parametrize("content", ['{"summary":"one","summary":"two"}', "```json\n{}\n```", "{}"])
def test_malformed_report_retains_known_usage_without_repair(content):
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(200, json=report_body(content))

    provider = adapter(respond)
    with pytest.raises(ModelFailure) as error:
        provider.invoke(provider.request({"incident": {"service": "checkout"}}, 2048), 10)
    assert error.value.code == "invalid_report_output"
    assert error.value.usage["total"] == 30
    assert len(calls) == 1


def test_report_provider_http_failure_never_returns_raw_error():
    provider = adapter(
        lambda request: httpx.Response(
            400, json={"error": {"code": "invalid_request_error", "message": "PRIVATE RAW ERROR"}}
        )
    )
    with pytest.raises(ModelFailure) as error:
        provider.invoke(provider.request({"incident": {"service": "checkout"}}, 2048), 10)
    assert error.value.status_code == 400
    assert "PRIVATE" not in str(error.value)


def test_agent_environment_does_not_enable_report_calls(monkeypatch):
    monkeypatch.delenv("REPORT_MODE", raising=False)
    monkeypatch.setenv("AGENT_MODE", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "unused-key")
    assert configured_report_provider() is None


def test_report_qualification_reserves_one_request_before_send():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from qualify_report import ReservedReport

    record = {"provider_starts": 0}

    def invoke(request, seconds):
        assert record["provider_starts"] == 1
        assert record["outcome"] == "reserved_unknown"
        raise ModelFailure("provider_request_failed", status_code=400)

    provider = ReservedReport(
        SimpleNamespace(identity="mock", origin="mock", invoke=invoke), record, lambda: None
    )
    with pytest.raises(ModelFailure):
        provider.invoke({}, 10)
    assert record["http_status"] == 400
    with pytest.raises(ModelFailure):
        provider.invoke({}, 10)
    assert record["provider_starts"] == 1


def test_report_qualification_refuses_oversized_input_without_send():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from qualify_report import ReservedReport

    record = {"provider_starts": 0}
    provider = ReservedReport(
        SimpleNamespace(
            identity="mock", origin="mock", invoke=lambda *args: pytest.fail("must not send")
        ),
        record,
        lambda: None,
    )
    with pytest.raises(ModelFailure):
        provider.invoke({"content": "x" * 32000}, 10)
    assert record["provider_starts"] == 0


def test_unconfigured_runbooks_are_explicit_in_evidence_report(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    report = EvidenceReporter(repo, tools).run(claim, incident, initial)
    assert report["knowledge_availability"] == "not_configured"
    assert any("not configured" in item for item in report["missing_evidence"])


def test_available_empty_runbooks_are_distinct_from_unavailable(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    guidance = repo.record_evidence(
        claim,
        "test.empty-guidance",
        {
            "source": "versioned_runbooks",
            "availability": "available",
            "hits": [],
            "revision": "a" * 64,
        },
    )
    report = EvidenceReporter(repo, tools).run(claim, incident, [*initial, guidance])
    assert report["knowledge_availability"] == "available"
    assert any("No matching runbook" in item for item in report["missing_evidence"])


def test_evidence_timeline_preserves_measured_latency_without_diagnosis():
    report = evidence_report(
        {"service": "checkout"},
        [
            {
                "id": "a" * 32,
                "source": "snapshot_log_adapter",
                "service": "checkout",
                "availability": "available",
                "records": [
                    {
                        "timestamp": "2026-11-03T00:00:00Z",
                        "service": "checkout",
                        "status_code": 200,
                        "level": "INFO",
                        "duration_ms": 1473.25,
                    }
                ],
            }
        ],
    )
    assert report["evidence_timeline"][0]["duration_ms"] == 1473.25
    assert report["hypotheses"] == []
    assert report["conclusion"] == "inconclusive"


def test_interrupted_report_keeps_original_model_provenance_when_provider_removed(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    provider = FakeReport(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    original_prompt = repo.checkpoint(claim.investigation_id)["prompt_hash"]
    report = EvidenceReporter(repo, tools, provider=None).run(claim, incident, initial)
    assert report["analysis_status"] == "unknown"
    assert report["model"] == provider.identity
    assert report["provider_origin"] == provider.origin
    assert report["prompt_hash"] == original_prompt
    assert provider.calls == 1


@pytest.mark.parametrize("stage", ["complete", "pending", "collecting"])
def test_v1_checkpoint_never_reissues_or_relabels_a_model_request(repo, payload, stage):
    claim, incident, initial, tools = fixture(repo, payload)
    provider = FakeReport(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    old = repo.checkpoint(claim.investigation_id)
    old.update(version="evidence-report-v1", prompt_hash="c" * 64)
    old.pop("review_policy_version")
    if stage == "complete":
        old["completed_report"] = {"workflow_version": "evidence-report-v1", "saved": "unchanged"}
    elif stage == "collecting":
        old.update(pending_model=False, model_calls=0)
    repo.save_checkpoint(claim, old, "Historical checkpoint fixture")
    report = EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert provider.calls == 1
    assert report["workflow_version"] == "evidence-report-v1"
    if stage == "complete":
        assert report == old["completed_report"]
    else:
        assert report["prompt_hash"] == "c" * 64
        assert report["review_policy_version"] == "report-review-v2"
        assert report["termination_reason"] == (
            "interrupted_model_outcome_unknown"
            if stage == "pending"
            else "report_configuration_changed"
        )


def test_new_report_records_prospective_review_and_causal_limit(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    report = EvidenceReporter(repo, tools, FakeReport()).run(claim, incident, initial)
    assert report["workflow_version"] == "evidence-report-v2"
    assert report["review_policy_version"] == "structured-report-review-v1"
    assert any("failure boundary" in line for line in report["limitations"])


def test_advisory_gap_is_saved_without_repair_retry_or_rejection(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)

    def incomplete(context):
        draft = valid_draft(context)
        draft.observations[0].text = "Payment returned HTTP 503 for the same request ID."
        return draft

    provider = FakeReport(incomplete)
    report = EvidenceReporter(repo, tools, provider).run(claim, incident, initial)
    assert report["analysis_status"] == "complete"
    assert report["review_flags"][0]["code"] == "request_comparison_needs_review"
    assert report["observations"][0]["text"].endswith("same request ID.")
    assert len(report["observations"][0]["references"]) == 1
    assert provider.calls == 1


def test_comparison_baseline_cannot_silently_collect_downstream_evidence(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    tools.logs.collect = lambda incident: pytest.fail(
        "caller-only baseline must not read dependencies"
    )
    report = EvidenceReporter(repo, tools, dependency_policy="disabled_for_comparison").run(
        claim, incident, initial
    )
    assert report["usage"]["initial_tool_calls"] == len(initial)
    assert report["usage"]["policy_tool_calls_started"] == 0
    assert report["evidence_completeness"]["mode"] == "disabled_for_comparison"
    assert report["evidence_completeness"]["services"][0]["status"] == "uncollected"


def test_collection_policy_change_on_resume_stops_before_any_read(repo, payload):
    from investigator.reporting import ReportState

    claim, incident, initial, tools = fixture(repo, payload)
    state = ReportState(
        provider_id=None,
        started_at=1.0,
        limits=Limits(
            model_calls=1,
            tool_calls=6,
            total_request_bytes=32000,
            total_reserved_output_tokens=2048,
        ),
        evidence_ids=[row["id"] for row in initial],
        dependency_policy="disabled_for_comparison",
    )
    repo.save_checkpoint(claim, state.model_dump(), "Baseline checkpoint")
    tools.logs.collect = lambda incident: pytest.fail("changed policy must stop before reading")
    report = EvidenceReporter(repo, tools).run(claim, incident, initial)
    assert report["termination_reason"] == "report_configuration_changed"
    assert report["usage"]["model_calls"] == 0


def test_unknown_collection_policy_is_rejected_before_processing(repo, payload):
    claim, incident, initial, tools = fixture(repo, payload)
    with pytest.raises(ValueError, match="collection policy"):
        EvidenceReporter(repo, tools, dependency_policy="unbounded")
