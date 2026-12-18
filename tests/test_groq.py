import json

import httpx
import pytest
from investigator.agent.groq import GroqProvider, parse_usage
from investigator.agent.provider import ModelFailure, configured_provider
from investigator.agent.security import redact


def body():
    return {
        "model": "test/model",
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "tool_calls": [
                        {
                            "type": "function",
                            "function": {
                                "name": "get_service_dependencies",
                                "arguments": json.dumps({"service": "checkout"}),
                            },
                        }
                    ]
                },
            }
        ],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 20,
            "total_tokens": 120,
            "completion_tokens_details": {"reasoning_tokens": 5},
        },
    }


def provider(handler):
    return GroqProvider(
        "test/model",
        "private-test-key",
        free_tier_confirmed=True,
        transport=httpx.MockTransport(handler),
    )


def test_fixed_endpoint_one_call_only_and_no_key_in_body():
    seen = []

    def handle(request):
        seen.append(request)
        assert request.url.host == "api.groq.com"
        assert request.url.path == "/openai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer private-test-key"
        assert "private-test-key" not in request.content.decode()
        return httpx.Response(200, json=body())

    p = provider(handle)
    request = p.request(
        {"incident": {"service": "checkout", "description": "private-test-key"}}, 512
    )
    reply = p.invoke(request, 10)
    assert reply.decision.arguments == {"service": "checkout"}
    assert reply.usage == dict(input=100, output=15, thought=5, total=120)
    assert len(seen) == 1
    assert request["parallel_tool_calls"] is False
    assert request["tool_choice"] == "required"
    assert "$ref" not in json.dumps(request["tools"])
    assert len(request["tools"]) == 4


@pytest.mark.parametrize("status", [302, 400, 401, 403, 429, 503])
def test_errors_are_sanitized_no_retry_or_redirect(status):
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(
            status, text="sensitive private-test-key", headers={"location": "https://example.com"}
        )

    p = provider(handle)
    with pytest.raises(ModelFailure) as exc:
        p.invoke(p.request({}, 512), 10)
    assert exc.value.status_code == status
    assert "private-test-key" not in str(exc.value)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "kind",
    [
        "unknown_tool",
        "multiple",
        "bad_arguments",
        "incomplete",
        "no_usage",
        "oversize",
        "wrong_choice",
    ],
)
def test_bad_or_disallowed_actions_are_rejected(kind):
    result = body()
    if kind == "unknown_tool":
        result["choices"][0]["message"]["tool_calls"][0]["function"]["name"] = "shell"
    if kind == "multiple":
        result["choices"][0]["message"]["tool_calls"] *= 2
    if kind == "bad_arguments":
        result["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = (
            '{"service":"checkout","extra":true}'
        )
    if kind == "incomplete":
        result["choices"][0]["finish_reason"] = "length"
    if kind == "no_usage":
        result.pop("usage")
    if kind == "oversize":
        result["padding"] = "x" * 260001
    p = provider(lambda request: httpx.Response(200, json=result))
    request = p.request({}, 512)
    if kind == "wrong_choice":
        request["tool_choice"] = {"type": "function", "function": {"name": "finish_investigation"}}
    with pytest.raises(ModelFailure):
        p.invoke(request, 10)


@pytest.mark.parametrize(
    "usage",
    [
        {"prompt_tokens": True, "completion_tokens": 1, "total_tokens": 2},
        {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 1},
        {
            "prompt_tokens": 1,
            "completion_tokens": 1,
            "total_tokens": 2,
            "completion_tokens_details": {"reasoning_tokens": 3},
        },
    ],
)
def test_invalid_usage_not_counted_as_zero(usage):
    with pytest.raises(ModelFailure):
        parse_usage({"usage": usage})


def test_explicit_configuration_and_no_implicit_fallback(monkeypatch):
    monkeypatch.setenv("AGENT_MODE", "disabled")
    monkeypatch.setenv("GROQ_API_KEY", "private-test-key")
    assert configured_provider() is None
    monkeypatch.setenv("AGENT_MODE", "groq")
    monkeypatch.setenv("GROQ_MODEL", "test/model")
    monkeypatch.setenv("GROQ_FREE_TIER_CONFIRMED", "0")
    with pytest.raises(ValueError):
        configured_provider()
    monkeypatch.setenv("GROQ_FREE_TIER_CONFIRMED", "1")
    assert isinstance(configured_provider(), GroqProvider)
    monkeypatch.setenv("AGENT_MODE", "arbitrary")
    with pytest.raises(ValueError):
        configured_provider()


def test_new_credential_patterns_redacted_in_dicts_and_strings():
    value = "gsk_" + "x" * 30
    assert value not in redact("Authorization=" + value)
    assert redact({"GROQ_API_KEY": "not-a-recognized-prefix"})["GROQ_API_KEY"] == "[REDACTED]"
    assert "arbitrary-value" not in redact("GROQ_API_KEY=arbitrary-value")


def test_compose_only_worker_receives_groq_credentials():
    from pathlib import Path

    import yaml

    root = Path(__file__).resolve().parents[1]
    document = yaml.safe_load((root / "compose.agent.yaml").read_text())
    receiving = [
        name
        for name, service in document["services"].items()
        if "GROQ_API_KEY" in service.get("environment", {})
    ]
    assert receiving == ["worker"]
    assert "${AGENT_MODE:-disabled}" == document["services"]["worker"]["environment"]["AGENT_MODE"]


@pytest.mark.parametrize(
    "fragment",
    [
        {"choices": [1]},
        {"choices": [{"finish_reason": "tool_calls", "message": None}]},
        {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [1]}}]},
    ],
)
def test_malformed_nested_response_is_controlled_failure(fragment):
    result = body()
    result.update(fragment)
    p = provider(lambda request: httpx.Response(200, json=result))
    with pytest.raises(ModelFailure, match="invalid_model_action"):
        p.invoke(p.request({}, 512), 10)


@pytest.mark.parametrize(
    "code,expected", [("tool_use_failed", "tool_use_failed"), ("arbitrary-sensitive-value", None)]
)
def test_provider_error_keeps_only_allowlisted_machine_code(code, expected):
    p = provider(
        lambda request: httpx.Response(
            400,
            json={
                "error": {
                    "code": code,
                    "message": "private-test-key",
                    "failed_generation": "private incident",
                }
            },
        )
    )
    with pytest.raises(ModelFailure) as exc:
        p.invoke(p.request({}, 512), 10)
    assert exc.value.provider_code == expected
    assert "private" not in str(exc.value)


@pytest.mark.parametrize("model", ["qwen/qwen3.8-27b", "openai/gpt-oss-20b", "openai/gpt-oss-120b"])
def test_documented_model_specific_reasoning_controls(model):
    p = GroqProvider(model, "fake-key", free_tier_confirmed=True)
    request = p.request({}, 2048)
    assert request["max_completion_tokens"] == 2048
    if model.startswith("qwen/"):
        assert request["reasoning_effort"] == "none"
        assert request["reasoning_format"] == "hidden"
        assert "include_reasoning" not in request
    else:
        assert request["reasoning_effort"] == "low"
        assert request["include_reasoning"] is False
        assert "reasoning_format" not in request
