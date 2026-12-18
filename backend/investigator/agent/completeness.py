"""Bounded deterministic acquisition; this does not establish causal completeness."""

from .tools import permitted_services

POLICY_VERSION = "dependency-evidence-v1"
MAX_AUTOMATIC_SERVICES = 2
LOG_SOURCES = {"http_log_adapter", "snapshot_log_adapter"}


def implicated_services(incident, evidence, draft=None):
    allowed = permitted_services(incident) - {incident["service"]}
    targets = set()
    for batch in evidence:
        if batch.get("source") not in LOG_SOURCES or batch.get("availability") != "available":
            continue
        for record in batch.get("records", []):
            status = record.get("status_code")
            failed = record.get("level") == "ERROR" or (
                isinstance(status, int) and not isinstance(status, bool) and status >= 500
            )
            # Only structured edges emitted by the affected caller; never parse prose.
            if record.get("service") == incident["service"] and failed:
                dependency = record.get("dependency")
                if isinstance(dependency, str) and dependency in allowed:
                    targets.add(dependency)
    if draft:
        targets.update(item.service for item in draft.hypotheses if item.service in allowed)
    return sorted(targets)


def coverage(incident, evidence, draft=None, *, attempted_services=()):
    result = []
    targets = set(implicated_services(incident, evidence, draft))
    targets.update(set(attempted_services) & (permitted_services(incident) - {incident["service"]}))
    for service in sorted(targets):
        batches = [
            row
            for row in evidence
            if row.get("source") in LOG_SOURCES and row.get("service") == service
        ]
        available = [row for row in batches if row.get("availability") == "available"]
        status = (
            "collected"
            if any(row.get("records") for row in available)
            else "empty"
            if available
            else "unavailable"
            if batches
            else "uncollected"
        )
        result.append(
            {
                "service": service,
                "status": status,
                "evidence_ids": [row["id"] for row in batches],
                "truncated": any(row.get("truncated", False) for row in batches),
            }
        )
    return result


def next_service(incident, evidence, automatic_services, draft=None):
    if len(automatic_services) >= MAX_AUTOMATIC_SERVICES:
        return None
    return next(
        (
            item["service"]
            for item in coverage(incident, evidence, draft)
            if item["status"] == "uncollected" and item["service"] not in automatic_services
        ),
        None,
    )
