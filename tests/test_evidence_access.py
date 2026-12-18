import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_evidence_access as access  # noqa: E402


def test_deterministic_follow_never_uses_unreviewed_dependency(monkeypatch):
    monkeypatch.setattr(access, "permitted_services", lambda incident: {"checkout", "payment"})
    root = {
        "records": [
            {"level": "ERROR", "dependency": "payment"},
            {"level": "ERROR", "dependency": "fault-controller"},
            {"level": "INFO", "dependency": "inventory"},
        ]
    }
    assert access.follow_candidates({"service": "checkout"}, root) == ["payment"]


def test_unknown_acquisition_method_rejected_before_extra_read():
    tool = SimpleNamespace(collect=lambda incident: {"records": []})
    with pytest.raises(ValueError):
        access.acquire({"service": "checkout"}, tool, "invented")
