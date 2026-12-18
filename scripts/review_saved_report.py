"""Offline self-review hints for a saved JSON report. No provider or database calls."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from investigator.agent.contracts import ReportDraft, validate_references  # noqa: E402
from investigator.agent.tools import permitted_services  # noqa: E402
from investigator.report_review import REVIEW_VERSION, report_review_flags  # noqa: E402


def review_saved(saved):
    if saved.get("report", {}).get("mode") != "structured_ai_report":
        raise ValueError("Expected a saved structured AI investigation")
    report = saved["report"]
    draft = ReportDraft.model_validate(
        {field: report[field] for field in ReportDraft.model_fields if field in report}
    )
    evidence = saved["evidence"]
    try:
        validate_references(draft, evidence, permitted_services(saved["incident"]))
        validation = "accepted_by_narrow_reference_checks"
    except ValueError:
        validation = "rejected_by_narrow_reference_checks"
    return {
        "kind": "offline-structured-report-review-v1",
        "review_policy_version": REVIEW_VERSION,
        "reference_validation": validation,
        "review_flags": report_review_flags(draft, evidence),
        "provider_starts": 0,
        "report_modified": False,
        "reviewer_relationship": "application code plus project assistant; not independent",
        "limits": "Selected structural hints only. Neither accepted references nor zero hints certify semantic support, cause, or usefulness. The original report is not repaired or reclassified.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("saved", type=Path, help="Local saved API investigation JSON")
    parser.add_argument(
        "--output", type=Path, help="New ignored file under work/; never overwritten"
    )
    args = parser.parse_args()
    if args.saved.stat().st_size > 10_000_000:
        parser.error("Saved input exceeds the 10 MB offline review limit")
    raw = args.saved.read_bytes()
    try:
        result = review_saved(json.loads(raw))
    except (ValueError, KeyError, TypeError, AttributeError):
        parser.error("Input is not a supported saved structured report; no raw input was printed")
    result["source_sha256"] = hashlib.sha256(raw).hexdigest()
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        output = args.output.resolve()
        if not output.is_relative_to(ROOT / "work") or output.exists():
            parser.error("Output must be a new ignored file under work/")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            stream.write(text)
    print(text)


if __name__ == "__main__":
    main()
