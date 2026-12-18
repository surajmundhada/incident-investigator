"""Prepare a captured-log dashboard demo, then execute only one selected queued job."""

import argparse
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

import httpx
from review_workspace import (
    PROJECT,
    ROOT,
    STATE,
    docker_executable,
    model_directory,
    validate_model,
)

ORIGIN = "http://127.0.0.1:18011"
CASE = "a2783e843d9b4864a9f9f913a1466de2"
IMAGE = "ii-review-selected-agent:local"


def local_values(path):
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and not name.strip().startswith("#"):
            values[name.strip()] = value.strip().strip("\"'")
    return values


def worker_state(expect_running):
    result = subprocess.run(
        [docker_executable(), "inspect", f"{PROJECT}-worker-1"], capture_output=True, check=True
    )
    worker = json.loads(result.stdout)[0]
    env = dict(value.split("=", 1) for value in worker["Config"]["Env"])
    if (
        worker["Config"]["Labels"].get("com.docker.compose.project") != PROJECT
        or worker["State"]["Running"] != expect_running
        or env.get("AGENT_MODE") != "disabled"
        or env.get("GROQ_API_KEY")
        or env.get("GEMINI_API_KEY")
    ):
        raise ValueError("Review worker state/identity does not match this demo")


def folder(value):
    directory = value.resolve()
    if not directory.is_relative_to(ROOT / "work"):
        raise ValueError("Use an ignored work directory")
    return directory


def build_arguments(docker):
    return [
        docker,
        "build",
        "--file",
        str(ROOT / "infra/Dockerfile"),
        "--target",
        "agent",
        "-t",
        IMAGE,
        str(ROOT),
    ]


def prepare(directory, model=None):
    if directory.exists():
        raise ValueError("Use a new demo directory")
    worker_state(True)
    weights = model_directory()
    if weights is None or "," in str(weights):
        raise ValueError("Prepared RAG weights required")
    validate_model(weights)
    credentials = local_values(ROOT / "work/provider-qualification/groq.env")
    selected_model = model or credentials.get("GROQ_MODEL")
    if selected_model == "openai/gpt-oss-120b":
        qualification = json.loads(
            (ROOT / "work/provider-qualification/gptoss120-v7/result.json").read_text(
                encoding="utf-8"
            )
        )
        if (
            not qualification.get("generated_report_completed")
            or qualification.get("model") != "groq:" + selected_model
        ):
            raise ValueError("The explicit alternative model has no completed qualification")
    elif selected_model != "qwen/qwen3.8-27b":
        raise ValueError("Unsupported demo model; no automatic fallback")
    if not credentials.get("GROQ_API_KEY") or credentials.get("GROQ_FREE_TIER_CONFIRMED") != "1":
        raise ValueError(
            "The qualified Groq model and confirmed private Free-plan configuration are required"
        )
    captures = ROOT / "evaluation/diagnosis-v2/captures"
    raw = (captures / (CASE + ".json")).read_bytes()
    lock = json.loads((captures / "capture-lock.json").read_text(encoding="utf-8"))
    if hashlib.sha256(raw).hexdigest() != lock["files"][CASE + ".json"]:
        raise ValueError("Frozen capture mismatch")
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "build.log").open("x", encoding="utf-8") as log:
        subprocess.run(
            build_arguments(docker_executable()),
            cwd=ROOT,
            check=True,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    image_id = subprocess.run(
        [docker_executable(), "image", "inspect", IMAGE, "--format", "{{.Id}}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    with httpx.Client(base_url=ORIGIN, timeout=20, trust_env=False) as client:
        configs = client.get("/api/applications")
        configs.raise_for_status()
        config = next(
            r
            for r in configs.json()["items"]
            if r["application"] == "shopping-demo"
            and r["environment"] == "local"
            and r["release"] == "demo-v1"
        )
        capture = json.loads(raw)
        capture.update(
            configuration_revision=config["revision"], source_name="controlled-demo-recording.jsonl"
        )
        response = client.post("/api/snapshots", json=capture)
        response.raise_for_status()
        snapshot = response.json()
        response = client.get("/api/incidents")
        response.raise_for_status()
        if any(row["status"] in {"queued", "running"} for row in response.json()["items"]):
            raise ValueError("Finish active review investigations before pausing its worker")
    # Generated secret file is ignored, mounted into no API or uploader, never printed.
    from sqlalchemy.engine import URL

    database = local_values(STATE / ".env")
    url = URL.create(
        "postgresql+psycopg",
        username=database["POSTGRES_USER"],
        password=database["POSTGRES_PASSWORD"],
        host="postgres",
        port=5432,
        database=database["POSTGRES_DB"],
    )
    selected = {
        "DATABASE_URL": url.render_as_string(hide_password=False),
        "AGENT_MODE": "groq",
        "GROQ_API_KEY": credentials["GROQ_API_KEY"],
        "GROQ_MODEL": selected_model,
        "GROQ_FREE_TIER_CONFIRMED": "1",
        "KNOWLEDGE_ENABLED": "1",
        "KNOWLEDGE_MODEL_DIR": "/models/minilm",
        "HF_HUB_OFFLINE": "1",
        "CACHE_ENABLED": "0",
        "ARTIFACT_BACKEND": "disabled",
        "LANGSMITH_TRACING": "false",
        "LANGCHAIN_TRACING_V2": "false",
    }
    with (directory / "worker.env").open("x", encoding="utf-8") as stream:
        stream.write("".join(k + "=" + v + "\n" for k, v in selected.items()))
    sources = [
        ROOT / "scripts/demo_worker_once.py",
        ROOT / "scripts/manual_demo.py",
        *sorted((ROOT / "backend").rglob("*.py")),
    ]
    plan = {
        "kind": "selected-dashboard-demo-v1",
        "created_at": time.time(),
        "snapshot_id": snapshot["id"],
        "snapshot_records": snapshot["record_count"],
        "configuration_revision": config["revision"],
        "image_id": image_id,
        "model_directory": str(weights),
        "model": selected_model,
        "max_provider_starts": 2,
        "max_serialized_input_bytes": 64000,
        "requested_output_tokens_per_start": 2048,
        "capture_sha256": hashlib.sha256(raw).hexdigest(),
        "sources": {
            p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sources
        },
        "provider_starts_during_preparation": 0,
    }
    with (directory / "plan.json").open("x", encoding="utf-8") as stream:
        json.dump(plan, stream, indent=2)
    subprocess.run(
        [docker_executable(), "stop", f"{PROJECT}-worker-1"], capture_output=True, check=True
    )
    print(
        json.dumps(
            {
                "snapshot_id": snapshot["id"],
                "record_count": snapshot["record_count"],
                "source_name": "controlled-demo-recording.jsonl",
                "normal_review_worker": "paused",
                "provider_starts": 0,
                "dashboard": "http://127.0.0.1:5174/",
            }
        )
    )


def run(directory, iid, approved):
    if not approved:
        raise ValueError("Explicit two-start Free-plan authorization required")
    if not re.fullmatch(r"[a-f0-9]{32}", iid):
        raise ValueError("Exact investigation ID required")
    worker_state(False)
    plan = json.loads((directory / "plan.json").read_text(encoding="utf-8"))
    with httpx.Client(base_url=ORIGIN, timeout=10, trust_env=False) as client:
        response = client.get("/api/investigations/" + iid)
        response.raise_for_status()
        saved = response.json()
    if (
        saved["status"] != "queued"
        or saved["incident"].get("snapshot_id") != plan["snapshot_id"]
        or saved["incident"].get("configuration_revision") != plan["configuration_revision"]
        or saved["incident"].get("service") != "checkout"
    ):
        raise ValueError("The selected queued incident does not match the prepared scope")
    with (directory / "owner.json").open("x", encoding="utf-8") as stream:
        json.dump(
            {
                "investigation_id": iid,
                "authorized_max_starts": 2,
                "state": "reserved_demo_no_automatic_resume",
            },
            stream,
        )
    name = "ii-selected-demo-" + iid[:12]
    args = [
        docker_executable(),
        "run",
        "--name",
        name,
        "--network",
        PROJECT + "_default",
        "--memory",
        "768m",
        "--cpus",
        "2",
        "--env-file",
        str(directory / "worker.env"),
        "--mount",
        "type=bind,source=" + plan["model_directory"] + ",target=/models/minilm,readonly",
        "--mount",
        "type=bind,source=" + str(directory) + ",target=/demo",
        plan["image_id"],
        "python",
        "scripts/demo_worker_once.py",
        "--investigation-id",
        iid,
        "--snapshot-id",
        plan["snapshot_id"],
        "--result",
        "/demo/result.json",
        "--execute",
    ]
    with (directory / "run.log").open("x", encoding="utf-8") as log:
        completed = subprocess.run(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if completed.returncode:
        raise RuntimeError(
            "Selected worker exited unsuccessfully; keep the regular worker paused and inspect local logs. Do not automatically retry."
        )
    result = json.loads((directory / "result.json").read_text(encoding="utf-8"))
    print(
        json.dumps(
            {
                k: result.get(k)
                for k in (
                    "investigation_id",
                    "provider_starts",
                    "status",
                    "mode",
                    "termination_reason",
                    "usage",
                )
            }
        )
    )
    if result.get("status") in {"complete", "failed", "cancelled"}:
        subprocess.run(
            [docker_executable(), "start", f"{PROJECT}-worker-1"], capture_output=True, check=True
        )
    else:
        raise RuntimeError(
            "Selected job is not terminal; keep regular worker paused, no automatic retry"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "run", "restore"])
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--investigation-id")
    parser.add_argument("--approved-two-start-free-demo", action="store_true")
    parser.add_argument("--model", choices=["qwen/qwen3.8-27b", "openai/gpt-oss-120b"])
    args = parser.parse_args()
    directory = folder(args.directory)
    if args.action == "prepare":
        prepare(directory, args.model)
    elif args.action == "run":
        run(directory, args.investigation_id or "", args.approved_two_start_free_demo)
    else:
        if (directory / "owner.json").exists() and not (directory / "result.json").exists():
            raise ValueError("Unknown selected-run outcome; inspect before restoring")
        if (directory / "result.json").exists() and json.loads(
            (directory / "result.json").read_text()
        )["status"] not in {"complete", "failed", "cancelled"}:
            raise ValueError("Selected job is not terminal")
        subprocess.run(
            [docker_executable(), "start", f"{PROJECT}-worker-1"], capture_output=True, check=True
        )
        print("Restored the credential-free review worker; no model request started")


if __name__ == "__main__":
    main()
