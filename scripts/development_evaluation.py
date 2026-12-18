"""One separately authorized development qualification; never retries a saved run."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "evaluation/diagnosis-v2")]

import httpx
from investigator.agent.contracts import WORKFLOW_VERSION, Limits
from investigator.agent.provider import GeminiProvider, ModelFailure
from investigator.catalog import DEMO_CONFIGURATION
from investigator.config import Settings
from investigator.db import Base, make_engine, sessions_for
from investigator.knowledge.store import KnowledgeUnavailable
from investigator.knowledge.tool import RunbookTool
from investigator.registry import Registry
from investigator.repository import Repository
from investigator.schemas import IncidentCreate
from investigator.snapshots import EvidenceTools, SnapshotCreate, SnapshotStore
from investigator.worker import run_once

CASES = ("129a2744bd47467ab2ca1f7df457a860", "a2783e843d9b4864a9f9f913a1466de2")
CAPS = dict(
    provider_starts=10,
    input_bytes_per_start=32000,
    aggregate_input_bytes=320000,
    reported_tokens=60000,
    output_tokens_per_start=1024,
    minimum_spacing_seconds=5,
    episodes=6,
    tools_per_episode=6,
    seconds_per_episode=120,
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RemoteKnowledge:
    profile = "baseline"

    def __init__(self, origin, revision):
        self.origin, self.revision = origin, revision

    def search(self, request):
        if request.revision not in (None, self.revision):
            raise KnowledgeUnavailable("Pinned revision mismatch")
        with httpx.Client(base_url=self.origin, timeout=20, trust_env=False) as client:
            result = client.post(
                "/api/knowledge/search",
                json={**request.model_dump(), "revision": self.revision, "profile": "baseline"},
            )
            result.raise_for_status()
            result = result.json()
        if result["revision"] != self.revision:
            raise KnowledgeUnavailable("Returned revision mismatch")
        return result


class NoLiveFallback:
    def collect(self, incident):
        raise RuntimeError("Recorded qualification cannot fetch live evidence")


class BudgetProvider:
    def __init__(self, base, study, row, persist, active):
        self.base, self.study, self.row, self.persist = base, study, row, persist
        self.identity, self.origin = base.identity, base.origin
        self.active = active

    def request(self, context, output_tokens):
        request = self.base.request(context, min(output_tokens, 1024))
        if not self.active:
            request["tools"][0]["functionDeclarations"] = [
                v
                for v in request["tools"][0]["functionDeclarations"]
                if v["name"] == "finish_investigation"
            ]
            request["toolConfig"]["functionCallingConfig"]["allowedFunctionNames"] = [
                "finish_investigation"
            ]
        return request

    def invoke(self, request, remaining_seconds):
        size = len(json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode())
        limit = 3 if self.active else 1
        if (
            size > 32000
            or self.study["calls_started"] >= 10
            or len(self.row["traces"]) >= limit
            or self.study["input_bytes"] + size > 320000
            or self.study["reported_tokens"] >= 60000
            or self.study.get("stop")
        ):
            self.study["stop"] = self.study.get("stop") or "budget_exhausted"
            self.persist()
            raise ModelFailure("batch_budget")
        delay = max(0, 5 - (time.time() - self.study.get("last_call_started", 0)))
        if delay >= remaining_seconds:
            self.study["stop"] = "insufficient_episode_time"
            self.persist()
            raise ModelFailure("batch_budget")
        if delay:
            time.sleep(delay)
        trace = {
            "outcome": "reserved_unknown",
            "request_sha256": hashlib.sha256(
                json.dumps(request, sort_keys=True).encode()
            ).hexdigest(),
            "context": json.loads(request["contents"][0]["parts"][0]["text"]),
            "input_bytes": size,
        }
        self.row["traces"].append(trace)
        self.study["calls_started"] += 1
        self.study["input_bytes"] += size
        self.study["last_call_started"] = time.time()
        self.persist()
        try:
            reply = self.base.invoke(request, remaining_seconds - delay)
        except ModelFailure as exc:
            trace.update(outcome=exc.code, usage=exc.usage)
            if exc.usage:
                self.study["reported_tokens"] += exc.usage["total"]
            self.study["stop"] = "provider_error"
            self.persist()
            raise
        except Exception:
            self.study["stop"] = "unknown_provider_outcome"
            self.persist()
            raise
        self.study["reported_tokens"] += reply.usage["total"]
        trace.update(
            outcome="returned",
            decision=reply.decision.model_dump(mode="json"),
            usage=reply.usage,
            model_version=reply.model_version,
        )
        if self.study["reported_tokens"] >= 60000:
            self.study["stop"] = "reported_token_limit"
        self.persist()
        return reply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--credentials-file", type=Path, required=True)
    parser.add_argument("--confirm-free-tier", action="store_true")
    parser.add_argument("--api", default="http://127.0.0.1:18011")
    args = parser.parse_args()
    if WORKFLOW_VERSION != "bounded-investigator-v5":
        parser.error("Historical development execution is locked; use a new frozen protocol")
    if not args.confirm_free_tier or not args.api.startswith("http://127.0.0.1:"):
        parser.error("Explicit Free-tier confirmation and loopback API required")
    values = {}
    for line in args.credentials_file.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep:
            values[name.strip()] = value.strip().strip("\"'")
    if values.get("GEMINI_FREE_TIER_CONFIRMED") != "1":
        raise ValueError("Free-tier access is not locally confirmed")
    provider = GeminiProvider(
        values["GEMINI_MODEL"], values["GEMINI_API_KEY"], free_tier_confirmed=True
    )
    with httpx.Client(base_url=args.api, timeout=20, trust_env=False) as client:
        reply = client.post(
            "/api/knowledge/search",
            json={"query": "payment unavailable checkout errors", "service": "checkout"},
        )
        reply.raise_for_status()
        revision = reply.json()["revision"]
        if not reply.json()["hits"]:
            raise ValueError("Qualification needs available guidance")
    captures = ROOT / "evaluation/diagnosis-v2/captures"
    lock = json.loads((captures / "capture-lock.json").read_text(encoding="utf-8"))
    for case in CASES:
        name = case + ".json"
        if digest(captures / name) != lock["files"][name]:
            raise ValueError("Selected development capture differs from frozen bytes")
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work"):
        raise ValueError("Output must be a new ignored work directory")
    output.mkdir(parents=True, exist_ok=False)
    paths = [
        Path(__file__).resolve(),
        ROOT / "docs/NEXT_EVALUATION.md",
        *sorted((ROOT / "backend").rglob("*.py")),
        *sorted((ROOT / "knowledge").rglob("*")),
    ]
    paths += [captures / (case + ".json") for case in CASES]
    study = dict(
        kind="development_qualification_v2",
        caps=CAPS,
        planned_episodes=6,
        case_ids=list(CASES),
        methods=["logs_only", "rag", "agent"],
        knowledge_revision=revision,
        model=provider.identity,
        sources={p.relative_to(ROOT).as_posix(): digest(p) for p in paths if p.is_file()},
        calls_started=0,
        input_bytes=0,
        reported_tokens=0,
        rows=[],
        heldout_calls=0,
        interpretation="Already-seen development mechanics qualification; no method superiority or independent generalization claim",
    )

    def persist():
        temp = output / "results.tmp"
        temp.write_text(json.dumps(study, indent=2), encoding="utf-8")
        temp.replace(output / "results.json")

    persist()
    settings = Settings("sqlite:///" + str(output / "replay.sqlite3"), allow_sqlite_preview=True)
    engine = make_engine(settings)
    Base.metadata.create_all(engine)
    sessions = sessions_for(engine)
    Registry(sessions).ensure_demo()
    repo, snapshots = Repository(sessions, settings), SnapshotStore(sessions)
    logs = EvidenceTools(sessions, NoLiveFallback())
    try:
        for case in CASES:
            captured = json.loads((captures / (case + ".json")).read_text(encoding="utf-8"))
            for method in ("logs_only", "rag", "agent"):
                snapshot = snapshots.create(
                    SnapshotCreate(**captured, configuration_revision=DEMO_CONFIGURATION.revision)
                )
                admitted = repo.admit(
                    IncidentCreate(
                        application="shopping-demo",
                        service="checkout",
                        configuration_revision=DEMO_CONFIGURATION.revision,
                        snapshot_id=snapshot["id"],
                        title="Recorded checkout behavior",
                        description="Investigate the captured checkout behavior. Distinguish observations from underlying causes and state missing evidence.",
                        starts_at=captured["starts_at"],
                        ends_at=captured["ends_at"],
                    ),
                    case + ":" + method,
                )
                row = dict(
                    case_id=case,
                    method=method,
                    investigation_id=admitted["investigation_id"],
                    traces=[],
                )
                study["rows"].append(row)
                persist()
                active = method == "agent"
                wrapped = BudgetProvider(provider, study, row, persist, active)
                runbooks = (
                    None
                    if method == "logs_only"
                    else RunbookTool(RemoteKnowledge(args.api, revision))
                )
                started = time.perf_counter()
                run_once(
                    repo,
                    logs,
                    runbooks,
                    wrapped,
                    Limits(
                        model_calls=3 if active else 1,
                        tool_calls=6,
                        active_seconds=120,
                        output_tokens_per_call=1024,
                        total_reserved_output_tokens=3072,
                        total_request_bytes=96000,
                    ),
                )
                row.update(
                    saved=repo.investigation(admitted["investigation_id"]),
                    elapsed_seconds=time.perf_counter() - started,
                )
                persist()
                print(
                    json.dumps(
                        dict(
                            episodes=len(study["rows"]),
                            method=method,
                            calls_started=study["calls_started"],
                            stop=study.get("stop"),
                        )
                    ),
                    flush=True,
                )
                if study.get("stop"):
                    return
        study["stop"] = "completed"
        persist()
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
