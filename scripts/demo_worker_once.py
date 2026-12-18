# ruff: noqa: E402
"""One explicitly selected PostgreSQL job; no queue drain, provider retry or fallback."""

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from investigator.agent.contracts import Limits  # noqa: E402
from investigator.agent.provider import ModelFailure, configured_provider
from investigator.catalog import DEMO_CONFIGURATION
from investigator.config import Settings
from investigator.db import make_engine, sessions_for
from investigator.knowledge.tool import RunbookTool, configured_store
from investigator.repository import Repository
from investigator.snapshots import EvidenceTools
from investigator.worker import run_once

LIMITS = Limits(
    model_calls=2,
    tool_calls=6,
    active_seconds=120,
    request_bytes=32000,
    total_request_bytes=64000,
    output_tokens_per_call=2048,
    total_reserved_output_tokens=4096,
    reported_tokens=16000,
)


class NoLiveFallback:
    def collect(self, incident):
        raise RuntimeError("The selected snapshot demo cannot fall through to a live source")


class PacedProvider:
    def __init__(self, base, record, persist, clock=time.monotonic, sleep=time.sleep):
        self.base, self.record, self.persist, self.clock, self.sleep = (
            base,
            record,
            persist,
            clock,
            sleep,
        )
        self.identity, self.origin = base.identity, base.origin
        self.completed_at = None

    def request(self, context, output_tokens):
        delay = 0 if self.completed_at is None else max(0, 60 - (self.clock() - self.completed_at))
        if delay:
            self.sleep(delay)
        return self.base.request(context, output_tokens)

    def invoke(self, request, remaining_seconds):
        if self.record["provider_starts"] >= 2 or self.record.get("stopped"):
            raise ModelFailure(
                "demo_start_limit", usage={"input": 0, "output": 0, "thought": 0, "total": 0}
            )
        trace = {"outcome": "reserved_unknown"}
        self.record["traces"].append(trace)
        self.record["provider_starts"] += 1
        self.persist()
        try:
            reply = self.base.invoke(request, remaining_seconds)
        except ModelFailure as exc:
            self.record["stopped"] = True
            trace.update(
                outcome=exc.code,
                http_status=exc.status_code,
                provider_code=exc.provider_code,
                usage=exc.usage,
            )
            self.persist()
            raise
        except Exception:
            self.record["stopped"] = True
            trace["outcome"] = "unknown_provider_outcome"
            self.persist()
            raise
        finally:
            self.completed_at = self.clock()
        trace.update(
            outcome="returned",
            usage=reply.usage,
            served_model=reply.model_version,
            declared_action=reply.decision.model_dump(mode="json"),
        )
        self.persist()
        return reply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--investigation-id", required=True)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{32}", args.investigation_id) or not re.fullmatch(
        r"[a-f0-9]{64}", args.snapshot_id
    ):
        parser.error(
            "A 32-character investigation ID and 64-character snapshot digest are required"
        )
    if not args.execute:
        print(json.dumps({"provider_starts": 0, "max_starts": 2, "limits": LIMITS.model_dump()}))
        return
    if args.result.exists():
        raise ValueError("Result already exists; this demo is not resumable")
    settings = Settings.from_env()
    engine = make_engine(settings)
    if engine.url.get_backend_name() != "postgresql":
        raise ValueError("The dashboard demo requires PostgreSQL")
    repo = Repository(sessions_for(engine), settings)
    saved = repo.investigation(args.investigation_id)
    incident = saved["incident"]
    if (
        saved["status"] != "queued"
        or incident.get("snapshot_id") != args.snapshot_id
        or incident["application"] != "shopping-demo"
        or incident.get("configuration_revision") != DEMO_CONFIGURATION.revision
        or incident.get("service") != "checkout"
        or incident.get("environment") != "local"
        or incident.get("release") != "demo-v1"
    ):
        raise ValueError("Selected incident does not match the queued controlled demo")
    if repo.checkpoint(args.investigation_id) is not None:
        raise ValueError("Previous model workflow exists; refuse another demo start")
    base = configured_provider()
    if base is None or base.origin != "groq":
        raise ValueError("Explicit Groq configuration required")
    store = configured_store(engine)
    if store is None:
        raise ValueError("Real local RAG must be enabled")
    record = {
        "kind": "dashboard-selected-ai-demo-v1",
        "investigation_id": args.investigation_id,
        "snapshot_id": args.snapshot_id,
        "model": base.identity,
        "limits": LIMITS.model_dump(),
        "provider_starts": 0,
        "traces": [],
        "policy": "One selected job; never retries or consumes another investigation. This is not a comparison or independent quality result.",
    }
    args.result.parent.mkdir(parents=True, exist_ok=True)

    def persist():
        tmp = args.result.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        tmp.replace(args.result)

    persist()
    provider = PacedProvider(base, record, persist)
    try:
        worked = run_once(
            repo,
            EvidenceTools(repo.sessions, NoLiveFallback()),
            RunbookTool(store),
            provider,
            LIMITS,
            investigation_id=args.investigation_id,
            workflow="experimental_agent",
        )
        final = repo.investigation(args.investigation_id)
        report = final.get("report") or {}
        record.update(
            claimed=worked,
            status=final["status"],
            mode=report.get("mode"),
            termination_reason=report.get("termination_reason"),
            review_flags=report.get("review_flags", []),
            usage=report.get("usage"),
        )
        persist()
        print(
            json.dumps(
                {
                    k: record.get(k)
                    for k in (
                        "investigation_id",
                        "status",
                        "provider_starts",
                        "mode",
                        "termination_reason",
                        "usage",
                    )
                }
            )
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
