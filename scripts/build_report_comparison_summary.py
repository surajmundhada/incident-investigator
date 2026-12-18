"""Generate a local UI summary from verified aggregate-only measurements."""

import json
from pathlib import Path

from verify_report_comparison import verify

ROOT = Path(__file__).resolve().parents[1]


def build():
    summary = json.loads(
        (ROOT / "docs/verification/report-comparison-v1-summary.json").read_text(encoding="utf-8")
    )
    verify(summary)
    keys = [
        "case",
        "method",
        "initial_reads",
        "policy_reads",
        "collected_log_records",
        "reported_total_tokens",
        "episode_wall_seconds",
    ]
    return {
        "date": summary["date"],
        "completed": summary["completed_reports"],
        "planned": summary["intended_episodes"],
        "tokens": summary["reported_total_tokens"],
        "partially_supported_fields": summary["field_review_counts"]["partially_supported"],
        "rows": [{key: row[key] for key in keys} for row in summary["rows"]],
    }


if __name__ == "__main__":
    output = ROOT / "frontend/src/reportComparisonSummary.ts"
    output.write_text(
        "// Generated from allowlisted aggregate measurements; no raw model/evidence content.\nexport const reportComparisonSummary = "
        + json.dumps(build(), indent=2)
        + " as const;\n",
        encoding="utf-8",
    )
    print("Generated local aggregate-only UI data; no provider calls or publishing.")
