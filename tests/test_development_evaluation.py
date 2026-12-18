import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "development_qualification", ROOT / "scripts/development_evaluation.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def provider(active=False, **overrides):
    study = dict(calls_started=0, input_bytes=0, reported_tokens=0, **overrides)
    row = {"traces": []}
    base = SimpleNamespace(identity="fake", origin="fake")
    base.invoke = lambda request, seconds: SimpleNamespace(
        usage={"total": 10},
        decision=SimpleNamespace(model_dump=lambda **kwargs: {}),
        model_version="fake",
    )
    return module.BudgetProvider(base, study, row, lambda: None, active)


def request():
    return {"contents": [{"parts": [{"text": json.dumps({"evidence": []})}]}]}


@pytest.mark.parametrize(
    "overrides",
    [
        {"calls_started": 10},
        {"input_bytes": 320000},
        {"reported_tokens": 60000},
        {"stop": "provider_error"},
    ],
)
def test_batch_caps_reject_before_provider(overrides):
    wrapped = provider()
    wrapped.study.update(overrides)
    wrapped.base.invoke = lambda *args: pytest.fail("Provider must not run")
    with pytest.raises(module.ModelFailure):
        wrapped.invoke(request(), 120)
    assert wrapped.row["traces"] == []


def test_per_start_bytes_reject_before_provider():
    wrapped = provider()
    payload = request()
    payload["padding"] = "x" * 32001
    with pytest.raises(module.ModelFailure):
        wrapped.invoke(payload, 120)
    assert wrapped.study["calls_started"] == 0


def test_unknown_outcome_keeps_reservation_and_stops():
    wrapped = provider()

    def fail(*args):
        raise RuntimeError("interrupted")

    wrapped.base.invoke = fail
    with pytest.raises(RuntimeError):
        wrapped.invoke(request(), 120)
    assert wrapped.study["calls_started"] == 1
    assert wrapped.row["traces"][0]["outcome"] == "reserved_unknown"
    assert wrapped.study["stop"] == "unknown_provider_outcome"


def test_provider_failure_stops_without_retry():
    wrapped = provider()

    def fail(*args):
        raise module.ModelFailure("provider_unavailable")

    wrapped.base.invoke = fail
    with pytest.raises(module.ModelFailure):
        wrapped.invoke(request(), 120)
    assert wrapped.study["calls_started"] == 1
    assert wrapped.study["stop"] == "provider_error"


def test_success_records_usage_and_episode_cap():
    wrapped = provider()
    wrapped.invoke(request(), 120)
    assert wrapped.study["reported_tokens"] == 10
    assert wrapped.row["traces"][0]["outcome"] == "returned"
    with pytest.raises(module.ModelFailure):
        wrapped.invoke(request(), 120)
    assert wrapped.study["calls_started"] == 1
