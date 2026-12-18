import copy
import hashlib
import json

import pytest
from investigator.artifacts import ArtifactManager, LocalObjects, artifact_policy_key
from investigator.exports import (
    ExportOptions,
    ReviewedExport,
    export_bytes,
    preview,
    reviewed_bytes,
)
from investigator.repository import Conflict
from investigator.schemas import IncidentCreate


@pytest.fixture
def original():
    return {
        "id": "a" * 32,
        "status": "complete",
        "incident": {"title": "Private title", "description": "Original description"},
        "report": {
            "summary": "AWS_SESSION_TOKEN=opaque-session",
            "supporting": [{"id": "b" * 32, "record_index": 0}],
        },
        "evidence": [
            {
                "id": "b" * 32,
                "records": [{"message": "AWS_SECRET_ACCESS_KEY=opaque-secret", "status_code": 503}],
                "hits": [{"body": "Private guidance"}],
                "secret": {"nested": "credential"},
            }
        ],
    }


def test_sharing_copy_preserves_original_and_references(original):
    before = copy.deepcopy(original)
    result = json.loads(export_bytes(original, ExportOptions(omit_log_messages=True)))
    assert original == before
    assert result["incident"]["title"] == "[OMITTED]"
    assert result["evidence"][0]["records"][0]["message"] == "[OMITTED]"
    assert result["evidence"][0]["records"][0]["status_code"] == 503
    assert result["evidence"][0]["hits"][0]["body"] == "[OMITTED]"
    assert result["report"]["supporting"] == original["report"]["supporting"]
    assert "opaque-" not in json.dumps(result)
    assert result["export_metadata"]["recognized_values_redacted"] == 3


@pytest.mark.parametrize("flags", range(8))
def test_export_policy_round_trips_explicit_options(flags):
    options = ExportOptions.from_key(f"sanitized-v1-{flags}")
    assert options.key() == f"sanitized-v1-{flags}"


def test_preview_download_are_identical_and_changed_copy_requires_review(original):
    p = preview(original, ExportOptions())
    review = ReviewedExport(options=p["options"], expected_checksum=p["checksum"])
    assert reviewed_bytes(original, review) == p["content"].encode()
    assert hashlib.sha256(p["content"].encode()).hexdigest() == p["checksum"]
    original["report"]["summary"] = "A changed report"
    with pytest.raises(Conflict, match="Preview it again"):
        reviewed_bytes(original, review)


def test_policy_detection_does_not_confuse_application_name_with_export_policy():
    assert artifact_policy_key("exports/v1/sanitized-v1-demo/incident/hash.json") is None
    assert (
        artifact_policy_key("exports/v1/application/incident/sanitized-v1-5/hash.json")
        == "sanitized-v1-5"
    )


def test_sharing_api_and_archive_reconstruct_same_reviewed_bytes(client, repo, tmp_path, payload):
    payload["description"] = "ALERT_WEBHOOK_TOKEN=opaque-webhook"
    iid = repo.admit(IncidentCreate(**payload), "sharing")["investigation_id"]
    path = f"/api/investigations/{iid}"
    assert client.post(path + "/sharing-preview", json={}).status_code == 409
    repo.cancel(iid)
    before = repo.investigation(iid)
    p = client.post(path + "/sharing-preview", json={})
    assert p.status_code == 200 and p.headers["cache-control"] == "no-store"
    result = p.json()
    review = {"options": result["options"], "expected_checksum": result["checksum"]}
    download = client.post(path + "/sharing-download", json=review)
    assert download.content == result["content"].encode()
    assert (
        client.post(
            path + "/sharing-download", json={**review, "expected_checksum": "0" * 64}
        ).status_code
        == 409
    )
    manager = ArtifactManager(repo, tmp_path / "spool", LocalObjects(tmp_path / "objects"))
    client.app.state.artifacts = manager
    raw = manager.create(iid)
    saved = client.post(path + "/sharing-archive", json=review).json()
    assert saved["export_kind"] == "sanitized" and saved["id"] != raw["id"]
    manager.spool_path(saved["id"]).unlink()  # Test-owned interrupted spool only.
    assert manager.deliver_once()
    assert manager.deliver_once()
    row = manager.get(saved["id"])
    assert manager.objects.path(row.object_key).read_bytes() == download.content
    assert repo.investigation(iid) == before


def test_s3_backend_uses_same_sanitized_pipeline(client, repo, tmp_path, payload):
    iid = repo.admit(IncidentCreate(**payload), "sharing-s3")["investigation_id"]
    repo.cancel(iid)
    objects = LocalObjects(tmp_path / "simulated-s3")
    objects.name = "s3"  # Backend boundary, no actual AWS requests.
    manager = ArtifactManager(repo, tmp_path / "spool", objects)
    client.app.state.artifacts = manager
    p = client.post(f"/api/investigations/{iid}/sharing-preview", json={}).json()
    response = client.post(
        f"/api/investigations/{iid}/sharing-archive",
        json={"options": p["options"], "expected_checksum": p["checksum"]},
    )
    assert response.status_code == 202
    assert manager.deliver_once()
    row = manager.get(response.json()["id"])
    assert row.backend == "s3"
    assert objects.path(row.object_key).read_bytes() == p["content"].encode()


def test_omission_covers_report_runbook_copies_without_changing_original(original):
    original["report"]["retrieved_guidance"] = [
        {"id": "c" * 64, "body": "Unique private runbook passage"}
    ]
    original["evidence"][0]["hits"] = [{"id": "c" * 64, "body": "Unique private runbook passage"}]
    before = copy.deepcopy(original)
    payload = export_bytes(original, ExportOptions(omit_runbook_content=True))
    assert b"Unique private runbook passage" not in payload
    assert original == before
    result = json.loads(payload)
    assert result["report"]["retrieved_guidance"][0]["body"] == "[OMITTED]"
    assert result["report"]["retrieved_guidance"][0]["id"] == "c" * 64


def test_explicitly_retained_runbook_copies_remain_available(original):
    original["report"]["retrieved_guidance"] = [{"body": "Explicitly retained guidance"}]
    payload = export_bytes(original, ExportOptions(omit_runbook_content=False))
    assert b"Explicitly retained guidance" in payload


def test_log_omission_covers_legacy_raw_message_observations(original):
    original["report"].update(
        mode="evidence_collection_with_retrieval",
        observations=[
            {
                "text": "Private raw log message",
                "references": [{"evidence_id": "b" * 32, "record_index": 0}],
            }
        ],
    )
    result = json.loads(export_bytes(original, ExportOptions(omit_log_messages=True)))
    assert result["report"]["observations"][0]["text"] == "[OMITTED]"
    assert (
        result["report"]["observations"][0]["references"]
        == original["report"]["observations"][0]["references"]
    )
    assert original["report"]["observations"][0]["text"] == "Private raw log message"
