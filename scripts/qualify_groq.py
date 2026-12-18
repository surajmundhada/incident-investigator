"""Explicit one-start, already-seen controlled report qualification. Default: no calls."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
from development_evaluation import NoLiveFallback, RemoteKnowledge  # noqa: E402
from investigator.agent.contracts import Limits  # noqa: E402
from investigator.agent.groq import GroqProvider  # noqa: E402
from investigator.agent.lease import keep_lease  # noqa: E402
from investigator.agent.provider import ModelFailure  # noqa: E402
from investigator.agent.tools import Toolset  # noqa: E402
from investigator.agent.workflow import Investigator  # noqa: E402
from investigator.catalog import DEMO_CONFIGURATION  # noqa: E402
from investigator.config import Settings  # noqa: E402
from investigator.db import Base, make_engine, sessions_for  # noqa: E402
from investigator.knowledge.tool import RunbookTool  # noqa: E402
from investigator.registry import Registry  # noqa: E402
from investigator.repository import Repository  # noqa: E402
from investigator.schemas import IncidentCreate  # noqa: E402
from investigator.snapshots import EvidenceTools, SnapshotCreate, SnapshotStore  # noqa: E402
from value_comparison import decision_success, initial_evidence  # noqa: E402

CASE = "a2783e843d9b4864a9f9f913a1466de2"


class OneShot:
    def __init__(self, base, record, persist, output_tokens=1024):
        self.base, self.record, self.persist = base, record, persist
        self.identity, self.origin = base.identity, base.origin
        self.output_tokens = output_tokens

    def request(self, context, output_tokens):
        request = self.base.request(context, min(self.output_tokens, output_tokens))
        request["tool_choice"] = {"type": "function", "function": {"name": "finish_investigation"}}
        return request

    def invoke(self, request, remaining_seconds):
        encoded = json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode()
        if self.record["provider_starts"] or len(encoded) > 32000:
            raise ModelFailure("qualification_budget")
        self.record.update(
            provider_starts=1,
            input_bytes=len(encoded),
            request_sha256=hashlib.sha256(encoded).hexdigest(),
            outcome="reserved_unknown",
        )
        self.persist()
        started = time.perf_counter()
        try:
            reply = self.base.invoke(request, remaining_seconds)
        except ModelFailure as exc:
            self.record.update(
                outcome=exc.code,
                http_status=exc.status_code,
                provider_code=exc.provider_code,
                usage=exc.usage,
            )
            self.persist()
            raise
        except Exception:
            self.record["outcome"] = "unknown_provider_outcome"
            self.persist()
            raise
        finally:
            self.record["provider_seconds"] = time.perf_counter() - started
            self.persist()
        self.record.update(
            outcome="returned",
            usage=reply.usage,
            served_model=reply.model_version,
            declared_action=reply.decision.model_dump(mode="json"),
        )
        self.persist()
        if self.record["declared_action"].get("name") != "finish_investigation":
            self.record["outcome"] = "unexpected_qualification_action"
            self.persist()
            raise ModelFailure("invalid_model_action", usage=reply.usage)
        return reply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--evidence-mode", choices=["eager", "policy"], default="eager")
    parser.add_argument("--confirm-free-tier", action="store_true")
    parser.add_argument("--credentials-file", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--model", choices=["qwen/qwen3.8-27b", "openai/gpt-oss-20b", "openai/gpt-oss-120b"]
    )
    parser.add_argument("--output-tokens", type=int, choices=[1024, 2048], default=1024)
    args = parser.parse_args()
    if not args.execute:
        print(
            json.dumps(
                {
                    "max_provider_starts": 1,
                    "max_serialized_input_bytes": 32000,
                    "max_requested_output_tokens": args.output_tokens,
                    "actual_provider_starts": 0,
                    "case": "already-seen controlled failure",
                    "mode": args.evidence_mode,
                    "active_model_selected_tools": False,
                }
            )
        )
        return
    if not args.confirm_free_tier or args.credentials_file is None:
        parser.error("Private credentials and explicit Free-plan confirmation required")
    values = {}
    for line in args.credentials_file.read_text(encoding="utf-8-sig").splitlines():
        k, sep, v = line.partition("=")
        if sep:
            values[k.strip()] = v.strip().strip("\"'")
    base = GroqProvider(
        args.model or values.get("GROQ_MODEL", ""),
        values.get("GROQ_API_KEY", ""),
        free_tier_confirmed=values.get("GROQ_FREE_TIER_CONFIRMED") == "1",
    )
    with httpx.Client(base_url="http://127.0.0.1:18011", trust_env=False, timeout=15) as client:
        response = client.post(
            "/api/knowledge/search",
            json={"query": "checkout payment unavailable", "service": "checkout"},
        )
        response.raise_for_status()
        result = response.json()
        if not result["hits"]:
            raise ValueError("Guidance unavailable")
        revision = result["revision"]
    captures = ROOT / "evaluation/diagnosis-v2/captures"
    raw = (captures / (CASE + ".json")).read_bytes()
    lock = json.loads((captures / "capture-lock.json").read_text(encoding="utf-8"))
    if hashlib.sha256(raw).hexdigest() != lock["files"][CASE + ".json"]:
        raise ValueError("Frozen capture mismatch")
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work"):
        raise ValueError("Use a new ignored directory")
    output.mkdir(parents=True, exist_ok=False)
    paths = [
        Path(__file__).resolve(),
        ROOT / "docs/GROQ.md",
        ROOT / "scripts/value_comparison.py",
        ROOT / "scripts/development_evaluation.py",
        *sorted((ROOT / "backend").rglob("*.py")),
    ]
    record = {
        "kind": "groq-one-report-qualification-v2",
        "evidence_mode": args.evidence_mode,
        "model": base.identity,
        "knowledge_revision": revision,
        "case_id": CASE,
        "capture_sha256": hashlib.sha256(raw).hexdigest(),
        "sources": {
            p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths
        },
        "provider_starts": 0,
        "caps": {
            "provider_starts": 1,
            "input_bytes": 32000,
            "requested_output_tokens": args.output_tokens,
            "episode_seconds": 120,
        },
        "no_retry": True,
        "no_paid_fallback": True,
        "heldout_calls": 0,
        "limits": "One already-seen controlled failure. Selected evidence mode; one final report, no model-selected tools. Not comparative quality qualification.",
    }

    def persist():
        tmp = output / "result.tmp"
        tmp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        tmp.replace(output / "result.json")

    persist()
    settings = Settings("sqlite:///" + str(output / "replay.sqlite3"), allow_sqlite_preview=True)
    engine = make_engine(settings)
    Base.metadata.create_all(engine)
    sessions = sessions_for(engine)
    Registry(sessions).ensure_demo()
    repo = Repository(sessions, settings)
    snapshots = SnapshotStore(sessions)
    try:
        capture = json.loads(raw)
        snapshot = snapshots.create(
            SnapshotCreate(**capture, configuration_revision=DEMO_CONFIGURATION.revision)
        )
        admitted = repo.admit(
            IncidentCreate(
                application="shopping-demo",
                service="checkout",
                configuration_revision=DEMO_CONFIGURATION.revision,
                snapshot_id=snapshot["id"],
                title="Recorded checkout behavior",
                description="Investigate the captured checkout behavior. Distinguish observations from underlying causes and state missing evidence.",
                starts_at=capture["starts_at"],
                ends_at=capture["ends_at"],
            ),
            "groq-qualification",
        )
        claim = repo.claim()
        if claim is None or claim.investigation_id != admitted["investigation_id"]:
            raise RuntimeError("Qualification ownership mismatch")
        incident = repo.investigation(claim.investigation_id)["incident"]
        logs = EvidenceTools(sessions, NoLiveFallback())
        knowledge = RemoteKnowledge("http://127.0.0.1:18011", revision)
        with keep_lease(repo, claim):
            initial = initial_evidence(
                repo,
                claim,
                incident,
                logs,
                RunbookTool(knowledge),
                "eager_context" if args.evidence_mode == "eager" else "initial_rag",
            )
            report = Investigator(
                repo,
                OneShot(base, record, persist, args.output_tokens),
                Toolset(logs, knowledge),
                Limits(
                    model_calls=1,
                    tool_calls=6,
                    output_tokens_per_call=args.output_tokens,
                    total_reserved_output_tokens=args.output_tokens,
                    total_request_bytes=32000,
                ),
            ).run(claim, incident, initial)
            report.update(
                application=incident["application"],
                configuration_revision=incident["configuration_revision"],
                snapshot_id=snapshot["id"],
            )
            repo.finish(claim, report)
        record["saved"] = repo.investigation(claim.investigation_id)
        record["generated_report_completed"] = decision_success(record["saved"])
        persist()
        print(
            json.dumps(
                {
                    k: record.get(k)
                    for k in (
                        "model",
                        "provider_starts",
                        "outcome",
                        "http_status",
                        "generated_report_completed",
                        "usage",
                    )
                }
            )
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
