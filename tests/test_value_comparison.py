import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import value_comparison as value  # noqa: E402


def wrapped(active=False):
    study = dict(provider_starts=0, input_bytes=0, reported_tokens=0)
    row = {"traces": []}
    base = SimpleNamespace(identity="fake", origin="fake")
    return value.CappedProvider(base, study, row, lambda: None, active)


def request():
    return {"contents": [{"parts": [{"text": "{}"}]}]}


@pytest.mark.parametrize(
    "field,limit", [("provider_starts", 12), ("input_bytes", 384000), ("reported_tokens", 80000)]
)
def test_comparison_stops_at_batch_limit_without_sending(field, limit):
    provider = wrapped()
    provider.study[field] = limit
    provider.base.invoke = lambda *args: pytest.fail("Must not send")
    with pytest.raises(value.ModelFailure):
        provider.invoke(request(), 120)
    assert provider.row["traces"] == []


def test_comparison_preserves_http_error_and_blocks_next_start():
    provider = wrapped()

    def fail(*args):
        raise value.ModelFailure("provider_request_failed", status_code=503)

    provider.base.invoke = fail
    with pytest.raises(value.ModelFailure):
        provider.invoke(request(), 120)
    assert provider.row["traces"][0]["http_status"] == 503
    assert provider.study["stop"] == "provider_error"
    with pytest.raises(value.ModelFailure):
        provider.invoke(request(), 120)
    assert provider.study["provider_starts"] == 1


def test_one_shot_retains_identical_schemas_and_only_allows_finish():
    provider = wrapped()
    payload = {
        "tools": [
            {"functionDeclarations": [{"name": "search_logs"}, {"name": "finish_investigation"}]}
        ],
        "toolConfig": {"functionCallingConfig": {"mode": "ANY"}},
    }
    provider.base.request = lambda context, tokens: payload
    result = provider.request({}, 1024)
    assert len(result["tools"][0]["functionDeclarations"]) == 2
    assert result["toolConfig"]["functionCallingConfig"]["allowedFunctionNames"] == [
        "finish_investigation"
    ]


def test_eager_baseline_collects_only_permitted_services(monkeypatch):
    monkeypatch.setattr(value, "permitted_services", lambda incident: {"checkout", "payment"})
    seen = []

    def collect(incident):
        seen.append(incident["service"])
        return {"service": incident["service"], "records": []}

    logs = SimpleNamespace(collect=collect)
    repo = SimpleNamespace(record_evidence=lambda claim, key, payload: payload)
    result = value.initial_evidence(
        repo, None, {"service": "checkout"}, logs, None, "eager_context"
    )
    assert seen == ["checkout", "payment"]
    assert len(result) == 2
    seen.clear()
    value.initial_evidence(repo, None, {"service": "checkout"}, logs, None, "initial_logs")
    assert seen == ["checkout"]


def test_complete_fallback_is_not_a_successful_generated_report():
    assert not value.decision_success(
        {
            "status": "complete",
            "report": {"mode": "evidence_only", "termination_reason": "provider_request_failed"},
        }
    )
    assert value.decision_success(
        {"report": {"mode": "agent_investigation", "termination_reason": "report_completed"}}
    )
