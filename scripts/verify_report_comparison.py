"""Verify local aggregate measurements; optional private evidence check, no model calls."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def immutable_review_field(value):
    return {k: v for k, v in value.items() if k not in {"assessment", "reason"}}


def verify(summary, private_run=None):
    rows = summary["rows"]
    methods = {"caller_logs", "caller_rag", "bounded_rag", "eager_rag"}
    if {(r["case"], r["method"]) for r in rows} != {
        (case, method) for case in ["A", "B"] for method in methods
    } or len(rows) != 8:
        raise ValueError("Intended comparison denominator changed")
    checks = {
        "provider_starts": "provider_starts",
        "request_bytes": "aggregate_request_bytes",
        "reported_total_tokens": "reported_total_tokens",
        "reported_input_tokens": "reported_input_tokens",
        "reported_output_tokens": "reported_visible_output_tokens",
        "reported_reasoning_tokens": "reported_reasoning_tokens",
    }
    for row_key, total_key in checks.items():
        if sum(r[row_key] for r in rows) != summary[total_key]:
            raise ValueError("Aggregate usage arithmetic mismatch")
    counts = Counter()
    for row in rows:
        if (
            row["reported_input_tokens"]
            + row["reported_output_tokens"]
            + row["reported_reasoning_tokens"]
            != row["reported_total_tokens"]
        ):
            raise ValueError("Token components mismatch")
        if (
            row["initial_reads"] + row["policy_reads"] > 6
            or row["model_selected_reads"] != 0
            or row["provider_starts"] != 1
            or row["request_bytes"] > 32000
        ):
            raise ValueError("Report-only episode cap mismatch")
        counts.update(row["review_counts"])
    if (
        any(counts[k] != v for k, v in summary["field_review_counts"].items())
        or sum(counts.values()) != summary["field_review_units"]
    ):
        raise ValueError("Field review denominator mismatch")
    if private_run:
        raw_path = private_run / "results.json"
        raw = json.loads(raw_path.read_text(encoding="utf-8"))
        analysis_path = private_run / "analysis.json"
        if (
            hashlib.sha256(raw_path.read_bytes()).hexdigest() != summary["raw_results_sha256"]
            or hashlib.sha256(analysis_path.read_bytes()).hexdigest()
            != summary["private_analysis_sha256"]
        ):
            raise ValueError("Private source digest mismatch")
        if (
            raw["status"] != "completed"
            or len(raw["episodes"]) != len(rows)
            or raw["reported_tokens"] != summary["reported_total_tokens"]
            or raw["input_bytes"] != summary["aggregate_request_bytes"]
        ):
            raise ValueError("Private source totals mismatch")
        packets = json.loads((private_run / "review-packets.json").read_text(encoding="utf-8"))
        review = json.loads(
            (private_run / "assistant-self-review.json").read_text(encoding="utf-8")
        )
        expected = {p["packet_id"]: p for p in packets["packets"]}
        if {p["packet_id"] for p in review["packets"]} != set(expected):
            raise ValueError("Private review packets were omitted")
        for packet in review["packets"]:
            original = expected[packet["packet_id"]]
            if (
                original["evidence"] != packet["evidence"]
                or len(original["fields"]) != len(packet["fields"])
                or not packet["reviewer_relationship"]
            ):
                raise ValueError("Review evidence/relationship mismatch")
            for field, unchanged in zip(packet["fields"], original["fields"], strict=True):
                if (
                    immutable_review_field(field) != immutable_review_field(unchanged)
                    or not field["reason"]
                    or field["assessment"]
                    not in {"supported", "partially_supported", "unsupported", "not_assessable"}
                ):
                    raise ValueError("Review modified a claim/reference or omitted a grade")
        for raw_row, row in zip(raw["episodes"], rows, strict=True):
            usage = raw_row["saved"]["report"]["usage"]
            if (
                raw_row["method"] != row["method"]
                or usage["model_tokens"] != row["reported_total_tokens"]
                or raw_row["request_bytes"] != row["request_bytes"]
                or not raw_row["report_completed"]
            ):
                raise ValueError("Private episode measurement mismatch")
    return {
        "result": "passed",
        "episodes": len(rows),
        "provider_starts": summary["provider_starts"],
        "reported_tokens": summary["reported_total_tokens"],
        "request_bytes": summary["aggregate_request_bytes"],
        "review_fields": summary["field_review_units"],
        "private_source_checked": private_run is not None,
        "model_calls_this_check": 0,
        "limits": "Arithmetic, integrity and review completeness only; not independent semantic certification.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--summary", type=Path, default=ROOT / "docs/verification/report-comparison-v1-summary.json"
    )
    parser.add_argument("--private-run", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            verify(json.loads(args.summary.read_text(encoding="utf-8")), args.private_run), indent=2
        )
    )
