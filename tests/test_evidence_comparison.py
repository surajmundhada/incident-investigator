import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evidence_comparison as comparison  # noqa: E402


def test_default_spec_has_no_hosted_authorization():
    spec = comparison.specification()
    assert spec["authorized_provider_starts"] == 0
    assert spec["hosted_execution_enabled"] is False
    assert len(spec["methods"]) * len(spec["cases"]) == 10
    assert sum(method["starts"] for method in spec["methods"].values()) * len(spec["cases"]) == 12
    assert spec["methods"]["initial_rag"]["policy"] == "disabled_for_comparison"
    assert spec["methods"]["deterministic_rag"]["policy"] == "bounded"


def plan(tmp_path):
    guidance = {
        "source": "versioned_runbooks",
        "availability": "available",
        "hits": [],
        "revision": "a" * 64,
    }
    frozen = tmp_path / "source.py"
    frozen.write_text("original", encoding="utf-8")
    return {
        **comparison.specification(),
        "configuration_revision": comparison.DEMO_CONFIGURATION.revision,
        "guidance": guidance,
        "guidance_sha256": hashlib.sha256(
            json.dumps(guidance, sort_keys=True).encode()
        ).hexdigest(),
        "sources": {"source.py": comparison.digest(frozen)},
    }


def test_freeze_detects_source_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    frozen = plan(tmp_path)
    comparison.verify(frozen)
    (tmp_path / "source.py").write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="Frozen source changed"):
        comparison.verify(frozen)


def test_freeze_detects_guidance_tampering(tmp_path, monkeypatch):
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    frozen = plan(tmp_path)
    frozen["guidance"]["hits"].append({"body": "changed"})
    with pytest.raises(ValueError, match="guidance changed"):
        comparison.verify(frozen)


def test_output_must_be_new_ignored_child(tmp_path, monkeypatch):
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        comparison.new_directory(tmp_path / "outside")
    path = comparison.new_directory(tmp_path / "work" / "simulation")
    with pytest.raises(FileExistsError):
        comparison.new_directory(path)


def test_matrix_preserves_baseline_evidence_and_read_provenance(tmp_path, monkeypatch, payload):
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    frozen = plan(tmp_path)
    capture = {
        "application": "shopping-demo",
        "environment": "local",
        "release": "demo-v1",
        "source_name": "synthetic control fixture",
        "synthetic_example": True,
        "starts_at": payload["starts_at"],
        "ends_at": payload["ends_at"],
        "covered_services": ["checkout", "payment", "inventory"],
        "records": [
            {
                "timestamp": payload["ends_at"],
                "service": "checkout",
                "level": "ERROR",
                "message": "Downstream failure",
                "request_id": "a" * 32,
                "status_code": 503,
                "dependency": "payment",
            },
            {
                "timestamp": payload["ends_at"],
                "service": "payment",
                "level": "ERROR",
                "message": "Request failed",
                "request_id": "a" * 32,
                "status_code": 503,
            },
        ],
    }
    path = tmp_path / "capture.json"
    path.write_text(json.dumps(capture), encoding="utf-8")
    monkeypatch.setattr(comparison, "locked_captures", lambda: {"fixture": path})
    result = comparison.simulate(frozen, tmp_path / "work" / "simulation")
    methods = {row["method"]: row for row in result["rows"]}
    assert result["actual_provider_starts"] == 0
    assert len(methods) == 5
    assert methods["initial_logs"]["initial_reads"] == 1
    assert methods["initial_rag"]["initial_reads"] == 2
    assert methods["initial_rag"]["policy_reads"] == 0
    assert methods["deterministic_rag"]["policy_reads"] == 1
    assert methods["eager_rag"]["initial_reads"] == 4
    assert methods["bounded_agent"]["policy_reads"] == 1
    assert methods["bounded_agent"]["model_selected_reads"] == 1
    assert all(row["termination_reason"] == "report_completed" for row in methods.values())
