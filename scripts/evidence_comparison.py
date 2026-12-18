"""Freeze or simulate the new development protocol. No hosted execution is implemented."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
from development_evaluation import CASES, NoLiveFallback  # noqa: E402
from investigator.agent.contracts import WORKFLOW_VERSION, Decision, Limits  # noqa: E402
from investigator.agent.prompt import PROMPT_HASH  # noqa: E402
from investigator.agent.provider import Reply  # noqa: E402
from investigator.agent.tools import Toolset  # noqa: E402
from investigator.agent.workflow import Investigator  # noqa: E402
from investigator.catalog import DEMO_CONFIGURATION  # noqa: E402
from investigator.config import Settings  # noqa: E402
from investigator.db import Base, make_engine, sessions_for  # noqa: E402
from investigator.registry import Registry  # noqa: E402
from investigator.repository import Repository  # noqa: E402
from investigator.schemas import IncidentCreate  # noqa: E402
from investigator.snapshots import EvidenceTools, SnapshotCreate, SnapshotStore  # noqa: E402
from value_comparison import initial_evidence  # noqa: E402

METHODS = {
    "initial_logs": {
        "initial": "initial_logs",
        "rag": False,
        "policy": "disabled_for_comparison",
        "starts": 1,
    },
    "initial_rag": {
        "initial": "initial_rag",
        "rag": True,
        "policy": "disabled_for_comparison",
        "starts": 1,
    },
    "deterministic_rag": {"initial": "initial_rag", "rag": True, "policy": "bounded", "starts": 1},
    "eager_rag": {
        "initial": "eager_context",
        "rag": True,
        "policy": "disabled_for_comparison",
        "starts": 1,
    },
    "bounded_agent": {"initial": "initial_rag", "rag": True, "policy": "bounded", "starts": 2},
}
PROPOSED_CAPS = {
    "episodes": 10,
    "provider_starts": 12,
    "input_bytes_per_start": 32000,
    "aggregate_input_bytes": 384000,
    "requested_output_tokens_per_start": 2048,
    "reported_token_stop_threshold": 80000,
    "spacing_seconds": 60,
    "episode_active_seconds": 120,
    "tool_starts_per_episode": 6,
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def new_directory(path):
    path = path.resolve()
    if not path.is_relative_to(ROOT / "work") or path == ROOT / "work":
        raise ValueError("Use a new ignored child directory under work")
    path.mkdir(parents=True, exist_ok=False)
    return path


def locked_captures():
    directory = ROOT / "evaluation/diagnosis-v2/captures"
    lock = json.loads((directory / "capture-lock.json").read_text(encoding="utf-8"))
    result = {}
    for case in CASES:
        path = directory / (case + ".json")
        if digest(path) != lock["files"][path.name]:
            raise ValueError("Selected development capture changed")
        result[case] = path
    return result


def specification():
    return {
        "kind": "dependency-evidence-comparison-v1",
        "workflow": WORKFLOW_VERSION,
        "prompt_hash": PROMPT_HASH,
        "model": "groq:openai/gpt-oss-120b",
        "cases": list(CASES),
        "methods": METHODS,
        "proposed_caps": PROPOSED_CAPS,
        "authorized_provider_starts": 0,
        "hosted_execution_enabled": False,
        "limits": "Already-seen controlled development examples; not independent quality evidence. Proposed caps are not approval.",
    }


def freeze(output):
    captures = locked_captures()
    # Fixed loopback retrieval only. No credentials or generation endpoint.
    with httpx.Client(base_url="http://127.0.0.1:18011", trust_env=False, timeout=15) as client:
        response = client.post(
            "/api/knowledge/search",
            json={
                "query": "checkout errors dependency troubleshooting",
                "service": "checkout",
                "application": "shopping-demo",
                "environment": "local",
                "release": "demo-v1",
                "profile": "baseline",
            },
        )
        response.raise_for_status()
        guidance = response.json()
    if (
        guidance.get("availability") != "available"
        or not guidance.get("hits")
        or not guidance.get("revision")
    ):
        raise ValueError("A nonempty available pinned guidance bundle is required")
    paths = [
        *sorted((ROOT / "backend").rglob("*.py")),
        *captures.values(),
        ROOT / "docs/EVIDENCE_COMPARISON_PROTOCOL.md",
        ROOT / "scripts/evidence_comparison.py",
        ROOT / "scripts/value_comparison.py",
        ROOT / "scripts/development_evaluation.py",
        ROOT / "scripts/qualify_groq.py",
    ]
    plan = {
        **specification(),
        "sources": {p.relative_to(ROOT).as_posix(): digest(p) for p in paths},
        "guidance": guidance,
        "guidance_sha256": hashlib.sha256(
            json.dumps(guidance, sort_keys=True).encode()
        ).hexdigest(),
        "configuration_revision": DEMO_CONFIGURATION.revision,
    }
    directory = new_directory(output)
    (directory / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return plan


def verify(plan):
    if plan["workflow"] != WORKFLOW_VERSION or plan["prompt_hash"] != PROMPT_HASH:
        raise ValueError("Workflow or prompt changed after freeze")
    if plan["methods"] != METHODS or plan["cases"] != list(CASES):
        raise ValueError("Comparison assignments changed")
    if plan["configuration_revision"] != DEMO_CONFIGURATION.revision:
        raise ValueError("Reviewed configuration changed")
    if (
        hashlib.sha256(json.dumps(plan["guidance"], sort_keys=True).encode()).hexdigest()
        != plan["guidance_sha256"]
    ):
        raise ValueError("Frozen guidance changed")
    for name, expected in plan["sources"].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or digest(path) != expected:
            raise ValueError("Frozen source changed: " + name)


class FrozenRunbooks:
    def __init__(self, guidance):
        self.guidance = guidance

    def collect(self, incident, caller):
        # One identical caller-guidance bundle in every RAG arm; no live retrieval.
        return json.loads(json.dumps(self.guidance))


class ScriptedControl:
    identity = "scripted:control-flow-only"
    origin = "scripted_test"

    def __init__(self, active=False):
        self.active, self.calls = active, 0

    def request(self, context, output_tokens):
        return context

    def invoke(self, request, remaining_seconds):
        self.calls += 1
        if self.active and self.calls == 1:
            decision = Decision(name="get_service_dependencies", arguments={"service": "checkout"})
        else:
            decision = Decision(
                name="finish_investigation",
                arguments={
                    "summary": "Scripted control-flow check; no diagnosis was evaluated.",
                    "observations": [],
                    "hypotheses": [],
                    "missing_evidence": [],
                    "suggested_checks": [],
                    "conclusion": "inconclusive",
                },
            )
        return Reply(decision, {"input": 0, "output": 0, "thought": 0, "total": 0})


def simulate(plan, output):
    verify(plan)
    directory = new_directory(output)
    settings = Settings(
        "sqlite:///" + str(directory / "simulation.sqlite3"), allow_sqlite_preview=True
    )
    engine = make_engine(settings)
    Base.metadata.create_all(engine)
    sessions = sessions_for(engine)
    Registry(sessions).ensure_demo()
    repo, snapshots = Repository(sessions, settings), SnapshotStore(sessions)
    logs = EvidenceTools(sessions, NoLiveFallback())
    result = {
        "kind": "scripted-control-flow-simulation",
        "actual_provider_starts": 0,
        "planned_episodes": len(CASES) * len(METHODS),
        "rows": [],
        "limits": "Mechanical acquisition/counter checks only. No AI report quality, latency or token benchmark.",
    }
    try:
        for case, path in locked_captures().items():
            capture = json.loads(path.read_text(encoding="utf-8"))
            snapshot = snapshots.create(
                SnapshotCreate(**capture, configuration_revision=DEMO_CONFIGURATION.revision)
            )
            for method, spec in METHODS.items():
                admitted = repo.admit(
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
                    case + ":" + method,
                )
                claim = repo.claim()
                if claim is None or claim.investigation_id != admitted["investigation_id"]:
                    raise RuntimeError("Simulation ownership mismatch")
                incident = repo.investigation(claim.investigation_id)["incident"]
                guidance = FrozenRunbooks(plan["guidance"]) if spec["rag"] else None
                initial = initial_evidence(repo, claim, incident, logs, guidance, spec["initial"])
                report = Investigator(
                    repo,
                    ScriptedControl(method == "bounded_agent"),
                    Toolset(logs),
                    Limits(model_calls=spec["starts"], tool_calls=6),
                    dependency_policy=spec["policy"],
                ).run(claim, incident, initial)
                repo.finish(claim, report)
                usage = report["usage"]
                assert usage["tool_calls_started"] == (
                    usage["initial_tool_calls"]
                    + usage["policy_tool_calls_started"]
                    + usage["model_selected_tool_calls_started"]
                )
                result["rows"].append(
                    {
                        "case": case,
                        "method": method,
                        "policy": spec["policy"],
                        "scripted_decisions": usage["model_calls"],
                        "initial_reads": usage["initial_tool_calls"],
                        "policy_reads": usage["policy_tool_calls_started"],
                        "model_selected_reads": usage["model_selected_tool_calls_started"],
                        "completeness": report["evidence_completeness"],
                        "termination_reason": report["termination_reason"],
                    }
                )
                (directory / "results.json").write_text(
                    json.dumps(result, indent=2), encoding="utf-8"
                )
    finally:
        engine.dispose()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--freeze", action="store_true")
    action.add_argument("--simulate", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.freeze and args.simulate is None:
        print(json.dumps(specification(), indent=2))
        return
    if args.output is None:
        parser.error("A new --output directory is required")
    if args.freeze:
        plan = freeze(args.output)
        print(
            json.dumps(
                {
                    "frozen": True,
                    "cases": len(plan["cases"]),
                    "methods": len(plan["methods"]),
                    "provider_starts": 0,
                }
            )
        )
    else:
        result = simulate(json.loads(args.simulate.read_text(encoding="utf-8")), args.output)
        print(json.dumps({"simulation_rows": len(result["rows"]), "actual_provider_starts": 0}))


if __name__ == "__main__":
    main()
