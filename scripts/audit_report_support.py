"""Summary-only saved-report audit. No semantic score or new model calls."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from investigator.agent.contracts import ReportDraft, validate_references  # noqa: E402
from investigator.catalog import permitted_services  # noqa: E402


def generated(saved):
    report = saved.get("report") or {}
    return (
        report.get("mode") == "agent_investigation"
        and report.get("termination_reason") == "report_completed"
    )


def coverage(evidence):
    records = [
        record
        for source in evidence
        if source.get("availability") == "available"
        for record in source.get("records", [])
    ]
    services = sorted({r["service"] for r in records})
    errors = sorted(
        {
            r["service"]
            for r in records
            if isinstance(r.get("status_code"), int) and r["status_code"] >= 400
        }
    )
    pairs = set()
    for caller in records:
        if not caller.get("request_id") or not caller.get("dependency"):
            continue
        for downstream in records:
            if (
                downstream.get("service") == caller["dependency"]
                and downstream.get("request_id") == caller["request_id"]
                and isinstance(downstream.get("status_code"), int)
                and downstream["status_code"] >= 400
            ):
                pairs.add((caller["service"], downstream["service"], caller["request_id"]))
    return {
        "observed_services": services,
        "error_services": errors,
        "correlated_dependency_error_pairs": len(pairs),
        "record_count": len(records),
        "available_guidance_passages": sum(
            len(r.get("hits", [])) for r in evidence if r.get("availability") == "available"
        ),
        "unavailable_sources": sum(r.get("availability") == "unavailable" for r in evidence),
        "truncated_sources": sum(bool(r.get("truncated")) for r in evidence),
    }


def audit(study):
    rows = []
    for row in study["rows"]:
        saved = row.get("saved") or {}
        report = saved.get("report") or {}
        evidence = saved.get("evidence", [])
        result = {
            "case_id": row["case_id"],
            "method": row["method"],
            "generated_report_completed": generated(saved),
            "termination_reason": report.get("termination_reason"),
            "elapsed_seconds": row.get("elapsed_seconds"),
            "model_starts": len(row.get("traces", [])),
            "reported_tokens": sum(
                (t.get("usage") or {}).get("total", 0) for t in row.get("traces", [])
            ),
            "provider_outcomes": [t.get("outcome") for t in row.get("traces", [])],
            "coverage": coverage(evidence),
            "semantic_review": "pending; reference validity does not establish entailment",
            "observation_fields": len(report.get("observations", [])),
            "hypothesis_fields": len(report.get("hypotheses", [])),
            "summary_has_field_references": False,
            "initial_log_records": row.get("initial_log_records"),
        }
        if result["generated_report_completed"]:
            try:
                draft = ReportDraft.model_validate(
                    {key: report[key] for key in ReportDraft.model_fields if key in report}
                )
                validate_references(draft, evidence, permitted_services(saved["incident"]))
                result["current_reference_status_service_checks"] = "passed"
            except (ValueError, KeyError, TypeError):
                result["current_reference_status_service_checks"] = "flagged; inspect locally"
        else:
            result["current_reference_status_service_checks"] = "not_applicable_no_generated_report"
        rows.append(result)
    planned = study.get("planned_episodes", 52)
    return {
        "kind": "saved-report-mechanical-audit-v1",
        "planned_episodes": planned,
        "attempted_episodes": len(rows),
        "not_attempted_episodes": max(0, planned - len(rows)),
        "completed_generated_reports": sum(r["generated_report_completed"] for r in rows),
        "rows": rows,
        "method_superiority_established": False,
        "semantic_review_complete": False,
        "limits": [
            "Coverage describes collected records, not correctness of the written report.",
            "Correlated dependency errors localize a failure path, not its underlying cause.",
            "Current narrow validators applied retrospectively do not change historical prompt/corpus or results.",
            "Summary and suggested-check fields still need semantic review. No automated faithfulness rate is emitted.",
            "No incident text, record bodies, request IDs, unattempted captures or fault labels are included in this summary.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work") or output.exists():
        parser.error("Use a new ignored output file")
    raw = args.source.read_bytes()
    result = audit(json.loads(raw))
    result.update(
        source_sha256=hashlib.sha256(raw).hexdigest(),
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "planned_episodes",
                    "attempted_episodes",
                    "completed_generated_reports",
                    "not_attempted_episodes",
                    "semantic_review_complete",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
