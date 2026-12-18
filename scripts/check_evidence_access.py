"""Offline evidence-access experiment using production snapshot/tools, not an LLM."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from audit_report_support import coverage  # noqa: E402
from development_evaluation import CASES, NoLiveFallback  # noqa: E402
from investigator.agent.contracts import LogArguments  # noqa: E402
from investigator.agent.tools import Toolset, permitted_services  # noqa: E402
from investigator.catalog import DEMO_CONFIGURATION  # noqa: E402
from investigator.config import Settings  # noqa: E402
from investigator.db import Base, make_engine, sessions_for  # noqa: E402
from investigator.registry import Registry  # noqa: E402
from investigator.repository import Repository  # noqa: E402
from investigator.schemas import IncidentCreate  # noqa: E402
from investigator.snapshots import EvidenceTools, SnapshotCreate, SnapshotStore  # noqa: E402


def follow_candidates(incident, root):
    allowed = permitted_services(incident)
    return sorted(
        {
            row["dependency"]
            for row in root.get("records", [])
            if row.get("level") == "ERROR"
            and row.get("dependency") in allowed
            and row["dependency"] != incident["service"]
        }
    )


def acquire(incident, tool, method):
    root = tool.collect(incident)
    rows = [root]
    if method == "eager":
        selected = sorted(permitted_services(incident) - {incident["service"]})
    elif method == "deterministic_dependency_follow":
        selected = follow_candidates(incident, root)
    elif method == "caller_only":
        selected = []
    else:
        raise ValueError("Unknown acquisition method")
    tools = Toolset(tool)
    for service in selected:
        rows.append(tools.execute("search_logs", LogArguments(service=service), incident))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work"):
        parser.error("Use new ignored work directory")
    output.mkdir(parents=True, exist_ok=False)
    captures = ROOT / "evaluation/diagnosis-v2/captures"
    lock = json.loads((captures / "capture-lock.json").read_text(encoding="utf-8"))
    inputs = []
    for case in CASES:
        raw = (captures / (case + ".json")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != lock["files"][case + ".json"]:
            raise ValueError("Frozen capture differs")
        inputs.append((case, json.loads(raw)))
    derived = json.loads(json.dumps(inputs[1][1]))
    derived["covered_services"] = [s for s in derived["covered_services"] if s != "payment"]
    derived["records"] = [r for r in derived["records"] if r["service"] != "payment"]
    inputs.append((CASES[1] + "-missing-payment-coverage", derived))
    study = {
        "kind": "offline-evidence-access-v1",
        "model_calls": 0,
        "methods": ["caller_only", "eager", "deterministic_dependency_follow"],
        "inputs": [
            {
                "case_id": case,
                "sha256": hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest(),
                "derivation": "remove payment records and coverage"
                if case.endswith("coverage")
                else "unchanged previously-seen development capture",
            }
            for case, data in inputs
        ],
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "rows": [],
        "limits": [
            "This is deterministic tool acquisition, not agent reasoning, a model comparison or a user time study.",
            "Three controlled variants from two already-seen development windows; not independent held-out evidence.",
            "A simple dependency-following program is a genuine baseline; no LLM superiority is inferred.",
            "Coverage/record counts do not establish report correctness or underlying cause.",
            "The missing-payment variant changes only an operator-owned copy; frozen captures stay unchanged.",
        ],
    }
    (output / "protocol.json").write_text(json.dumps(study, indent=2), encoding="utf-8")
    settings = Settings("sqlite:///" + str(output / "replay.sqlite3"), allow_sqlite_preview=True)
    engine = make_engine(settings)
    Base.metadata.create_all(engine)
    sessions = sessions_for(engine)
    Registry(sessions).ensure_demo()
    repo = Repository(sessions, settings)
    snapshots = SnapshotStore(sessions)
    tool = EvidenceTools(sessions, NoLiveFallback())
    try:
        for case, capture in inputs:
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
                    description="Read-only evidence access check",
                    starts_at=capture["starts_at"],
                    ends_at=capture["ends_at"],
                ),
                case,
            )
            incident = repo.investigation(admitted["investigation_id"])["incident"]
            for method in study["methods"]:
                started = time.perf_counter()
                rows = acquire(incident, tool, method)
                study["rows"].append(
                    {
                        "case_id": case,
                        "method": method,
                        "log_reads": len(rows),
                        "elapsed_seconds": time.perf_counter() - started,
                        "coverage": coverage(rows),
                        "source_outcomes": [
                            {
                                "service": r["service"],
                                "availability": r["availability"],
                                "error": r.get("error"),
                            }
                            for r in rows
                        ],
                    }
                )
        with (output / "results.json").open("x", encoding="utf-8") as stream:
            json.dump(study, stream, indent=2)
        print(
            json.dumps(
                {
                    "variants": len(inputs),
                    "acquisition_checks": len(study["rows"]),
                    "model_calls": 0,
                }
            )
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
