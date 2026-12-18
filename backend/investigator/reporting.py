"""Deterministic collection plus an optional single structured report request."""

import json
import time
from collections import defaultdict
from datetime import datetime
from typing import Literal

from pydantic import Field

from .agent.completeness import coverage, next_service
from .agent.contracts import Limits, LogArguments, StrictModel, validate_references
from .agent.provider import ModelFailure
from .agent.security import SECURITY_VERSION, redact
from .agent.tools import permitted_services
from .report_provider import REPORT_PROMPT_HASH
from .report_review import REVIEW_VERSION, report_review_flags
from .repository import LostLease

WORKFLOW = "evidence-report-v2"


class ReportState(StrictModel):
    version: str = WORKFLOW
    provider_id: str | None
    provider_origin: str = "deterministic_evidence"
    security_version: str = SECURITY_VERSION
    prompt_hash: str = REPORT_PROMPT_HASH
    review_policy_version: str = REVIEW_VERSION
    started_at: float
    limits: Limits
    evidence_ids: list[str]
    dependency_policy: Literal["bounded", "disabled_for_comparison"] = "bounded"
    automatic_services: list[str] = Field(default_factory=list, max_length=2)
    pending_service: str | None = None
    initial_tool_calls: int = 0
    policy_tool_calls_started: int = 0
    model_calls: int = 0
    pending_model: bool = False
    request_bytes: int = 0
    usage: dict | None = None
    analysis_error: dict | None = None
    completed_report: dict | None = None


def compact_evidence(evidence):
    result = []
    for row in evidence:
        item = {k: v for k, v in row.items() if k not in {"records", "hits"}}
        if "records" in row:
            indexed = list(enumerate(row["records"]))
            indexed.sort(key=lambda pair: (pair[1].get("level") != "ERROR", pair[0]))
            item["records"] = [{"record_index": index, **record} for index, record in indexed[:20]]
            item["context_omitted_records"] = max(0, len(indexed) - 20)
        if "hits" in row:
            item["hits"] = [
                {
                    k: hit[k]
                    for k in (
                        "id",
                        "document_id",
                        "heading",
                        "body",
                        "source",
                        "line_start",
                        "line_end",
                    )
                    if k in hit
                }
                for hit in row["hits"][:6]
            ]
        result.append(item)
    return result


def evidence_report(incident, evidence, reason="ai_disabled"):
    observations, timeline, sources, missing, guidance = [], [], [], [], []
    for row in evidence:
        available = row.get("availability") == "available"
        records = row.get("records", []) if available else []
        service = row.get("service", "runbooks")
        sources.append(
            {
                "evidence_id": row["id"],
                "service": service,
                "availability": row.get("availability", "unavailable"),
                "records": len(records),
                "passages": len(row.get("hits", [])),
                "truncated": bool(row.get("truncated")),
            }
        )
        if not available:
            missing.append(f"{service} source was unavailable.")
        elif "records" in row and not records:
            missing.append(f"{service} returned no matching records; this does not prove health.")
        if row.get("truncated"):
            missing.append(f"{service} source was truncated.")
        groups = defaultdict(list)
        for index, record in enumerate(records):
            status = record.get("status_code")
            dependency = record.get("dependency")
            groups[(status, dependency)].append(index)
            timeline.append(
                {
                    "timestamp": record.get("timestamp"),
                    "service": record.get("service", service),
                    "level": record.get("level"),
                    "status_code": status,
                    "dependency": dependency,
                    "request_id": record.get("request_id"),
                    "duration_ms": record.get("duration_ms"),
                    "reference": {"evidence_id": row["id"], "record_index": index},
                }
            )
        for (status, dependency), indices in groups.items():
            if len(observations) >= 8:
                break
            chosen = indices[:5]
            text = f"{service} has {len(chosen)} cited log records"
            if status is not None:
                text += f" with HTTP status {status}"
            if dependency:
                text += f" for dependency {dependency}"
            observations.append(
                {
                    "text": text + ".",
                    "references": [{"evidence_id": row["id"], "record_index": i} for i in chosen],
                }
            )
        for hit in row.get("hits", [])[:6]:
            guidance.append(
                {**hit, "evidence_id": row["id"], "knowledge_revision": row.get("revision")}
            )

    runbooks = [row for row in evidence if "hits" in row]
    if not runbooks:
        missing.append("Runbook retrieval was not configured for this report.")
    elif all(row.get("availability") == "available" and not row.get("hits") for row in runbooks):
        missing.append("No matching runbook passages were retrieved.")

    def chronology(item):
        try:
            return datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")).timestamp()
        except (ValueError, TypeError, AttributeError):
            return float("inf")

    timeline.sort(key=chronology)
    total = sum(item["records"] for item in sources)
    unavailable = any(item["availability"] != "available" for item in sources)
    summary = f"Collected {total} log records across {sum(item['availability'] == 'available' for item in sources)} available evidence sources."
    if unavailable:
        summary += " Some sources were unavailable."
    return {
        "mode": "evidence_report",
        "analysis_status": "disabled" if reason == "ai_disabled" else "unavailable",
        "summary": summary,
        "observations": observations,
        "hypotheses": [],
        "conclusion": "inconclusive",
        "missing_evidence": [
            *missing,
            "The underlying cause has not been established by evidence collection.",
        ],
        "suggested_checks": [
            "Review the cited records and missing sources before drawing a causal conclusion."
        ],
        "runbook_references": [
            {"evidence_id": item["evidence_id"], "passage_id": item["id"]}
            for item in guidance[:6]
            if len(item.get("id", "")) == 64
        ],
        "knowledge_availability": next(
            (row.get("availability") for row in evidence if "hits" in row), "not_configured"
        ),
        "retrieved_guidance": guidance,
        "evidence_timeline": timeline[:100],
        "timeline_omitted_records": max(0, len(timeline) - 100),
        "collection_summary": sources,
        "evidence_ids": [row["id"] for row in evidence],
        "limitations": [
            "This evidence summary is generated by code. It is not an AI diagnosis.",
            "Runbooks are guidance, not current incident observations.",
        ]
        + (
            ["Some evidence comes from a fictional test fixture."]
            if any(row.get("data_origin") == "fixture" for row in evidence)
            else []
        ),
        "termination_reason": reason,
    }


class EvidenceReporter:
    def __init__(
        self,
        repo,
        tools,
        provider=None,
        limits=None,
        clock=time.time,
        *,
        dependency_policy="bounded",
    ):
        if dependency_policy not in {"bounded", "disabled_for_comparison"}:
            raise ValueError("Unknown evidence collection policy")
        self.dependency_policy = dependency_policy
        self.repo, self.tools, self.provider = repo, tools, provider
        self.limits = limits or Limits(
            model_calls=1,
            tool_calls=6,
            total_request_bytes=32000,
            total_reserved_output_tokens=2048,
        )
        self.clock = clock

    def run(self, claim, incident, initial, started_at=None):
        identity = self.provider.identity if self.provider else None
        old = self.repo.checkpoint(claim.investigation_id)
        if old and old.get("version") not in {"evidence-report-v1", WORKFLOW}:
            # Never reinterpret or overwrite a former agent's call reservations.
            report = evidence_report(incident, initial, "workflow_configuration_changed")
            report["workflow_version"] = WORKFLOW
            return report
        state = (
            ReportState.model_validate(
                {"review_policy_version": "report-review-v2", **old}
                if old.get("version") == "evidence-report-v1"
                else old
            )
            if old
            else ReportState(
                provider_id=identity,
                provider_origin=self.provider.origin if self.provider else "deterministic_evidence",
                started_at=float(self.clock() if started_at is None else started_at),
                limits=self.limits,
                evidence_ids=[row["id"] for row in initial],
                initial_tool_calls=len(initial),
                dependency_policy=self.dependency_policy,
            )
        )

        def save(event):
            self.repo.save_checkpoint(claim, state.model_dump(mode="json"), event)

        def rows():
            owned = self.repo.investigation(claim.investigation_id)["evidence"]
            return [row for row in owned if row["id"] in state.evidence_ids]

        def guard():
            self.repo.heartbeat(claim)
            return self.clock() - state.started_at < state.limits.active_seconds

        def finish(reason, draft=None, analysis_status=None, served=None):
            evidence = rows()
            report = evidence_report(incident, evidence, reason)
            if draft:
                model_fields = draft.model_dump(mode="json")
                model_fields["missing_evidence"] = list(
                    dict.fromkeys(
                        report["missing_evidence"][:-1] + model_fields["missing_evidence"]
                    )
                )[:8]
                report.update(model_fields)
                report.update(
                    mode="structured_ai_report",
                    analysis_status="complete",
                    limitations=[
                        "Generated claims require evidence review; reference checks do not prove semantic support.",
                        "No automatic remediation was performed.",
                        "A cited failure boundary does not by itself establish the underlying cause. That cause has not been independently verified by this application.",
                    ],
                )
            if analysis_status:
                report["analysis_status"] = analysis_status
            report.update(
                workflow_version=state.version,
                prompt_hash=state.prompt_hash,
                security_version=state.security_version,
                review_policy_version=state.review_policy_version,
                review_flags=report_review_flags(draft, evidence) if draft else [],
                model=state.provider_id,
                provider_origin=state.provider_origin,
                served_model_versions=[served] if served else [],
                knowledge_revision=next(
                    (row.get("revision") for row in evidence if row.get("revision")), None
                ),
                retrieval_profile=next(
                    (row.get("ranking_profile") for row in evidence if row.get("ranking_profile")),
                    None,
                ),
                evidence_completeness={
                    "policy_version": "dependency-evidence-v1",
                    "mode": state.dependency_policy,
                    "automatic_services": state.automatic_services,
                    "services": coverage(
                        incident, evidence, draft, attempted_services=state.automatic_services
                    ),
                },
                usage={
                    "model_calls": state.model_calls,
                    "tool_calls_started": state.initial_tool_calls
                    + state.policy_tool_calls_started,
                    "initial_tool_calls": state.initial_tool_calls,
                    "policy_tool_calls_started": state.policy_tool_calls_started,
                    "model_selected_tool_calls_started": 0,
                    "model_tokens": state.usage["total"] if state.usage else 0,
                    "reported_input_tokens": state.usage["input"] if state.usage else 0,
                    "reported_output_tokens": state.usage["output"] if state.usage else 0,
                    "reported_thought_tokens": state.usage["thought"] if state.usage else 0,
                    "unknown_model_outcomes": int(state.model_calls > 0 and state.usage is None),
                    "request_bytes": state.request_bytes,
                },
            )
            if state.model_calls and any(len(row.get("records", [])) > 20 for row in evidence):
                report["limitations"].append(
                    "Some saved log records were omitted from the model context; review the full evidence view."
                )
            if state.model_calls and state.usage is None:
                report["limitations"].append(
                    "Model usage was not returned; reported zero counters are not evidence of zero consumption."
                )
            for item in report["evidence_completeness"]["services"]:
                if item["status"] == "uncollected":
                    message = f"{item['service']} logs were not collected before the collection/time limit."
                    report["missing_evidence"] = [message, *report["missing_evidence"]][:8]
                    report["limitations"].append(message)
            if report["analysis_status"] in {"unavailable", "unknown", "rejected"}:
                report["analysis_error"] = state.analysis_error or {
                    "code": reason,
                    "http_status": None,
                    "provider_code": None,
                }
            state.pending_model = False
            state.completed_report = report
            save("Evidence report saved: " + reason)
            return report

        self.repo.heartbeat(claim)
        if state.completed_report:
            return state.completed_report
        if state.pending_model:
            return finish("interrupted_model_outcome_unknown", analysis_status="unknown")
        if (
            state.version != WORKFLOW
            or state.provider_id != identity
            or state.prompt_hash != REPORT_PROMPT_HASH
            or state.limits != self.limits
            or state.security_version != SECURITY_VERSION
            or state.dependency_policy != self.dependency_policy
        ):
            return finish("report_configuration_changed")
        if not old:
            save("Deterministic evidence report started")
        while state.dependency_policy == "bounded":
            if not guard():
                return finish("time_budget_exhausted")
            service = state.pending_service
            if service is None:
                service = next_service(incident, rows(), state.automatic_services)
                if (
                    service is None
                    or state.initial_tool_calls + state.policy_tool_calls_started
                    >= state.limits.tool_calls
                ):
                    break
                state.automatic_services.append(service)
                state.pending_service = service
                state.policy_tool_calls_started += 1
                save("Policy log read reserved: " + service)
            key = "report.logs." + service
            found = self.repo.evidence_for(claim.investigation_id, key)
            if found is None:
                payload = self.tools.execute("search_logs", LogArguments(service=service), incident)
                found = self.repo.record_evidence(claim, key, payload)
            if found["id"] not in state.evidence_ids:
                state.evidence_ids.append(found["id"])
            state.pending_service = None
            save("Policy log evidence persisted: " + service)
        if self.provider is None:
            available = any(
                row.get("availability") == "available" and row.get("records") for row in rows()
            )
            return finish(
                "evidence_collected" if available else "insufficient_evidence",
                analysis_status="disabled",
            )
        if not guard():
            return finish("time_budget_exhausted")
        context = redact(
            {
                "incident": incident,
                "evidence": compact_evidence(rows()),
                "permitted_services": sorted(permitted_services(incident)),
                "evidence_completeness": coverage(
                    incident, rows(), attempted_services=state.automatic_services
                ),
            }
        )
        try:
            request = self.provider.request(context, state.limits.output_tokens_per_call)
            size = len(json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode())
        except (ValueError, TypeError):
            return finish("invalid_report_request")
        if not guard():
            return finish("time_budget_exhausted")
        if size > state.limits.request_bytes or size > state.limits.total_request_bytes:
            return finish("request_byte_budget_exhausted")
        if (
            state.model_calls
            or state.limits.total_reserved_output_tokens < state.limits.output_tokens_per_call
        ):
            return finish("model_call_budget_exhausted")
        state.model_calls, state.pending_model, state.request_bytes = 1, True, size
        save("Single report request reserved")
        try:
            reply = self.provider.invoke(
                request, state.limits.active_seconds - (self.clock() - state.started_at)
            )
        except LostLease:
            raise
        except ModelFailure as exc:
            state.analysis_error = {
                "code": exc.code,
                "http_status": exc.status_code,
                "provider_code": exc.provider_code,
            }
            state.usage = exc.usage
            return finish(exc.code)
        except Exception:
            return finish("provider_outcome_unknown", analysis_status="unknown")
        state.usage = reply.usage
        if not guard():
            return finish("time_budget_exhausted")
        if state.usage["total"] > state.limits.reported_tokens:
            return finish("reported_token_budget_exhausted")
        try:
            validate_references(reply.draft, rows(), permitted_services(incident))
        except ValueError:
            return finish("invalid_report_references", analysis_status="rejected")
        return finish("report_completed", draft=reply.draft, served=reply.model_version)
