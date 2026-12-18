"""One optional structured report qualification; default makes zero requests."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
from development_evaluation import NoLiveFallback, RemoteKnowledge  # noqa: E402
from investigator.agent.lease import keep_lease  # noqa: E402
from investigator.agent.provider import ModelFailure  # noqa: E402
from investigator.agent.tools import Toolset  # noqa: E402
from investigator.catalog import DEMO_CONFIGURATION  # noqa: E402
from investigator.config import Settings  # noqa: E402
from investigator.db import Base, make_engine, sessions_for  # noqa: E402
from investigator.knowledge.tool import RunbookTool  # noqa: E402
from investigator.registry import Registry  # noqa: E402
from investigator.report_provider import (  # noqa: E402
    REPORT_PROMPT_HASH,
    REPORT_PROMPT_VERSION,
    GroqReportProvider,
)
from investigator.reporting import WORKFLOW, EvidenceReporter  # noqa: E402
from investigator.repository import Repository  # noqa: E402
from investigator.schemas import IncidentCreate  # noqa: E402
from investigator.snapshots import EvidenceTools, SnapshotCreate, SnapshotStore  # noqa: E402
from value_comparison import initial_evidence  # noqa: E402

CASE = "a2783e843d9b4864a9f9f913a1466de2"
CAPS = {
    "provider_starts": 1,
    "input_bytes": 32000,
    "requested_output_tokens": 2048,
    "episode_seconds": 120,
    "tool_starts": 6,
}


class ReservedReport:
    def __init__(self, base, record, persist):
        self.base, self.record, self.persist = base, record, persist
        self.identity, self.origin = base.identity, base.origin

    def request(self, context, output_tokens):
        return self.base.request(context, min(2048, output_tokens))

    def invoke(self, request, seconds):
        encoded = json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode()
        if self.record["provider_starts"] or len(encoded) > 32000:
            raise ModelFailure("qualification_budget")
        self.record.update(
            provider_starts=1,
            outcome="reserved_unknown",
            input_bytes=len(encoded),
            request_digest=hashlib.sha256(encoded).hexdigest(),
        )
        self.persist()
        try:
            reply = self.base.invoke(request, seconds)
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
        self.record.update(
            outcome="returned",
            usage=reply.usage,
            served_model=reply.model_version,
            returned_draft=reply.draft.model_dump(mode="json"),
        )
        self.persist()
        return reply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--confirm-free-tier", action="store_true")
    parser.add_argument("--credentials-file", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.execute:
        print(
            json.dumps(
                {
                    "caps": CAPS,
                    "workflow": WORKFLOW,
                    "prompt_version": REPORT_PROMPT_VERSION,
                    "actual_provider_starts": 0,
                    "model": "groq-json:openai/gpt-oss-120b",
                    "mode": "deterministic collection plus one structured JSON report; no native tools",
                    "case": CASE,
                }
            )
        )
        return
    if not args.confirm_free_tier or args.credentials_file is None:
        parser.error(
            "A new explicit one-start approval, private credentials and Free-plan confirmation are required"
        )
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work") or output == ROOT / "work" or output.exists():
        raise ValueError("Use a new ignored child directory; no reruns")
    values = {}
    for line in args.credentials_file.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip().strip("\"'")
    provider = GroqReportProvider(
        "openai/gpt-oss-120b",
        values.get("GROQ_API_KEY", ""),
        free_tier_confirmed=values.get("GROQ_FREE_TIER_CONFIRMED") == "1",
    )
    captures = ROOT / "evaluation/diagnosis-v2/captures"
    raw = (captures / (CASE + ".json")).read_bytes()
    lock = json.loads((captures / "capture-lock.json").read_text(encoding="utf-8"))
    if hashlib.sha256(raw).hexdigest() != lock["files"][CASE + ".json"]:
        raise ValueError("Development capture changed")
    with httpx.Client(base_url="http://127.0.0.1:18011", trust_env=False, timeout=15) as client:
        response = client.post(
            "/api/knowledge/search",
            json={
                "query": "checkout errors dependency troubleshooting",
                "service": "checkout",
                "profile": "baseline",
            },
        )
        response.raise_for_status()
        guidance = response.json()
    if not guidance.get("hits") or guidance.get("availability") != "available":
        raise ValueError("Available pinned guidance required")
    paths = [
        *sorted((ROOT / "backend").rglob("*.py")),
        Path(__file__).resolve(),
        ROOT / "docs/RELIABLE_REPORTS.md",
    ]
    record = {
        "kind": "structured-report-qualification-v2",
        "workflow": WORKFLOW,
        "prompt_version": REPORT_PROMPT_VERSION,
        "prompt_hash": REPORT_PROMPT_HASH,
        "model": provider.identity,
        "provider_starts": 0,
        "caps": CAPS,
        "case_id": CASE,
        "capture_digest": hashlib.sha256(raw).hexdigest(),
        "knowledge_revision": guidance["revision"],
        "sources": {
            p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths
        },
        "heldout_calls": 0,
        "no_retry": True,
        "no_paid_fallback": True,
        "limits": "One already-seen controlled case; not comparative quality evidence or general reliability.",
    }
    output.mkdir(parents=True, exist_ok=False)

    def persist():
        temp = output / "result.tmp"
        temp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        temp.replace(output / "result.json")

    persist()
    settings = Settings("sqlite:///" + str(output / "replay.sqlite3"), allow_sqlite_preview=True)
    engine = make_engine(settings)
    Base.metadata.create_all(engine)
    sessions = sessions_for(engine)
    Registry(sessions).ensure_demo()
    repo = Repository(sessions, settings)
    try:
        capture = json.loads(raw)
        snapshot = SnapshotStore(sessions).create(
            SnapshotCreate(**capture, configuration_revision=DEMO_CONFIGURATION.revision)
        )
        iid = repo.admit(
            IncidentCreate(
                application="shopping-demo",
                service="checkout",
                configuration_revision=DEMO_CONFIGURATION.revision,
                snapshot_id=snapshot["id"],
                title="Recorded checkout behavior",
                description="Separate observed failures from unconfirmed underlying causes.",
                starts_at=capture["starts_at"],
                ends_at=capture["ends_at"],
            ),
            "structured-report-qualification",
        )["investigation_id"]
        claim = repo.claim()
        if claim is None or claim.investigation_id != iid:
            raise RuntimeError("Qualification ownership mismatch")
        incident = repo.investigation(iid)["incident"]
        logs = EvidenceTools(sessions, NoLiveFallback())
        knowledge = RemoteKnowledge("http://127.0.0.1:18011", guidance["revision"])
        with keep_lease(repo, claim):
            initial = initial_evidence(
                repo, claim, incident, logs, RunbookTool(knowledge), "initial_rag"
            )
            report = EvidenceReporter(
                repo, Toolset(logs), ReservedReport(provider, record, persist)
            ).run(claim, incident, initial)
            report.update(
                application=incident["application"],
                configuration_revision=incident["configuration_revision"],
                snapshot_id=snapshot["id"],
            )
            repo.finish(claim, report)
        record.update(
            saved=repo.investigation(iid),
            generated_report_completed=report.get("analysis_status") == "complete",
        )
        persist()
        print(
            json.dumps(
                {
                    key: record.get(key)
                    for key in (
                        "provider_starts",
                        "outcome",
                        "http_status",
                        "provider_code",
                        "usage",
                        "generated_report_completed",
                    )
                }
            )
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
