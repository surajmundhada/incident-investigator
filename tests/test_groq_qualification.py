import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from investigator.agent.provider import ModelFailure  # noqa: E402
from qualify_groq import OneShot  # noqa: E402


def wrapper(invoke):
    base = SimpleNamespace(identity="groq:fake", origin="groq", invoke=invoke)
    record = {"provider_starts": 0}
    return OneShot(base, record, lambda: None)


def test_reserves_before_send_and_refuses_second_request():
    seen = []
    wrapped = wrapper(lambda *args: None)

    def invoke(request, seconds):
        assert wrapped.record["provider_starts"] == 1
        assert wrapped.record["outcome"] == "reserved_unknown"
        seen.append(request)
        return SimpleNamespace(
            usage={"total": 12},
            model_version="fake",
            decision=SimpleNamespace(
                model_dump=lambda **kwargs: {"name": "finish_investigation", "arguments": {}}
            ),
        )

    wrapped.base.invoke = invoke
    wrapped.invoke({}, 10)
    assert wrapped.record["usage"] == {"total": 12}
    assert wrapped.record["declared_action"]["name"] == "finish_investigation"
    with pytest.raises(ModelFailure):
        wrapped.invoke({}, 10)
    assert len(seen) == 1


def test_qualification_retains_status_and_never_retries():
    def invoke(*args):
        raise ModelFailure("provider_request_failed", status_code=503)

    wrapped = wrapper(invoke)
    with pytest.raises(ModelFailure):
        wrapped.invoke({}, 10)
    assert wrapped.record["provider_starts"] == 1
    assert wrapped.record["http_status"] == 503
    assert wrapped.record["outcome"] == "provider_request_failed"


def test_unknown_qualification_outcome_is_preserved():
    def invoke(*args):
        raise RuntimeError("interrupted")

    wrapped = wrapper(invoke)
    with pytest.raises(RuntimeError):
        wrapped.invoke({}, 10)
    assert wrapped.record["outcome"] == "unknown_provider_outcome"
    with pytest.raises(ModelFailure):
        wrapped.invoke({}, 10)


def test_explicit_larger_output_cap_still_forces_finish():
    wrapped = wrapper(lambda *args: None)
    wrapped.output_tokens = 2048
    wrapped.base.request = lambda context, tokens: {"max_completion_tokens": tokens}
    request = wrapped.request({}, 2048)
    assert request["max_completion_tokens"] == 2048
    assert request["tool_choice"]["function"]["name"] == "finish_investigation"


def test_finish_only_qualification_rejects_tool_action_in_code():
    wrapped = wrapper(
        lambda *args: SimpleNamespace(
            usage={"input": 10, "output": 2, "thought": 0, "total": 12},
            model_version="fake",
            decision=SimpleNamespace(
                model_dump=lambda **kwargs: {
                    "name": "search_logs",
                    "arguments": {"service": "payment"},
                }
            ),
        )
    )
    with pytest.raises(ModelFailure) as error:
        wrapped.invoke({}, 10)
    assert error.value.code == "invalid_model_action"
    assert wrapped.record["provider_starts"] == 1
    assert wrapped.record["outcome"] == "unexpected_qualification_action"
    assert wrapped.record["usage"]["total"] == 12
