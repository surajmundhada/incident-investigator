"""Prepare a no-model review packet from already recorded workflow episodes.

Never reads capture labels or unattempted captures. The packet masks method/case
identifiers, not writing style or evidence differences. This is not full blinding.
"""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "evaluation/diagnosis-v2/results/workflow-heldout/results.json"
GRADES = {"supported", "partially_supported", "unsupported", "not_assessable"}


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def claims(report):
    values = []
    if report.get("summary"):
        values.append({"field": "summary", "text": report["summary"], "references": []})
    for index, value in enumerate(report.get("observations", [])):
        values.append(
            {
                "field": f"observations.{index}",
                "text": value["text"],
                "references": value.get("references", []),
            }
        )
    for index, value in enumerate(report.get("hypotheses", [])):
        values.append(
            {
                "field": f"hypotheses.{index}",
                "text": value["explanation"],
                "service": value["service"],
                "references": value.get("supporting", []),
                "contradicting": value.get("contradicting", []),
            }
        )
    for index, value in enumerate(report.get("suggested_checks", [])):
        values.append({"field": f"suggested_checks.{index}", "text": value, "references": []})
    return values


def prepare(study, source_sha):
    units, mapping, seen = [], {}, set()
    for row in study["rows"]:
        identity = (row["case_id"], row["method"])
        if identity in seen:
            raise ValueError("Duplicate episodes cannot replace original outcomes")
        seen.add(identity)
        saved = row["saved"]
        report = saved.get("report") or {}
        # This opaque key is stable, but not cryptographic reviewer blinding.
        uid = digest([source_sha, *identity])[:20]
        mapping[uid] = {
            "case_id": row["case_id"],
            "method": row["method"],
            "status": saved["status"],
            "mode": report.get("mode"),
            "termination_reason": report.get("termination_reason"),
            "elapsed_seconds": row.get("elapsed_seconds"),
            "usage": report.get("usage"),
        }
        units.append(
            {
                "id": uid,
                "claims": claims(report),
                "evidence": saved.get("evidence", []),
                "conclusion": report.get("conclusion"),
                "missing_evidence": report.get("missing_evidence", []),
                "runbook_references": report.get("runbook_references", []),
                "generated_report_completed": report.get("mode") == "agent_investigation"
                and report.get("termination_reason") == "report_completed",
            }
        )
    units.sort(key=lambda unit: unit["id"])
    packet = {
        "kind": "recorded-episode-semantic-review-v1",
        "source_sha256": source_sha,
        "study_stop": study.get("stop"),
        "planned_episodes": 52,
        "attempted_episodes": len(units),
        "calls_started": study["calls_started"],
        "reported_tokens": study["reported_tokens"],
        "cost": None,
        "units": units,
        "limits": "Recorded partial workflow only; no unattempted evidence opened, no model calls. Unit grades are not atomic-claim rates. Methods are masked but evidence/style may reveal them. No independent reviewer is assumed; no pricing is inferred.",
    }
    review = {
        "packet_sha256": digest(packet),
        "reviewer": "",
        "reviewer_relationship": "",
        "units": [
            {
                "id": unit["id"],
                "claims": [
                    {"field": item["field"], "grade": None, "rationale": "", "evidence": []}
                    for item in unit["claims"]
                ],
                "abstention": {"grade": None, "rationale": ""},
            }
            for unit in units
        ],
    }
    return packet, review, mapping


def summarize(packet, review):
    if review["packet_sha256"] != digest(packet):
        raise ValueError("Packet changed after review preparation")
    expected = {unit["id"]: unit for unit in packet["units"]}
    received = {unit["id"]: unit for unit in review["units"]}
    if len(received) != len(review["units"]) or received.keys() != expected.keys():
        raise ValueError("Review must retain every attempted episode exactly once")
    counts, pending = Counter(), 0
    abstentions = {"appropriate", "inappropriate", "not_assessable"}
    for uid, unit in received.items():
        fields = [item["field"] for item in expected[uid]["claims"]]
        if [item["field"] for item in unit["claims"]] != fields:
            raise ValueError("Review must retain every report field in order")
        evidence_ids = {item["id"] for item in expected[uid]["evidence"]}
        for item in unit["claims"]:
            if item["grade"] is None:
                pending += 1
                continue
            if item["grade"] not in GRADES or not item["rationale"].strip():
                raise ValueError("Every grade needs a permitted value and rationale")
            # Reviewer references have an evidence ID plus a free-text location,
            # e.g. records[2] or hits[0]. A human still checks entailment.
            for reference in item["evidence"]:
                if reference["id"] not in evidence_ids or not reference["location"].strip():
                    raise ValueError("Review evidence must identify a packet source and location")
            if item["grade"] in {"supported", "partially_supported"} and not item["evidence"]:
                raise ValueError("Supported grades require inspectable evidence references")
            counts[item["grade"]] += 1
        abstention = unit["abstention"]
        if abstention["grade"] is None:
            pending += 1
        elif abstention["grade"] not in abstentions or not abstention["rationale"].strip():
            raise ValueError("Abstention review needs a permitted grade and rationale")
    identified = bool(review["reviewer"].strip() and review["reviewer_relationship"].strip())
    complete = pending == 0 and identified
    return {
        "kind": "recorded-episode-review-summary-v1",
        "packet_sha256": digest(packet),
        "review_complete": complete,
        "reviewer_identified": identified,
        "pending_review_items": pending,
        "attempted_episodes": len(expected),
        "planned_episodes": packet["planned_episodes"],
        "completed_generated_reports": sum(
            unit["generated_report_completed"] for unit in expected.values()
        ),
        "graded_field_counts": dict(counts) if complete else None,
        "study_complete": False,
        "method_superiority_established": False,
        "limits": "Field-level descriptive review of a partial run, not atomic claims, independent incidents or a completed method comparison. Reviewer relationship must be disclosed. No semantic percentage is emitted.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "summarize"])
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args()
    folder = args.directory.resolve()
    if not folder.is_relative_to(ROOT / "work"):
        parser.error("Use an ignored directory inside this checkout's work folder")
    if args.action == "prepare":
        if folder.exists():
            parser.error("Preparation requires a new directory; never overwrite a recorded review")
        raw = SOURCE.read_bytes()
        packet, review, mapping = prepare(json.loads(raw), hashlib.sha256(raw).hexdigest())
        folder.mkdir(parents=True)
        for name, value in [("packet", packet), ("review", review), ("operator-map", mapping)]:
            with (folder / f"{name}.json").open("x", encoding="utf-8") as stream:
                json.dump(value, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
        print(json.dumps(summarize(packet, review), indent=2))
    else:
        packet = json.loads((folder / "packet.json").read_text(encoding="utf-8"))
        current_sha = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        if packet["source_sha256"] != current_sha:
            parser.error("Frozen source differs from the review packet")
        study = json.loads(SOURCE.read_bytes())
        original, _, _ = prepare(study, current_sha)
        if digest(original) != digest(packet):
            parser.error("Packet does not match the frozen source")
        review = json.loads((folder / "review.json").read_text(encoding="utf-8"))
        print(json.dumps(summarize(packet, review), indent=2))


if __name__ == "__main__":
    main()
