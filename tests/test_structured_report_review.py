"""Advisory citation checks on fresh authored records, not held-out tuning."""

import copy

import pytest
from investigator.agent.contracts import ReportDraft, validate_references
from investigator.catalog import ApplicationConfiguration
from investigator.report_review import report_review_flags

CALLER, DOWNSTREAM = "a" * 32, "b" * 32
FIRST, SECOND = "1" * 32, "2" * 32


def evidence():
    return [
        {
            "id": CALLER,
            "source": "snapshot_log_adapter",
            "availability": "available",
            "records": [
                {
                    "service": "gateway",
                    "dependency": "catalog",
                    "request_id": FIRST,
                    "status_code": 503,
                },
                {"service": "gateway", "request_id": FIRST, "status_code": 502},
                {
                    "service": "gateway",
                    "dependency": "catalog",
                    "request_id": SECOND,
                    "status_code": 503,
                },
                {"service": "gateway", "request_id": SECOND, "status_code": 502},
            ],
        },
        {
            "id": DOWNSTREAM,
            "source": "snapshot_log_adapter",
            "availability": "available",
            "records": [
                {"service": "catalog", "request_id": FIRST, "status_code": 503},
                {"service": "catalog", "request_id": SECOND, "status_code": 503},
            ],
        },
    ]


def reference(source=CALLER, index=0):
    return {"evidence_id": source, "record_index": index}


def draft(text, refs, *, hypothesis=False):
    return ReportDraft.model_validate(
        {
            "summary": "Observed boundary; underlying trigger unknown.",
            "observations": [] if hypothesis else [{"text": text, "references": refs}],
            "hypotheses": [{"service": "catalog", "explanation": text, "supporting": refs}]
            if hypothesis
            else [],
            "missing_evidence": [],
            "suggested_checks": [],
            "conclusion": "inconclusive",
        }
    )


def codes(report, rows=None):
    return {
        item["code"] for item in report_review_flags(report, evidence() if rows is None else rows)
    }


def test_same_request_comparison_needs_both_records_in_its_own_field():
    report = draft("The caller completed for the same request ID.", [reference(index=1)])
    # A citation elsewhere in the report must not fill this field's gap.
    report.observations.append(draft("A caller record was saved.", [reference()]).observations[0])
    assert "request_comparison_needs_review" in codes(report)
    report.observations[0].references.append(report.observations[1].references[0])
    assert "request_comparison_needs_review" not in codes(report)


def test_duplicate_link_is_not_a_second_record():
    report = draft("The same request ID appears in both records.", [reference(), reference()])
    assert "request_comparison_needs_review" in codes(report)


def test_distinct_requests_are_not_a_same_request_pair():
    report = draft(
        "The same request ID appears in both records.", [reference(), reference(index=2)]
    )
    assert "request_comparison_needs_review" in codes(report)


def test_missing_ids_do_not_establish_a_shared_request():
    rows = evidence()
    for record in rows[0]["records"]:
        record.pop("request_id")
    report = draft("These concern the same request.", [reference(), reference(index=1)])
    assert "request_comparison_needs_review" in codes(report, rows)


def test_partial_cross_service_compound_claim_gets_advisory_flag_without_mutation():
    report = draft(
        "Both request IDs show a downstream error and caller failure.",
        [
            reference(),
            reference(index=1),
            reference(DOWNSTREAM),
            reference(DOWNSTREAM, 1),
        ],
        hypothesis=True,
    )
    rows = evidence()
    before = copy.deepcopy((report.model_dump(), rows))
    validate_references(report, rows, {"gateway", "catalog"})
    flags = report_review_flags(report, rows)
    assert any(item["code"] == "uneven_request_sources_needs_review" for item in flags)
    assert (report.model_dump(), rows) == before
    assert all(item["field"] == "hypotheses.0" for item in flags)


def test_split_single_request_chain_needs_only_three_direct_references():
    report = draft(
        "The downstream error and caller completion share the same request ID.",
        [
            reference(),
            reference(index=1),
            reference(DOWNSTREAM),
        ],
        hypothesis=True,
    )
    validate_references(report, evidence(), {"gateway", "catalog"})
    assert not codes(report)


def test_even_source_coverage_does_not_imply_every_chain_link_was_cited():
    # Both callers' completion rows are missing. This narrow checker cannot infer
    # every required link from prose and must not be presented as a semantic pass.
    report = draft(
        "Both request IDs show a downstream and caller event.",
        [
            reference(),
            reference(index=2),
            reference(DOWNSTREAM),
            reference(DOWNSTREAM, 1),
        ],
    )
    assert not codes(report)


@pytest.mark.parametrize("phrase", ["Both requests failed.", "Both request IDs failed."])
def test_both_request_phrase_needs_two_directly_cited_ids(phrase):
    assert "multiple_request_coverage_needs_review" in codes(draft(phrase, [reference()]))


def test_single_record_observation_is_not_forced_into_a_comparison():
    assert not codes(draft("One caller record has status 503.", [reference()]))


def test_named_request_id_cannot_borrow_a_reference_from_another_field():
    report = draft(f"Observed request {SECOND}.", [reference()])
    report.observations.append(draft("Second record.", [reference(index=2)]).observations[0])
    assert "uncited_request_id_needs_review" in codes(report)


def test_unavailable_source_records_do_not_satisfy_advisory_comparison():
    rows = evidence()
    rows[0]["availability"] = "unavailable"
    report = draft("These concern the same request.", [reference(), reference(index=1)])
    assert "request_comparison_needs_review" in codes(report, rows)


def test_legacy_timeout_hint_is_retained_in_report_only_review():
    report = draft("A short service duration rules out a timeout.", [reference()])
    assert "timeout_exclusion_needs_review" in codes(report)


def test_offline_review_does_not_modify_or_reclassify_saved_report():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from review_saved_report import review_saved

    report = draft("The same request ID appears twice.", [reference()])
    config = ApplicationConfiguration(
        application="review-example",
        services={"gateway": {"dependencies": ["catalog"]}, "catalog": {}},
    )
    saved = {
        "report": {"mode": "structured_ai_report", **report.model_dump()},
        "evidence": evidence(),
        "incident": {
            "service": "gateway",
            "application": config.application,
            "application_config": config.model_dump(),
            "configuration_revision": config.revision,
        },
    }
    before = copy.deepcopy(saved)
    reviewed = review_saved(saved)
    assert reviewed["provider_starts"] == 0
    assert reviewed["reference_validation"] == "accepted_by_narrow_reference_checks"
    assert reviewed["review_flags"][0]["code"] == "request_comparison_needs_review"
    assert saved == before
