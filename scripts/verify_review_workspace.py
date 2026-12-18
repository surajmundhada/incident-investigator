"""Verify synthetic sharing and external onboarding in the isolated review stack.

No credentials are read. Refuses to submit unless Docker confirms this exact
review worker has hosted inference disabled. Writes a new operator report only.
"""

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import httpx
from review_workspace import PROJECT, ROOT, docker_executable

ORIGIN = "http://127.0.0.1:18011"


def worker_disabled():
    result = subprocess.run(
        [docker_executable(), "inspect", f"{PROJECT}-worker-1"],
        check=True,
        capture_output=True,
    )
    worker = json.loads(result.stdout)[0]
    env = dict(item.split("=", 1) for item in worker["Config"]["Env"])
    if (
        worker["Config"]["Labels"].get("com.docker.compose.project") != PROJECT
        or not worker["State"]["Running"]
        or env.get("AGENT_MODE") != "disabled"
        or env.get("GEMINI_API_KEY")
        or any(key.startswith("AWS_") for key in env)
    ):
        raise RuntimeError("Review worker identity or credential-free mode did not match")


def run():
    worker_disabled()
    with httpx.Client(base_url=ORIGIN, timeout=15, trust_env=False) as client:

        def request(method, path, **kwargs):
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()

        request("GET", "/readyz")
        checks = []
        for folder in ("booking-capture", "external-online-boutique"):
            root = ROOT / "examples" / folder
            config = json.loads((root / "application.json").read_text(encoding="utf-8"))
            coverage = json.loads((root / "coverage.json").read_text(encoding="utf-8"))
            records = [
                json.loads(line)
                for line in (root / "logs.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            revision = request("POST", "/api/applications", json=config)["revision"]
            payload = {
                **coverage,
                "application": config["application"],
                "configuration_revision": revision,
                "environment": config["environment"],
                "release": config["release"],
                "source_name": f"{folder}/logs.jsonl",
                "records": records,
            }
            snapshot = request("POST", "/api/snapshots", json=payload)
            duplicate = request("POST", "/api/snapshots", json=payload)
            assert duplicate["id"] == snapshot["id"] and duplicate["reused"]
            assert snapshot["record_count"] == len(records)
            external = folder == "external-online-boutique"
            service = "frontend" if external else "booking-api"
            incident = {
                "application": config["application"],
                "configuration_revision": revision,
                "environment": config["environment"],
                "release": config["release"],
                "snapshot_id": snapshot["id"],
                "starts_at": coverage["starts_at"],
                "ends_at": coverage["ends_at"],
                "title": "External excerpt coverage review"
                if external
                else "Synthetic booking review",
                "description": "Collect scoped evidence and state missing information. Do not infer a cause from absent records.",
                "service": service,
            }
            key = "review-workspace-v1:" + snapshot["id"]
            admitted = request(
                "POST", "/api/incidents", json=incident, headers={"Idempotency-Key": key}
            )
            replay = request(
                "POST", "/api/incidents", json=incident, headers={"Idempotency-Key": key}
            )
            assert replay["investigation_id"] == admitted["investigation_id"]
            path = "/api/investigations/" + admitted["investigation_id"]
            deadline = time.monotonic() + 40
            while True:
                saved = request("GET", path)
                if saved["status"] in {"complete", "failed", "cancelled"}:
                    break
                if time.monotonic() > deadline:
                    raise RuntimeError("Review investigation did not finish in time")
                time.sleep(0.3)
            assert saved["status"] == "complete"
            assert saved["report"]["usage"]["model_calls"] == 0
            assert saved["report"]["conclusion"] == "inconclusive"
            assert not saved["report"]["hypotheses"]
            evidence = next(item for item in saved["evidence"] if "records" in item)
            assert evidence["availability"] == "available"
            expected = sum(item["service"] == service for item in records)
            assert len(evidence["records"]) == min(expected, 100)
            assert {item["service"] for item in evidence["records"]} <= {service}
            options = {
                "omit_incident_text": True,
                "omit_log_messages": True,
                "omit_runbook_content": True,
            }
            preview = request("POST", path + "/sharing-preview", json=options)
            reviewed = {"expected_checksum": preview["checksum"], "options": options}
            downloaded = client.post(path + "/sharing-download", json=reviewed)
            downloaded.raise_for_status()
            assert downloaded.content == preview["content"].encode("utf-8")
            assert hashlib.sha256(downloaded.content).hexdigest() == preview["checksum"]
            artifact = request("POST", path + "/sharing-archive", json=reviewed)
            assert artifact["backend"] == "local"
            deadline = time.monotonic() + 20
            while True:
                items = request("GET", path + "/artifacts")["items"]
                current = next(item for item in items if item["id"] == artifact["id"])
                if current["status"] == "available":
                    break
                if time.monotonic() > deadline:
                    raise RuntimeError("Reviewed archive did not become available")
                time.sleep(0.3)
            archived = client.get(f"/api/artifacts/{artifact['id']}/download")
            archived.raise_for_status()
            assert archived.content == downloaded.content
            assert request("GET", path) == saved
            assert downloaded.headers["cache-control"] == "no-store"
            checks.append(
                {
                    "application": config["application"],
                    "investigation_id": saved["id"],
                    "imported_records": len(records),
                    "registered_services": len(config["services"]),
                    "scoped_records": len(evidence["records"]),
                    "snapshot_replay": True,
                    "incident_replay": True,
                    "sharing_download_archive_equal": True,
                    "original_preserved": True,
                    "model_calls": 0,
                    "conclusion": "inconclusive",
                    "external_controlled_benchmark": external,
                    "independent_user_validation": False,
                }
            )
        response = client.post("/api/applications", content=b" " * 64001)
        assert response.status_code == 413
        operations = client.get("/api/diagnostics/operations")
        operations.raise_for_status()
        assert operations.headers["cache-control"] == "no-store"
        return {
            "kind": "review-workspace-integration-v1",
            "origin": ORIGIN,
            "checks": checks,
            "oversized_body_status": response.status_code,
            "operations_no_store": True,
            "cloud_requests": 0,
            "limits": "Evidence collection only; no generated diagnosis or independent user assessment. External source has no matched topology/runbooks and only 0.5 seconds of coverage.",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work") or output.exists():
        parser.error("Output must be a new file inside this checkout's ignored work directory")
    result = run()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
