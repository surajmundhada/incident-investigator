"""Freeze, simulate or explicitly execute a new report-only development comparison.

Default prints a proposal and makes no request. Stopped outputs cannot be resumed.
"""

import argparse
import copy
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
from development_evaluation import CASES, NoLiveFallback  # noqa: E402
from investigator.agent.contracts import Limits, ReportDraft  # noqa: E402
from investigator.agent.lease import keep_lease  # noqa: E402
from investigator.agent.provider import ModelFailure  # noqa: E402
from investigator.agent.security import SECURITY_VERSION  # noqa: E402
from investigator.agent.tools import Toolset  # noqa: E402
from investigator.catalog import DEMO_CONFIGURATION  # noqa: E402
from investigator.config import Settings  # noqa: E402
from investigator.db import Base, make_engine, sessions_for  # noqa: E402
from investigator.registry import Registry  # noqa: E402
from investigator.report_provider import (  # noqa: E402
    REPORT_PROMPT_HASH,
    GroqReportProvider,
    ReportReply,
    wire_schema,
)
from investigator.report_review import REVIEW_VERSION  # noqa: E402
from investigator.reporting import WORKFLOW, EvidenceReporter  # noqa: E402
from investigator.repository import Repository  # noqa: E402
from investigator.schemas import IncidentCreate  # noqa: E402
from investigator.snapshots import EvidenceTools, SnapshotCreate, SnapshotStore  # noqa: E402
from value_comparison import initial_evidence  # noqa: E402

MODEL = "groq-json:openai/gpt-oss-120b"
METHODS = {
    "caller_logs": {"initial": "initial_logs", "rag": False, "policy": "disabled_for_comparison"},
    "caller_rag": {"initial": "initial_rag", "rag": True, "policy": "disabled_for_comparison"},
    "bounded_rag": {"initial": "initial_rag", "rag": True, "policy": "bounded"},
    "eager_rag": {"initial": "eager_context", "rag": True, "policy": "disabled_for_comparison"},
}
CAPS = {
    "provider_starts": 8,
    "input_bytes_per_start": 32000,
    "aggregate_input_bytes": 256000,
    "output_tokens_per_start": 2048,
    "reported_token_stop_threshold": 80000,
    "minimum_spacing_seconds": 60,
    "episode_seconds": 120,
    "tool_starts": 6,
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def new_directory(path):
    path = path.resolve()
    if not path.is_relative_to(ROOT / "work") or path == ROOT / "work":
        raise ValueError("Use a new ignored child directory under work")
    path.mkdir(parents=True, exist_ok=False)
    return path


def selected_captures():
    directory = ROOT / "evaluation/diagnosis-v2/captures"
    lock = json.loads((directory / "capture-lock.json").read_text(encoding="utf-8"))
    paths = {case: directory / (case + ".json") for case in CASES}
    if any(sha(path) != lock["files"][path.name] for path in paths.values()):
        raise ValueError("Selected development capture changed")
    return paths


def assignments():
    # Fixed before outcomes; alternate context sizes instead of selecting order later.
    return [{"case": case, "method": method} for case in CASES for method in METHODS]


def specification():
    return {
        "kind": "structured-report-comparison-v1",
        "workflow": WORKFLOW,
        "prompt_hash": REPORT_PROMPT_HASH,
        "security_version": SECURITY_VERSION,
        "review_policy_version": REVIEW_VERSION,
        "wire_schema_sha256": canonical(wire_schema()),
        "model": MODEL,
        "cases": list(CASES),
        "methods": copy.deepcopy(METHODS),
        "episodes": assignments(),
        "caps": dict(CAPS),
        "authorized_provider_starts": 0,
        "limits": "Two already-seen correlated controlled cases; not independent quality evidence. Explicit fresh approval is required for execution.",
    }


def source_paths():
    return [
        *sorted((ROOT / "backend").rglob("*.py")),
        ROOT / "scripts/report_comparison.py",
        ROOT / "scripts/value_comparison.py",
        ROOT / "scripts/development_evaluation.py",
        ROOT / "docs/REPORT_COMPARISON_PROTOCOL.md",
        ROOT / "knowledge/embedding-lock.json",
        *sorted(ROOT.glob("requirements*.lock")),
    ]


def freeze(output):
    captures = selected_captures()
    started = time.monotonic()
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
        raise ValueError("Available nonempty pinned runbooks required")
    paths = [*source_paths(), *captures.values()]
    plan = {
        **specification(),
        "configuration_revision": DEMO_CONFIGURATION.revision,
        "sources": {p.relative_to(ROOT).as_posix(): sha(p) for p in paths},
        "guidance": guidance,
        "guidance_sha256": canonical(guidance),
        "guidance_preparation_seconds": time.monotonic() - started,
    }
    directory = new_directory(output)
    (directory / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return plan


def verify(plan):
    spec = specification()
    if any(plan.get(key) != spec[key] for key in spec):
        raise ValueError("Protocol, versions, model, limits or assignments changed after freeze")
    if plan.get("configuration_revision") != DEMO_CONFIGURATION.revision:
        raise ValueError("Reviewed configuration changed")
    if canonical(plan["guidance"]) != plan["guidance_sha256"]:
        raise ValueError("Frozen runbook bundle changed")
    expected_names = {
        p.relative_to(ROOT).as_posix() for p in [*source_paths(), *selected_captures().values()]
    }
    if set(plan["sources"]) != expected_names:
        raise ValueError("Frozen source inventory changed")
    for name, digest in plan["sources"].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or sha(path) != digest:
            raise ValueError("Frozen source or capture changed")


class FrozenRunbooks:
    def __init__(self, guidance):
        self.guidance = guidance

    def collect(self, incident, caller):
        return copy.deepcopy(self.guidance)


class ScriptedReport:
    identity, origin = "scripted:report-control-only", "scripted_test"

    def request(self, context, output_tokens):
        return context

    def invoke(self, request, seconds):
        return ReportReply(
            ReportDraft(
                summary="Scripted control check; not a generated diagnosis.",
                observations=[],
                hypotheses=[],
                missing_evidence=[],
                suggested_checks=[],
                conclusion="inconclusive",
            ),
            {"input": 0, "output": 0, "thought": 0, "total": 0},
            "scripted",
        )


class ReservedReport:
    def __init__(self, base, ledger, row, persist, live):
        self.base, self.ledger, self.row, self.persist, self.live = base, ledger, row, persist, live
        self.identity, self.origin = base.identity, base.origin

    def request(self, context, output_tokens):
        return self.base.request(context, min(output_tokens, CAPS["output_tokens_per_start"]))

    def invoke(self, request, seconds):
        size = len(json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode())
        if self.row["attempted"] or size > CAPS["input_bytes_per_start"]:
            raise ModelFailure("comparison_request_budget")
        if self.live and (
            self.ledger["provider_starts"] >= CAPS["provider_starts"]
            or self.ledger["input_bytes"] + size > CAPS["aggregate_input_bytes"]
            or self.ledger["reported_tokens"] >= CAPS["reported_token_stop_threshold"]
        ):
            raise ModelFailure("comparison_aggregate_budget")
        self.row.update(
            attempted=True,
            outcome="reserved_unknown",
            request_bytes=size,
            request_sha256=canonical(request),
            provider_starts=int(self.live),
        )
        if self.live:
            self.ledger["provider_starts"] += 1
            self.ledger["input_bytes"] += size
        else:
            self.ledger["scripted_invocations"] += 1
        self.persist()  # Durable unknown reservation precedes the external call.
        started = time.monotonic()
        try:
            reply = self.base.invoke(request, seconds)
        except BaseException as exc:
            self.row.update(
                outcome=exc.code if isinstance(exc, ModelFailure) else "unknown_provider_outcome",
                http_status=exc.status_code if isinstance(exc, ModelFailure) else None,
                provider_code=exc.provider_code if isinstance(exc, ModelFailure) else None,
            )
            self.record_usage(exc.usage if isinstance(exc, ModelFailure) else None)
            raise
        else:
            self.row.update(
                outcome="returned",
                returned_draft=reply.draft.model_dump(mode="json"),
                served_model=reply.model_version,
            )
            self.record_usage(reply.usage)
            return reply
        finally:
            self.row["provider_seconds"] = time.monotonic() - started
            self.persist()

    def record_usage(self, usage):
        self.row["reported_usage"] = usage
        if self.live and usage is not None:
            self.ledger["reported_tokens"] += usage["total"]
        elif self.live:
            self.ledger["unknown_usage_starts"] += 1


def execute_matrix(plan, output, provider, *, live=False, sleep=time.sleep):
    verify(plan)
    if live and provider.identity != MODEL:
        raise ValueError("Explicit frozen model required; no fallback")
    directory = new_directory(output)
    (directory / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    ledger = {
        "kind": "hosted-development-comparison" if live else "scripted-comparison-controls",
        "status": "running",
        "provider_starts": 0,
        "scripted_invocations": 0,
        "input_bytes": 0,
        "reported_tokens": 0,
        "unknown_usage_starts": 0,
        "plan_sha256": canonical(plan),
        "episodes": [
            {**item, "attempted": False, "provider_starts": 0, "outcome": "not_attempted"}
            for item in plan["episodes"]
        ],
        "limits": "Known usage is provider-reported; missing usage is unknown. All intended episodes remain in the denominator. Development cases and assistant review are not independent evidence.",
    }

    def persist():
        temporary = directory / "results.tmp"
        temporary.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
        temporary.replace(directory / "results.json")

    persist()
    settings = Settings("sqlite:///" + str(directory / "replay.sqlite3"), allow_sqlite_preview=True)
    engine = make_engine(settings)
    Base.metadata.create_all(engine)
    sessions = sessions_for(engine)
    Registry(sessions).ensure_demo()
    repo, snapshots = Repository(sessions, settings), SnapshotStore(sessions)
    logs = EvidenceTools(sessions, NoLiveFallback())
    previous_finished = None
    try:
        for index, row in enumerate(ledger["episodes"]):
            if live and previous_finished is not None:
                wait = max(
                    0, CAPS["minimum_spacing_seconds"] - (time.monotonic() - previous_finished)
                )
                sleep(wait)  # Pacing precedes admission/lease/episode clock.
            verify(plan)
            if live and (
                ledger["provider_starts"] >= CAPS["provider_starts"]
                or ledger["reported_tokens"] >= CAPS["reported_token_stop_threshold"]
            ):
                ledger.update(status="stopped", stop_reason="comparison_aggregate_budget")
                break
            capture = json.loads(selected_captures()[row["case"]].read_text(encoding="utf-8"))
            spec = METHODS[row["method"]]
            snapshot = snapshots.create(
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
                f"report-comparison-{index}",
            )["investigation_id"]
            claim = repo.claim()
            if claim is None or claim.investigation_id != iid:
                raise RuntimeError("Isolated comparison ownership mismatch")
            incident = repo.investigation(iid)["incident"]
            started = time.monotonic()
            episode_started = time.time()
            with keep_lease(repo, claim):
                initial = initial_evidence(
                    repo,
                    claim,
                    incident,
                    logs,
                    FrozenRunbooks(plan["guidance"]) if spec["rag"] else None,
                    spec["initial"],
                )
                row["initial_acquisition_seconds"] = time.monotonic() - started
                report = EvidenceReporter(
                    repo,
                    Toolset(logs),
                    ReservedReport(provider, ledger, row, persist, live),
                    Limits(
                        model_calls=1,
                        tool_calls=6,
                        total_request_bytes=32000,
                        total_reserved_output_tokens=2048,
                    ),
                    dependency_policy=spec["policy"],
                ).run(claim, incident, initial, started_at=episode_started)
                repo.finish(claim, report)
            row.update(
                saved=repo.investigation(iid),
                episode_wall_seconds=time.monotonic() - started,
                report_completed=report.get("analysis_status") == "complete",
                termination_reason=report["termination_reason"],
            )
            previous_finished = time.monotonic()
            persist()
            print(
                json.dumps(
                    {
                        "episode": index + 1,
                        "completed": row["report_completed"],
                        "provider_starts": ledger["provider_starts"],
                        "reported_tokens": ledger["reported_tokens"],
                    }
                ),
                flush=True,
            )
            if not row["report_completed"] or row["outcome"] != "returned":
                ledger.update(status="stopped", stop_reason=row["termination_reason"])
                break
        else:
            ledger["status"] = "completed"
    except BaseException:
        ledger.update(status="stopped", stop_reason="executor_interrupted_or_failed")
        persist()
        raise
    finally:
        persist()
        engine.dispose()
    make_review_packet(ledger, directory)
    return ledger


def make_review_packet(ledger, directory):
    packets = []
    for index, row in enumerate(ledger["episodes"]):
        saved = row.get("saved")
        if not saved or not row.get("report_completed"):
            continue
        report = saved["report"]
        lookup = {item["id"]: item for item in saved["evidence"]}
        fields = [
            {
                "field": "summary",
                "text": report["summary"],
                "direct_citations": [],
                "assessment": None,
                "reason": "",
            }
        ]
        for name, text_key, ref_key in [
            ("observations", "text", "references"),
            ("hypotheses", "explanation", "supporting"),
        ]:
            for number, item in enumerate(report[name]):
                refs = item[ref_key]
                cited = [
                    {
                        "reference": ref,
                        "record": lookup[ref["evidence_id"]]["records"][ref["record_index"]],
                    }
                    for ref in refs
                ]
                fields.append(
                    {
                        "field": f"{name}.{number}",
                        "text": item[text_key],
                        "direct_citations": cited,
                        "assessment": None,
                        "reason": "",
                    }
                )
        packets.append(
            {
                "packet_id": hashlib.sha256(
                    (ledger["plan_sha256"] + str(index)).encode()
                ).hexdigest()[:12],
                "fields": fields,
                "suggested_checks": report["suggested_checks"],
                "missing_evidence": report["missing_evidence"],
                "evidence": saved["evidence"],
                "reviewer_relationship": None,
                "limits": "Arm names omitted, but evidence/style can reveal them. Summary has no own citation list; review against narrower fields. No independent review is claimed.",
            }
        )
    # Stable hash order avoids listing packets in the arm execution order.
    packets.sort(key=lambda row: row["packet_id"])
    with (directory / "review-packets.json").open("x", encoding="utf-8") as stream:
        stream.write(
            json.dumps({"planned_episodes": len(ledger["episodes"]), "packets": packets}, indent=2)
        )


def reserve_execution(plan_path, output):
    plan_path = plan_path.resolve()
    output = output.resolve()
    if (
        not plan_path.is_relative_to(ROOT / "work")
        or not output.is_relative_to(ROOT / "work")
        or output.exists()
    ):
        raise ValueError("Use an ignored frozen plan and a new output directory")
    owner = plan_path.parent / "execution-owner.json"
    with owner.open("x", encoding="utf-8") as stream:
        stream.write(
            json.dumps(
                {
                    "plan_sha256": sha(plan_path),
                    "output": str(output),
                    "approved_provider_starts": CAPS["provider_starts"],
                    "status": "exclusively_reserved_no_rerun",
                },
                indent=2,
            )
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--freeze", action="store_true")
    action.add_argument("--simulate", type=Path)
    action.add_argument("--execute", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--credentials-file", type=Path)
    parser.add_argument("--confirm-free-tier", action="store_true")
    parser.add_argument("--approved-starts", type=int)
    args = parser.parse_args()
    if not args.freeze and not args.simulate and not args.execute:
        print(json.dumps(specification(), indent=2))
        return
    if args.output is None:
        parser.error("A new ignored output directory is required")
    if args.freeze:
        plan = freeze(args.output)
        print(json.dumps({"frozen": True, "episodes": len(plan["episodes"]), "provider_starts": 0}))
        return
    plan = json.loads((args.execute or args.simulate).read_text(encoding="utf-8"))
    verify(plan)
    if args.execute:
        if (
            not args.confirm_free_tier
            or args.approved_starts != CAPS["provider_starts"]
            or args.credentials_file is None
        ):
            parser.error(
                "Fresh explicit eight-start approval and confirmed private Free-plan credentials required"
            )
        credentials = args.credentials_file.resolve()
        if not credentials.is_relative_to(ROOT / "work"):
            parser.error(
                "Keep provider configuration in ignored work; never pass keys on the command line"
            )
        values = {}
        for line in credentials.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            if sep:
                values[key.strip()] = value.strip().strip("\"'")
        provider = GroqReportProvider(
            "openai/gpt-oss-120b",
            values.get("GROQ_API_KEY", ""),
            free_tier_confirmed=values.get("GROQ_FREE_TIER_CONFIRMED") == "1",
        )
    else:
        provider = ScriptedReport()
    if args.execute:
        reserve_execution(args.execute, args.output)
    result = execute_matrix(plan, args.output, provider, live=bool(args.execute))
    print(
        json.dumps(
            {
                k: result[k]
                for k in [
                    "status",
                    "provider_starts",
                    "scripted_invocations",
                    "reported_tokens",
                    "unknown_usage_starts",
                ]
            }
        )
    )


if __name__ == "__main__":
    main()
