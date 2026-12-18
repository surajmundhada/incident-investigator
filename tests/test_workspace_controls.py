import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from investigator.models import Artifact, Incident, Investigation
from investigator.operations import RuntimePulse, operations_snapshot, runtime_pulse
from investigator.repository import AdmissionRejected
from investigator.request_limits import RequestBodyLimit
from investigator.schemas import IncidentCreate
from sqlalchemy import func, select, update


def test_backlog_limit_and_matching_retries_are_atomic(repo, payload):
    repo.settings = replace(repo.settings, admission_max_pending=1)
    request = IncidentCreate(**payload)
    first = repo.admit(request, "first")
    assert repo.admit(request, "first")["replayed"]
    with pytest.raises(AdmissionRejected):
        repo.admit(request, "second")
    with repo.sessions() as db:
        assert db.scalar(select(func.count()).select_from(Incident)) == 1
    repo.cancel(first["investigation_id"])
    assert repo.admit(request, "second")["investigation_id"] != first["investigation_id"]


def test_rolling_admission_window_counts_cancelled_jobs_but_not_replays(repo, payload):
    repo.settings = replace(repo.settings, admission_per_minute=1)
    request = IncidentCreate(**payload)
    first = repo.admit(request, "rate-one")
    repo.cancel(first["investigation_id"])
    with pytest.raises(AdmissionRejected) as error:
        repo.admit(request, "rate-two")
    assert 1 <= error.value.retry_after <= 60
    assert repo.admit(request, "rate-one")["replayed"]
    with repo.sessions.begin() as db:
        db.execute(update(Incident).values(created_at=time.time() - 61))
    assert repo.admit(request, "rate-two")["status"] == "queued"


@pytest.mark.postgres
def test_pg_capacity_race_does_not_over_admit(postgres_repo, payload):
    repo, _, _ = postgres_repo
    repo.settings = replace(repo.settings, admission_max_pending=1)
    request = IncidentCreate(**payload)

    def admit(key):
        try:
            return repo.admit(request, key)
        except AdmissionRejected:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(admit, ["capacity-a", "capacity-b"]))
    assert sum(value is not None for value in results) == 1


def test_admission_http_returns_retry_guidance(client, payload):
    repo = client.app.state.repository
    repo.settings = replace(repo.settings, admission_max_pending=1)
    assert (
        client.post("/api/incidents", json=payload, headers={"Idempotency-Key": "one"}).status_code
        == 202
    )
    response = client.post("/api/incidents", json=payload, headers={"Idempotency-Key": "two"})
    assert response.status_code == 429
    assert response.headers["retry-after"] == "30"
    assert (
        client.post("/api/incidents", json=payload, headers={"Idempotency-Key": "one"}).status_code
        == 202
    )


@pytest.mark.parametrize("declared", [False, True])
def test_mutation_body_is_bounded_before_application_or_json_parsing(declared):
    called, sent = [], []

    async def application(scope, receive, send):
        called.append(True)

    async def receive():
        return {"type": "http.request", "body": b"x" * 64_001, "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/applications",
        "headers": [(b"content-length", b"64001")] if declared else [],
    }
    asyncio.run(RequestBodyLimit(application)(scope, receive, send))
    assert not called and sent[0]["status"] == 413
    assert b"x" * 20 not in sent[-1]["body"]


def test_operation_snapshot_is_read_only_and_omits_private_content(client, repo, payload):
    iid = repo.admit(IncidentCreate(**payload), "ops")["investigation_id"]
    before = repo.investigation(iid)
    response = client.get("/api/diagnostics/operations")
    result = response.json()
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert result["investigations"]["queued"] == 1
    assert result["oldest_queued_seconds"] >= 0
    assert result["heartbeats"] == []
    assert payload["description"] not in response.text
    assert "DATABASE_URL" not in response.text
    assert repo.investigation(iid) == before


def test_runtime_pulse_fresh_stale_and_stopped_are_observations(repo):
    pulse = RuntimePulse(repo.sessions, "worker")
    assert pulse.record(now=100)
    assert operations_snapshot(repo, now=105)["heartbeats"][0]["state"] == "recent"
    assert operations_snapshot(repo, now=125)["heartbeats"][0]["state"] == "stale"
    assert pulse.record(stopped=True, now=126)
    assert operations_snapshot(repo, now=127)["heartbeats"][0]["state"] == "stopped"
    assert operations_snapshot(repo, now=90_000)["heartbeats"] == []


def test_pulse_context_records_clean_shutdown(repo):
    with runtime_pulse(repo.sessions, "uploader"):
        assert operations_snapshot(repo)["heartbeats"][0]["state"] == "recent"
    assert operations_snapshot(repo)["heartbeats"][0]["state"] == "stopped"


def test_operation_metrics_include_archive_backlog_and_provider_stops(repo, payload):
    iid = repo.admit(IncidentCreate(**payload), "ops-failed")["investigation_id"]
    repo.cancel(iid)
    with repo.sessions.begin() as db:
        db.get(Investigation, iid).report = {
            "termination_reason": "provider_timeout",
            "private": "opaque-private-value",
        }
        db.add(
            Artifact(
                id="a" * 64,
                investigation_id=iid,
                checksum="b" * 64,
                size=1,
                object_key="exports/v1/test",
                backend="local",
                created_at=time.time() - 10,
            )
        )
    value = operations_snapshot(repo)
    assert value["provider_or_protocol_stops_24h"] == 1
    assert value["archives"]["pending_upload"] == 1
    assert value["oldest_pending_archive_seconds"] >= 10
    assert "opaque-private-value" not in json.dumps(value)
