import copy
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from investigator.agent.provider import ModelFailure

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import report_comparison as comparison  # noqa: E402


def plan(tmp_path, monkeypatch, payload):
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    monkeypatch.setattr(comparison, "CASES", ("fixture",))
    source = tmp_path / "code.py"
    source.write_text("original", encoding="utf-8")
    capture = {
        "application": "shopping-demo",
        "environment": "local",
        "release": "demo-v1",
        "source_name": "Authored executor control fixture",
        "synthetic_example": True,
        "starts_at": payload["starts_at"],
        "ends_at": payload["ends_at"],
        "covered_services": ["checkout", "payment", "inventory"],
        "records": [
            {
                "timestamp": payload["ends_at"],
                "service": "checkout",
                "level": "ERROR",
                "message": "Dependency error",
                "dependency": "payment",
                "status_code": 503,
                "request_id": "a" * 32,
            },
            {
                "timestamp": payload["ends_at"],
                "service": "payment",
                "level": "ERROR",
                "message": "Response error",
                "status_code": 503,
                "request_id": "a" * 32,
            },
        ],
    }
    path = tmp_path / "capture.json"
    path.write_text(json.dumps(capture), encoding="utf-8")
    monkeypatch.setattr(comparison, "source_paths", lambda: [source])
    monkeypatch.setattr(comparison, "selected_captures", lambda: {"fixture": path})
    guidance = {
        "source": "versioned_runbooks",
        "availability": "available",
        "revision": "a" * 64,
        "hits": [],
    }
    return {
        **comparison.specification(),
        "configuration_revision": comparison.DEMO_CONFIGURATION.revision,
        "sources": {p.name: comparison.sha(p) for p in [source, path]},
        "guidance": guidance,
        "guidance_sha256": comparison.canonical(guidance),
    }


def test_proposal_has_eight_distinct_assignments_and_no_authorization():
    spec = comparison.specification()
    assert len(spec["episodes"]) == 8
    assert len({(r["case"], r["method"]) for r in spec["episodes"]}) == 8
    assert spec["authorized_provider_starts"] == 0
    assert spec["methods"]["caller_rag"]["policy"] == "disabled_for_comparison"


@pytest.mark.parametrize("change", ["model", "caps", "guidance", "source", "inventory"])
def test_frozen_execution_rejects_changed_protocol_or_inputs(
    tmp_path, monkeypatch, payload, change
):
    frozen = plan(tmp_path, monkeypatch, payload)
    comparison.verify(frozen)
    if change == "model":
        frozen["model"] = "another-model"
    elif change == "caps":
        frozen["caps"]["provider_starts"] += 1
    elif change == "guidance":
        frozen["guidance"]["hits"].append({"body": "changed"})
    elif change == "source":
        (tmp_path / "code.py").write_text("changed", encoding="utf-8")
    else:
        frozen["sources"].pop("code.py")
    with pytest.raises(ValueError):
        comparison.verify(frozen)


def test_scripted_matrix_isolates_baselines_and_preserves_all_four_methods(
    tmp_path, monkeypatch, payload
):
    frozen = plan(tmp_path, monkeypatch, payload)
    result = comparison.execute_matrix(frozen, tmp_path / "work/sim", comparison.ScriptedReport())
    rows = {r["method"]: r for r in result["episodes"]}
    assert result["status"] == "completed"
    assert result["provider_starts"] == 0 and result["scripted_invocations"] == 4
    assert rows["caller_logs"]["saved"]["report"]["usage"]["initial_tool_calls"] == 1
    assert rows["caller_rag"]["saved"]["report"]["usage"]["initial_tool_calls"] == 2
    assert rows["caller_rag"]["saved"]["report"]["usage"]["policy_tool_calls_started"] == 0
    assert rows["bounded_rag"]["saved"]["report"]["usage"]["policy_tool_calls_started"] == 1
    assert rows["eager_rag"]["saved"]["report"]["usage"]["initial_tool_calls"] == 4
    bundle = json.loads((tmp_path / "work/sim/review-packets.json").read_text())
    assert len(bundle["packets"]) == 4
    assert all("method" not in packet for packet in bundle["packets"])


class MockHosted(comparison.ScriptedReport):
    identity = comparison.MODEL

    def __init__(self, failure=None):
        self.calls, self.failure = 0, failure

    def invoke(self, request, seconds):
        self.calls += 1
        if self.failure:
            raise self.failure
        return super().invoke(request, seconds)


def test_provider_error_stops_batch_and_keeps_unattempted_denominator(
    tmp_path, monkeypatch, payload
):
    frozen = plan(tmp_path, monkeypatch, payload)
    provider = MockHosted(ModelFailure("provider_request_failed", status_code=503))
    result = comparison.execute_matrix(
        frozen,
        tmp_path / "work/fail",
        provider,
        live=True,
        sleep=lambda n: pytest.fail("must stop before pacing next call"),
    )
    assert provider.calls == 1 and result["provider_starts"] == 1
    assert result["status"] == "stopped" and len(result["episodes"]) == 4
    assert sum(r["attempted"] for r in result["episodes"]) == 1
    assert result["unknown_usage_starts"] == 1
    assert result["episodes"][0]["http_status"] == 503


def test_each_live_mock_is_paced_outside_episode(tmp_path, monkeypatch, payload):
    frozen = plan(tmp_path, monkeypatch, payload)
    sleeps = []
    provider = MockHosted()
    result = comparison.execute_matrix(
        frozen, tmp_path / "work/paced", provider, live=True, sleep=sleeps.append
    )
    assert result["status"] == "completed" and provider.calls == 4
    assert len(sleeps) == 3 and all(0 < n <= 60 for n in sleeps)


def test_oversized_request_stops_without_provider_start(tmp_path, monkeypatch, payload):
    frozen = plan(tmp_path, monkeypatch, payload)
    provider = MockHosted()
    provider.request = lambda context, tokens: {"oversized": "x" * 32000}
    result = comparison.execute_matrix(frozen, tmp_path / "work/oversize", provider, live=True)
    assert result["status"] == "stopped" and provider.calls == 0
    assert result["provider_starts"] == 0 and len(result["episodes"]) == 4


def test_external_exception_is_reserved_before_send_without_raw_error_capture():
    row = {"attempted": False}
    ledger = {
        "provider_starts": 0,
        "input_bytes": 0,
        "reported_tokens": 0,
        "unknown_usage_starts": 0,
    }
    snapshots = []

    def send(request, seconds):
        assert snapshots[0]["provider_starts"] == 1
        raise RuntimeError("PRIVATE DIAGNOSTIC TEXT")

    wrapper = comparison.ReservedReport(
        SimpleNamespace(identity=comparison.MODEL, origin="mock", invoke=send),
        ledger,
        row,
        lambda: snapshots.append(copy.deepcopy(ledger)),
        True,
    )
    with pytest.raises(RuntimeError):
        wrapper.invoke({}, 10)
    assert row["outcome"] == "unknown_provider_outcome"
    assert ledger["unknown_usage_starts"] == 1
    assert "PRIVATE" not in json.dumps([ledger, row])
    with pytest.raises(ModelFailure):
        wrapper.invoke({}, 10)
    assert ledger["provider_starts"] == 1


def test_outputs_cannot_overwrite_prior_phase_or_escape_work(tmp_path, monkeypatch):
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        comparison.new_directory(tmp_path / "outside")
    path = comparison.new_directory(tmp_path / "work/new")
    with pytest.raises(FileExistsError):
        comparison.new_directory(path)


def test_one_frozen_plan_cannot_start_a_second_live_phase(tmp_path, monkeypatch):
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    directory = tmp_path / "work/plan"
    directory.mkdir(parents=True)
    path = directory / "plan.json"
    path.write_text("{}", encoding="utf-8")
    comparison.reserve_execution(path, tmp_path / "work/first")
    with pytest.raises(FileExistsError):
        comparison.reserve_execution(path, tmp_path / "work/second")
