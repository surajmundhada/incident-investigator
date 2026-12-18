"""Run an isolated, credential-free review stack without touching an existing app.

Generated configuration stays in ignored work/. Docker volumes are retained on stop.
"""

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "work" / "review-workspace"
PROJECT = "ii-review-workspace"
API_PORT = 18011


def docker_executable():
    executable = shutil.which("docker")
    windows = Path(os.environ.get("LOCALAPPDATA", "")) / (
        "Programs/DockerDesktop/resources/bin/docker.exe"
    )
    if executable:
        return executable
    if windows.is_file():
        return str(windows)
    raise RuntimeError("Docker CLI was not found; start Docker Desktop and check PATH")


def model_directory():
    setting = STATE / "model-directory.txt"
    return Path(setting.read_text(encoding="utf-8").strip()) if setting.exists() else None


def validate_model(directory):
    spec = json.loads((ROOT / "knowledge/embedding-lock.json").read_text(encoding="utf-8"))
    for name, checksum in spec["files"].items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Embedding artifact differs from lock: {name}")


def prepare(directory=None):
    STATE.mkdir(parents=True, exist_ok=True)
    env = STATE / ".env"
    if not env.exists():
        with env.open("x", encoding="utf-8") as stream:
            stream.write(
                "POSTGRES_USER=investigator\nPOSTGRES_DB=investigator\n"
                f"POSTGRES_PASSWORD={secrets.token_hex(24)}\nAPI_PORT={API_PORT}\n"
            )
    if directory is not None:
        directory = Path(directory).resolve(strict=True)
        validate_model(directory)
        (STATE / "model-directory.txt").write_text(str(directory), encoding="utf-8")
    directory = model_directory()
    if directory is not None:
        validate_model(directory)
    # Not copied from the developer's .env. These overrides also defeat inherited
    # shell values for API_PORT and optional model/cloud features.
    override = STATE / "compose.review.yaml"
    content = (
        "services:\n"
        "  api:\n"
        f'    ports: !override ["127.0.0.1:{API_PORT}:8000"]\n'
        "    environment:\n"
        "      ARTIFACT_BACKEND: local\n"
        "      KNOWLEDGE_ENABLED: '0'\n"
        "      CACHE_ENABLED: '0'\n"
        "      ALERT_WEBHOOK_TOKEN: ''\n"
        "  worker:\n"
        "    environment:\n"
        "      INVESTIGATION_WORKFLOW: evidence_report\n"
        "      REPORT_MODE: disabled\n"
        "      GROQ_API_KEY: ''\n"
        "      AGENT_MODE: disabled\n"
        "      GEMINI_API_KEY: ''\n"
        "      KNOWLEDGE_ENABLED: '0'\n"
        "      CACHE_ENABLED: '0'\n"
        "  artifact-uploader:\n"
        "    environment:\n"
        "      ARTIFACT_BACKEND: local\n"
    )
    if directory is not None:
        content = content.replace("KNOWLEDGE_ENABLED: '0'", "KNOWLEDGE_ENABLED: '1'")
        # Override the relative default mount; weights remain outside the source tree.
        mount = json.dumps(str(directory).replace("\\", "/") + ":/models/minilm:ro")
        for service in ("api", "worker", "knowledge-index"):
            if service == "knowledge-index":
                content += "  knowledge-index:\n"
            marker = f"  {service}:\n"
            volumes = [mount]
            if service == "api":
                volumes += [
                    '"artifact_spool:/artifacts/spool"',
                    '"artifact_objects:/artifacts/objects"',
                ]
            content = content.replace(
                marker, marker + "    volumes: !override [" + ", ".join(volumes) + "]\n", 1
            )
    override.write_text(content, encoding="utf-8")


def command(action):
    if action not in {"start", "stop", "status"}:
        raise ValueError("Unknown review workspace action")
    files = [ROOT / "compose.yaml", ROOT / "compose.artifacts.yaml", STATE / "compose.review.yaml"]
    if model_directory() is not None:
        files.insert(1, ROOT / "compose.knowledge.yaml")
    args = [docker_executable(), "compose", "--project-directory", str(ROOT)]
    args += ["--env-file", str(STATE / ".env"), "-p", PROJECT]
    for file in files:
        args += ["-f", str(file)]
    args += ["--profile", "fixture"]
    args += {
        "start": ["up", "--build", "-d", "--wait"],
        "stop": ["stop"],
        "status": ["ps"],
    }[action]
    return args


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop", "status"])
    parser.add_argument(
        "--model-dir",
        type=Path,
        help="Enable local RAG using locked, already prepared embedding weights; persisted for later starts",
    )
    args = parser.parse_args()
    if args.model_dir is not None and args.action != "start":
        parser.error("--model-dir applies only to start")
    if args.action == "start":
        prepare(args.model_dir)
    elif not (STATE / ".env").exists():
        parser.error("No review workspace configuration; run start first")
    # Do not inherit Compose overrides/project selection or interpolation secrets.
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("COMPOSE_", "POSTGRES_", "ADMISSION_"))
        and key not in {"API_PORT", "DATABASE_URL"}
    }
    subprocess.run(command(args.action), cwd=ROOT, env=environment, check=True)
    if args.action == "start":
        print(f"Review API: http://127.0.0.1:{API_PORT} (hosted model disabled, local archive)")
        print("Dashboard: set INVESTIGATOR_API_ORIGIN to that URL, then run Vite on port 5174.")


if __name__ == "__main__":
    main()
