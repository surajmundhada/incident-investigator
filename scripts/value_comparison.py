"""Separate frozen development value comparison; dry-run is the default."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
from development_evaluation import CASES, NoLiveFallback, RemoteKnowledge  # noqa: E402
from investigator.agent.contracts import WORKFLOW_VERSION, Limits  # noqa: E402
from investigator.agent.lease import keep_lease  # noqa: E402
from investigator.agent.provider import GeminiProvider, ModelFailure  # noqa: E402
from investigator.agent.tools import Toolset, permitted_services  # noqa: E402
from investigator.agent.workflow import Investigator  # noqa: E402
from investigator.catalog import DEMO_CONFIGURATION  # noqa: E402
from investigator.config import Settings  # noqa: E402
from investigator.db import Base, make_engine, sessions_for  # noqa: E402
from investigator.knowledge.tool import RunbookTool  # noqa: E402
from investigator.registry import Registry  # noqa: E402
from investigator.repository import Repository  # noqa: E402
from investigator.schemas import IncidentCreate  # noqa: E402
from investigator.snapshots import EvidenceTools, SnapshotCreate, SnapshotStore  # noqa: E402

METHODS = ("initial_logs", "initial_rag", "eager_context", "agent")
CAPS = {
    "provider_starts": 12,
    "episodes": 8,
    "input_bytes_per_start": 32000,
    "aggregate_input_bytes": 384000,
    "reported_tokens_stop": 80000,
    "output_tokens_per_start": 1024,
    "spacing_seconds": 5,
    "active_seconds": 120,
    "agent_starts_per_episode": 3,
    "agent_tools_per_episode": 6,
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decision_success(saved):
    report = saved.get("report") or {}
    return (
        report.get("mode") == "agent_investigation"
        and report.get("termination_reason") == "report_completed"
    )


class CappedProvider:
    def __init__(self, base, study, row, persist, active):
        self.base, self.study, self.row, self.persist, self.active = (
            base,
            study,
            row,
            persist,
            active,
        )
        self.identity, self.origin = base.identity, base.origin

    def request(self, context, output_tokens):
        request = self.base.request(context, min(output_tokens, 1024))
        if not self.active:
            # Keep identical declaration schemas; constrain only the allowed action.
            request["toolConfig"]["functionCallingConfig"]["allowedFunctionNames"] = [
                "finish_investigation"
            ]
        return request

    def invoke(self, request, remaining_seconds):
        encoded = json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode()
        count = 3 if self.active else 1
        if (
            self.study.get("stop")
            or len(encoded) > 32000
            or self.study["provider_starts"] >= 12
            or self.study["input_bytes"] + len(encoded) > 384000
            or self.study["reported_tokens"] >= 80000
            or len(self.row["traces"]) >= count
        ):
            self.study["stop"] = self.study.get("stop") or "budget_exhausted"
            self.persist()
            raise ModelFailure("batch_budget")
        delay = max(0, 5 - (time.time() - self.study.get("last_start", 0)))
        if delay >= remaining_seconds:
            self.study["stop"] = "insufficient_time"
            self.persist()
            raise ModelFailure("batch_budget")
        if delay:
            time.sleep(delay)
        trace = {
            "outcome": "reserved_unknown",
            "input_bytes": len(encoded),
            "request_sha256": hashlib.sha256(encoded).hexdigest(),
            "context": json.loads(request["contents"][0]["parts"][0]["text"]),
        }
        self.row["traces"].append(trace)
        self.study["provider_starts"] += 1
        self.study["input_bytes"] += len(encoded)
        self.study["last_start"] = time.time()
        self.persist()
        started = time.perf_counter()
        try:
            reply = self.base.invoke(request, remaining_seconds - delay)
        except ModelFailure as exc:
            trace.update(outcome=exc.code, http_status=exc.status_code, usage=exc.usage)
            if exc.usage:
                self.study["reported_tokens"] += exc.usage["total"]
            self.study["stop"] = "provider_error"
            self.persist()
            raise
        except Exception:
            self.study["stop"] = "unknown_provider_outcome"
            self.persist()
            raise
        finally:
            trace["elapsed_seconds"] = time.perf_counter() - started
            self.persist()
        trace.update(
            outcome="returned",
            decision=reply.decision.model_dump(mode="json"),
            usage=reply.usage,
            served_model=reply.model_version,
        )
        self.study["reported_tokens"] += reply.usage["total"]
        if self.study["reported_tokens"] >= 80000:
            self.study["stop"] = "reported_token_limit"
        self.persist()
        return reply


def initial_evidence(repo, claim, incident, logs, runbooks, method):
    services = (
        sorted(permitted_services(incident)) if method == "eager_context" else [incident["service"]]
    )
    rows = []
    for service in services:
        payload = logs.collect({**incident, "service": service})
        rows.append(repo.record_evidence(claim, "value.logs." + service, payload))
    if runbooks is not None:
        caller = next(row for row in rows if row["service"] == incident["service"])
        rows.append(
            repo.record_evidence(claim, "value.runbooks", runbooks.collect(incident, caller))
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--credentials-file", type=Path)
    parser.add_argument("--confirm-free-tier", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        print(
            json.dumps(
                {
                    "cases": list(CASES),
                    "methods": METHODS,
                    "caps": CAPS,
                    "actual_provider_starts": 0,
                }
            )
        )
        return
    if WORKFLOW_VERSION != "bounded-investigator-v7":
        parser.error(
            "Historical v1 execution is locked: current workflow needs a new frozen protocol"
        )
    if not args.confirm_free_tier or not args.credentials_file:
        parser.error("Explicit Free-tier confirmation and local credentials file required")
    values = {}
    for line in args.credentials_file.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep:
            values[name.strip()] = value.strip().strip("\"'")
    if values.get("GEMINI_FREE_TIER_CONFIRMED") != "1":
        raise ValueError("Free-tier access required")
    base = GeminiProvider(
        values["GEMINI_MODEL"], values["GEMINI_API_KEY"], free_tier_confirmed=True
    )
    with httpx.Client(base_url="http://127.0.0.1:18011", timeout=20, trust_env=False) as client:
        response = client.post(
            "/api/knowledge/search",
            json={"query": "checkout payment unavailable", "service": "checkout"},
        )
        response.raise_for_status()
        guidance = response.json()
        if not guidance["hits"]:
            raise ValueError("Reference guidance unavailable")
        revision = guidance["revision"]
    captures = ROOT / "evaluation/diagnosis-v2/captures"
    lock = json.loads((captures / "capture-lock.json").read_text(encoding="utf-8"))
    for case in CASES:
        if sha(captures / (case + ".json")) != lock["files"][case + ".json"]:
            raise ValueError("Frozen capture mismatch")
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work"):
        raise ValueError("Use new ignored output directory")
    output.mkdir(parents=True, exist_ok=False)
    paths = [
        Path(__file__).resolve(),
        ROOT / "scripts/development_evaluation.py",
        ROOT / "docs/VALUE_COMPARISON_PROTOCOL.md",
        *sorted((ROOT / "backend").rglob("*.py")),
        *sorted((ROOT / "knowledge").rglob("*")),
    ]
    paths += [captures / (case + ".json") for case in CASES]
    study = {
        "kind": "development-value-comparison-v1",
        "caps": CAPS,
        "planned_episodes": 8,
        "cases": list(CASES),
        "methods": METHODS,
        "sources": {p.relative_to(ROOT).as_posix(): sha(p) for p in paths if p.is_file()},
        "knowledge_revision": revision,
        "model": base.identity,
        "provider_starts": 0,
        "input_bytes": 0,
        "reported_tokens": 0,
        "rows": [],
        "heldout_calls": 0,
        "limits": "Two already-seen controlled development windows. No independent usefulness or method superiority claim. Eager baseline gathers the same permitted service logs up front with the same initial caller runbook retrieval; it is not codebase scanning or all-document stuffing.",
    }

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
    repo = Repository(sessions, settings)
    snapshots = SnapshotStore(sessions)
    logs = EvidenceTools(sessions, NoLiveFallback())
    knowledge = RemoteKnowledge("http://127.0.0.1:18011", revision)
    try:
        for case in CASES:
            capture = json.loads((captures / (case + ".json")).read_text(encoding="utf-8"))
            for method in METHODS:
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
                    case + ":" + method,
                )
                claim = repo.claim()
                if claim is None or claim.investigation_id != admitted["investigation_id"]:
                    raise RuntimeError("Replay ownership mismatch")
                incident = repo.investigation(claim.investigation_id)["incident"]
                row = {"case_id": case, "method": method, "traces": []}
                study["rows"].append(row)
                persist()
                runbooks = None if method == "initial_logs" else RunbookTool(knowledge)
                started = time.perf_counter()
                with keep_lease(repo, claim):
                    initial = initial_evidence(repo, claim, incident, logs, runbooks, method)
                    row["initial_log_records"] = sum(len(r.get("records", [])) for r in initial)
                    row["initial_evidence_sources"] = len(initial)
                    report = Investigator(
                        repo,
                        CappedProvider(base, study, row, persist, method == "agent"),
                        Toolset(logs, knowledge),
                        Limits(
                            model_calls=3 if method == "agent" else 1,
                            tool_calls=6,
                            output_tokens_per_call=1024,
                            total_reserved_output_tokens=3072,
                            total_request_bytes=96000,
                        ),
                    ).run(claim, incident, initial)
                    report.update(
                        application=incident["application"],
                        configuration_revision=incident["configuration_revision"],
                        snapshot_id=snapshot["id"],
                    )
                    repo.finish(claim, report)
                row.update(
                    saved=repo.investigation(claim.investigation_id),
                    elapsed_seconds=time.perf_counter() - started,
                )
                row["generated_report_completed"] = decision_success(row["saved"])
                persist()
                print(
                    json.dumps(
                        {
                            "episodes": len(study["rows"]),
                            "method": method,
                            "generated_report_completed": row["generated_report_completed"],
                            "provider_starts": study["provider_starts"],
                            "stop": study.get("stop"),
                        }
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
