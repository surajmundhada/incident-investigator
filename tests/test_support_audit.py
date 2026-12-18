import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_report_support import audit, coverage  # noqa: E402


def test_correlated_downstream_requires_matching_id_and_real_downstream_record():
    caller = {"service": "checkout", "dependency": "payment", "request_id": "a", "status_code": 502}
    downstream = {"service": "payment", "request_id": "b", "status_code": 503}
    evidence = [{"availability": "available", "records": [caller, downstream]}]
    assert coverage(evidence)["correlated_dependency_error_pairs"] == 0
    downstream["request_id"] = "a"
    assert coverage(evidence)["correlated_dependency_error_pairs"] == 1
    downstream["status_code"] = 200
    assert coverage(evidence)["correlated_dependency_error_pairs"] == 0


def test_unavailable_and_truncated_sources_remain_visible():
    result = coverage(
        [
            {"availability": "unavailable", "records": [{"service": "hidden"}]},
            {"availability": "available", "records": [], "truncated": True},
        ]
    )
    assert result["observed_services"] == []
    assert result["unavailable_sources"] == 1
    assert result["truncated_sources"] == 1


def test_failed_episode_is_not_dropped_or_scored_as_success():
    result = audit(
        {
            "planned_episodes": 8,
            "rows": [
                {
                    "case_id": "case",
                    "method": "initial_logs",
                    "traces": [{"outcome": "provider_request_failed"}],
                    "saved": {
                        "status": "complete",
                        "report": {
                            "mode": "evidence_only",
                            "termination_reason": "provider_request_failed",
                        },
                        "evidence": [],
                    },
                }
            ],
        }
    )
    assert result["attempted_episodes"] == 1
    assert result["not_attempted_episodes"] == 7
    assert result["completed_generated_reports"] == 0
    assert result["semantic_review_complete"] is False
    assert result["method_superiority_established"] is False
    assert result["rows"][0]["current_reference_status_service_checks"].startswith("not_applicable")
