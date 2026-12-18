"""Report-only citation review hints. No entailment score, repair or rejection."""

import re
from collections import defaultdict

from .agent.review import report_review_flags as legacy_review_flags

REVIEW_VERSION = "structured-report-review-v1"
_SAME_REQUEST = re.compile(r"\bsame\s+request(?:\s+ids?)?\b", re.I)
_BOTH_REQUESTS = re.compile(r"\bboth\s+request(?:\s+ids?)?s?\b", re.I)
_REQUEST_ID = re.compile(r"(?<![\w])([a-f0-9]{32})(?![\w])", re.I)


def report_review_flags(draft, evidence):
    """Flag selected structural gaps using only a field's own direct references.

    Different records sharing an ID do not prove ordering, identity propagation or
    causality. Uneven source coverage can be intentional. These are review requests,
    not semantic verdicts; absence of a flag is not a pass.
    """
    flags = legacy_review_flags(draft, evidence)
    lookup = {row["id"]: row for row in evidence}
    fields = [
        (f"observations.{i}", row.text, row.references) for i, row in enumerate(draft.observations)
    ]
    fields += [
        (f"hypotheses.{i}", row.explanation, row.supporting)
        for i, row in enumerate(draft.hypotheses)
    ]
    for field, text, references in fields:
        # Deduplicate exact references: repeated citation links are not a comparison.
        cited = {}
        for ref in references:
            row = lookup.get(ref.evidence_id, {})
            records = row.get("records", [])
            if row.get("availability") == "available" and 0 <= ref.record_index < len(records):
                cited[(ref.evidence_id, ref.record_index)] = records[ref.record_index]
        by_request = defaultdict(list)
        for record in cited.values():
            request_id = record.get("request_id")
            if isinstance(request_id, str) and request_id:
                by_request[request_id].append(record)

        def flag(code, message):
            flags.append({"code": code, "field": field, "message": message})

        if _SAME_REQUEST.search(text) and not any(len(rows) >= 2 for rows in by_request.values()):
            flag(
                "request_comparison_needs_review",
                "This field compares the same request but does not directly cite two distinct records sharing a request ID. Cite both sides or narrow the claim.",
            )
        if _BOTH_REQUESTS.search(text) and len(by_request) < 2:
            flag(
                "multiple_request_coverage_needs_review",
                "This field describes both requests but directly cites fewer than two request IDs. Review each request separately and cite its own evidence.",
            )
        named_ids = {match.group(1).lower() for match in _REQUEST_ID.finditer(text)}
        if named_ids - {value.lower() for value in by_request}:
            flag(
                "uncited_request_id_needs_review",
                "A request ID named in this field is absent from its direct citations. Other report fields cannot supply that citation.",
            )
        # A cross-service compound claim may cover one request fully but another
        # only on one side. Do not guess which records are necessary or add them.
        services = [
            {row.get("service") for row in rows if row.get("service")}
            for rows in by_request.values()
        ]
        if (
            len(services) >= 2
            and len(set.union(*services)) >= 2
            and any(item != set.union(*services) for item in services)
        ):
            flag(
                "uneven_request_sources_needs_review",
                "This field cites multiple requests with different service coverage. Check each propagation chain against its own records, or split the claim. Uneven coverage alone does not prove the claim false.",
            )
    return flags
