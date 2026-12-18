"""A separate, deterministic sharing copy; never rewrites investigation evidence."""

import copy
import hashlib
import json

from pydantic import BaseModel, ConfigDict, Field

from .agent.security import redact
from .repository import Conflict

POLICY = "sanitized-v1"
WARNING = "Pattern redaction cannot detect every secret or personal detail. Review before sharing."


class ExportOptions(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    omit_incident_text: bool = True
    omit_log_messages: bool = False
    omit_runbook_content: bool = True

    def key(self):
        flags = sum(int(value) << i for i, value in enumerate(self.model_dump().values()))
        return f"{POLICY}-{flags}"

    @classmethod
    def from_key(cls, key):
        if not key.startswith(POLICY + "-") or key[-1:] not in "01234567":
            raise ValueError("Unsupported export policy")
        if key != f"{POLICY}-{key[-1]}":
            raise ValueError("Unsupported export policy")
        flags = int(key[-1])
        return cls(**{name: bool(flags & (1 << i)) for i, name in enumerate(cls.model_fields)})


class ReviewedExport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    options: ExportOptions = Field(default_factory=ExportOptions)
    expected_checksum: str = Field(pattern=r"^[a-f0-9]{64}$")


def export_bytes(original, options):
    if original["status"] not in {"complete", "failed", "cancelled"}:
        raise Conflict("Wait for a terminal investigation before preparing a sharing copy")
    before = copy.deepcopy(original)
    value = redact(before)

    def changed(left, right):
        if type(left) is not type(right):
            return 1
        if isinstance(left, dict):
            return sum(changed(item, right[key]) for key, item in left.items())
        if isinstance(left, list):
            return sum(changed(a, b) for a, b in zip(left, right, strict=True))
        return int(left != right)

    recognized = changed(before, value)
    omitted = 0

    def omit(container, fields):
        nonlocal omitted
        for field in fields:
            if field in container and container[field] is not None:
                container[field] = "[OMITTED]"
                omitted += 1

    if options.omit_incident_text:
        omit(value["incident"], ("title", "description"))
    for evidence in value.get("evidence", []):
        if options.omit_log_messages:
            for record in evidence.get("records", []):
                omit(record, ("message",))
        if options.omit_runbook_content:
            for hit in evidence.get("hits", []):
                omit(hit, ("body",))
    # Reports can contain copies of the source fields, not just citations.
    report = value.get("report") or {}
    if options.omit_runbook_content:
        for hit in report.get("retrieved_guidance", []):
            omit(hit, ("body",))
    if options.omit_log_messages and report.get("mode") in {
        "evidence_collection_only",
        "evidence_collection_with_retrieval",
    }:
        for observation in report.get("observations", []):
            omit(observation, ("text",))
    value["evidence"] = sorted(value.get("evidence", []), key=lambda row: row["id"])
    value["export_metadata"] = {
        "policy": POLICY,
        "options": options.model_dump(),
        "recognized_values_redacted": recognized,
        "fields_omitted": omitted,
        "warning": WARNING,
        "references": "IDs refer to original local evidence; omitted text is not independently verifiable here.",
    }
    payload = json.dumps(value, indent=2, sort_keys=True, allow_nan=False).encode()
    if len(payload) > 5_000_000:
        raise ValueError("Sharing copy exceeds the 5 MB export limit")
    return payload


def preview(original, options):
    payload = export_bytes(original, options)
    return {
        "content": payload.decode(),
        "checksum": hashlib.sha256(payload).hexdigest(),
        "size": len(payload),
        "options": options.model_dump(),
        "warning": WARNING,
    }


def reviewed_bytes(original, review):
    payload = export_bytes(original, review.options)
    if hashlib.sha256(payload).hexdigest() != review.expected_checksum:
        raise Conflict(
            "The sharing copy changed. Preview it again before downloading or archiving."
        )
    return payload
