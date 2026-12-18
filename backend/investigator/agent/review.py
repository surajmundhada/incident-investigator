"""Code-owned review hints; not an entailment judge or a semantic pass/fail score."""

import re

from .contracts import ReportDraft, validate_references

REVIEW_VERSION = "report-review-v2"
_EXCLUSION = re.compile(
    r"\b(?:rules?\s+out|ruled\s+out|excludes?|excluded)\s+(?:an?\s+)?(?:(?:network|dependency)\s+)?timeouts?\b",
    re.I,
)
_NEGATED = re.compile(r"(?:cannot|can't|not|never|unable\s+to|doesn't)\s+(?:\w+\s+){0,2}$", re.I)


def report_review_flags(draft, evidence):
    lookup = {row["id"]: row for row in evidence}
    flags = []
    texts = [("summary", draft.summary)]
    texts += [(f"observations.{i}", row.text) for i, row in enumerate(draft.observations)]
    texts += [(f"hypotheses.{i}", row.explanation) for i, row in enumerate(draft.hypotheses)]
    for field, text in texts:
        if any(
            not _NEGATED.search(text[max(0, m.start() - 80) : m.start()])
            for m in _EXCLUSION.finditer(text)
        ):
            flags.append(
                {
                    "code": "timeout_exclusion_needs_review",
                    "field": field,
                    "message": "Verify the timeout exclusion. A short measured service duration alone does not exclude every timeout elsewhere in the request path.",
                }
            )
    for i, hypothesis in enumerate(draft.hypotheses):
        records = []
        for reference in hypothesis.supporting:
            row = lookup.get(reference.evidence_id, {})
            available = row.get("records", [])
            if 0 <= reference.record_index < len(available):
                records.append(available[reference.record_index])
        if records and all(
            type(r.get("status_code")) is int
            and 200 <= r["status_code"] < 300
            and r.get("level") != "ERROR"
            for r in records
        ):
            flags.append(
                {
                    "code": "successful_status_hypothesis_needs_review",
                    "field": f"hypotheses.{i}",
                    "message": "This hypothesis cites only successful HTTP responses. Healthy-neighbor facts belong in observations; successful but slow requests may still support a latency hypothesis.",
                }
            )
    return flags


def retain_checked_observations(draft, evidence, scope):
    """Keep only independently checkable fields; never repair references or prose."""
    accepted = []
    for claim in draft.observations:
        candidate = ReportDraft(
            summary="Partial observation check.",
            observations=[claim],
            hypotheses=[],
            missing_evidence=[],
            suggested_checks=[],
            conclusion="inconclusive",
        )
        try:
            validate_references(candidate, evidence, scope)
        except ValueError:
            continue
        accepted.append(claim)
    return accepted
