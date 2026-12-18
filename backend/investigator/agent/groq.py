"""Explicit Groq tool-calling adapter; fixed endpoint, no retries or fallback."""

import json
import re
import time

import httpx

from .contracts import Decision
from .provider import ModelFailure, Reply, build_request
from .security import redact


def safe_error_code(response):
    # Keep only known machine codes; never retain messages or failed_generation.
    allowed = {
        "tool_use_failed",
        "model_not_found",
        "model_decommissioned",
        "invalid_api_key",
        "invalid_request_error",
        "authentication_error",
        "permission_denied",
        "rate_limit_exceeded",
        "context_length_exceeded",
        "insufficient_quota",
        "invalid_value",
        "unsupported_value",
    }
    data = bytearray()
    for chunk in response.iter_bytes():
        data.extend(chunk)
        if len(data) > 8192:
            return None
    try:
        error = json.loads(data).get("error", {})
        value = error.get("code")
        return value if isinstance(value, str) and value in allowed else None
    except (ValueError, TypeError, AttributeError):
        return None


def parse_usage(body):
    usage = body.get("usage")
    if not isinstance(usage, dict):
        raise ModelFailure("missing_or_invalid_usage")
    counts = [usage.get(key) for key in ("prompt_tokens", "completion_tokens", "total_tokens")]
    if any(type(v) is not int or not 0 <= v <= 10000000 for v in counts):
        raise ModelFailure("missing_or_invalid_usage")
    details = usage.get("completion_tokens_details") or {}
    if not isinstance(details, dict):
        raise ModelFailure("missing_or_invalid_usage")
    thought = details.get("reasoning_tokens", 0)
    if (
        type(thought) is not int
        or not 0 <= thought <= counts[1]
        or counts[2] < counts[0] + counts[1]
    ):
        raise ModelFailure("missing_or_invalid_usage")
    return dict(input=counts[0], output=counts[1] - thought, thought=thought, total=counts[2])


def send_groq(api_key, request, remaining_seconds, transport=None):
    if remaining_seconds <= 0:
        raise ModelFailure("provider_timeout")
    deadline = time.monotonic() + remaining_seconds
    try:
        with httpx.Client(
            timeout=min(30.0, remaining_seconds),
            trust_env=False,
            follow_redirects=False,
            transport=transport,
        ) as client:
            with client.stream(
                "POST",
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": "Bearer " + api_key},
                json=request,
            ) as response:
                if response.status_code == 429:
                    raise ModelFailure(
                        "provider_rate_limited",
                        status_code=429,
                        provider_code=safe_error_code(response),
                    )
                if not response.is_success:
                    raise ModelFailure(
                        "provider_request_failed",
                        status_code=response.status_code,
                        provider_code=safe_error_code(response),
                    )
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > 256000 or time.monotonic() >= deadline:
                        raise ModelFailure("provider_response_limit")
        body = json.loads(data)
    except httpx.TimeoutException:
        raise ModelFailure("provider_timeout") from None
    except httpx.RequestError:
        raise ModelFailure("provider_transport_error") from None
    except ValueError:
        raise ModelFailure("invalid_provider_response") from None
    if not isinstance(body, dict):
        raise ModelFailure("invalid_provider_response")
    return body


class GroqProvider:
    origin = "groq"

    def __init__(self, model, api_key, *, free_tier_confirmed=False, transport=None):
        if (
            not isinstance(model, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,119}", model)
            or ".." in model
        ):
            raise ValueError("A specific Groq model ID is required")
        if not api_key or not free_tier_confirmed:
            raise ValueError("Configure a key and explicitly confirm the Groq Free plan")
        self.model, self._api_key, self.transport = model, api_key, transport
        self.identity = "groq:" + model

    def request(self, context, output_tokens):
        # Share approved prompt, trusted context and schemas; no Gemini network call.
        template = build_request(redact(context, secrets=(self._api_key,)), output_tokens)
        request = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "\n\n".join(
                        p["text"] for p in template["systemInstruction"]["parts"]
                    ),
                },
                {"role": "user", "content": template["contents"][0]["parts"][0]["text"]},
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": d["name"],
                        "description": d["description"],
                        "parameters": d["parametersJsonSchema"],
                    },
                }
                for d in template["tools"][0]["functionDeclarations"]
            ],
            "tool_choice": "required",
            "parallel_tool_calls": False,
            "temperature": 0,
            "max_completion_tokens": output_tokens,
            "n": 1,
            "stream": False,
        }

        if self.model == "qwen/qwen3.8-27b":
            request.update(reasoning_effort="none", reasoning_format="hidden")
        elif self.model in {"openai/gpt-oss-20b", "openai/gpt-oss-120b"}:
            request.update(reasoning_effort="low", include_reasoning=False)
        return request

    def invoke(self, request, remaining_seconds):
        body = send_groq(self._api_key, request, remaining_seconds, self.transport)
        usage = parse_usage(body)
        try:
            choices = body["choices"]
            if (
                not isinstance(choices, list)
                or len(choices) != 1
                or not isinstance(choices[0], dict)
                or choices[0].get("finish_reason") != "tool_calls"
                or not isinstance(choices[0].get("message"), dict)
            ):
                raise ValueError("Incomplete or ambiguous response")
            calls = choices[0]["message"]["tool_calls"]
            if (
                not isinstance(calls, list)
                or len(calls) != 1
                or not isinstance(calls[0], dict)
                or calls[0].get("type") != "function"
            ):
                raise ValueError("Exactly one local function required")
            function = calls[0]["function"]
            if not isinstance(function, dict):
                raise ValueError("Invalid function payload")
            decision = Decision.model_validate(
                {"name": function["name"], "arguments": json.loads(function["arguments"])}
            )
            decision.validated()
            # Enforce explicit one-shot requests outside the model's instructions.
            choice = request.get("tool_choice")
            if isinstance(choice, dict) and decision.name != choice["function"]["name"]:
                raise ValueError("Disallowed action")
        except (ValueError, KeyError, TypeError):
            raise ModelFailure("invalid_model_action", usage) from None
        served = body.get("model")
        if not isinstance(served, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._/-]{0,119}", served
        ):
            served = None
        return Reply(decision, usage, served)
