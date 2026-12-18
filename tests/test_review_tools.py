"""Offline release-workspace and semantic-review integrity checks."""

import copy
import importlib

import pytest


@pytest.fixture
def tools(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("prepare_semantic_review")


def study():
    return {
        "stop": "provider_error",
        "calls_started": 2,
        "reported_tokens": 120,
        "rows": [
            {
                "case_id": "operator-case-not-for-reviewer",
                "method": "logs_only",
                "saved": {
                    "status": "complete",
                    "report": {
                        "summary": "Caller returned 502.",
                        "mode": "agent_investigation",
                        "termination_reason": "report_completed",
                        "conclusion": "inconclusive",
                        "observations": [],
                        "hypotheses": [],
                        "suggested_checks": [],
                    },
                    "evidence": [{"id": "e1", "records": [{"status_code": 502}]}],
                },
            },
            {
                "case_id": "failed-case",
                "method": "rag",
                "saved": {
                    "status": "failed",
                    "report": {"mode": "agent_partial", "termination_reason": "provider_error"},
                    "evidence": [],
                },
            },
        ],
    }


def test_packet_retains_failures_and_masks_operator_fields(tools):
    original = study()
    before = copy.deepcopy(original)
    packet, review, mapping = tools.prepare(original, "a" * 64)
    assert original == before
    assert packet["attempted_episodes"] == 2
    assert sum(unit["generated_report_completed"] for unit in packet["units"]) == 1
    assert {item["method"] for item in mapping.values()} == {"rag", "logs_only"}
    assert all("case_id" not in unit and "method" not in unit for unit in packet["units"])
    result = tools.summarize(packet, review)
    assert result["pending_review_items"] == 3
    assert result["graded_field_counts"] is None
    assert not result["study_complete"]
    assert not result["method_superiority_established"]


def test_duplicate_attempt_cannot_replace_outcome(tools):
    original = study()
    original["rows"].append(copy.deepcopy(original["rows"][0]))
    with pytest.raises(ValueError, match="Duplicate"):
        tools.prepare(original, "a" * 64)


@pytest.mark.parametrize(
    "change", ["drop_episode", "duplicate_episode", "drop_claim", "alter_packet"]
)
def test_partial_or_altered_review_cannot_complete(tools, change):
    packet, review, _ = tools.prepare(study(), "a" * 64)
    if change == "drop_episode":
        review["units"].pop()
    elif change == "duplicate_episode":
        review["units"].append(copy.deepcopy(review["units"][0]))
    elif change == "drop_claim":
        next(unit for unit in review["units"] if unit["claims"])["claims"].clear()
    else:
        packet["study_stop"] = "completed"
    with pytest.raises(ValueError):
        tools.summarize(packet, review)


def complete_review(review):
    review["reviewer"] = "Local test reviewer"
    review["reviewer_relationship"] = "test fixture; not independent"
    for unit in review["units"]:
        unit["abstention"] = {"grade": "not_assessable", "rationale": "Insufficient coverage"}
        for claim in unit["claims"]:
            claim.update(
                grade="supported",
                rationale="The source has the quoted HTTP status.",
                evidence=[{"id": "e1", "location": "records[0].status_code"}],
            )


def test_complete_field_review_does_not_complete_experiment(tools):
    packet, review, _ = tools.prepare(study(), "a" * 64)
    complete_review(review)
    result = tools.summarize(packet, review)
    assert result["review_complete"]
    assert result["graded_field_counts"] == {"supported": 1}
    assert not result["study_complete"]
    assert not result["method_superiority_established"]


@pytest.mark.parametrize(
    "change", ["no_rationale", "no_reference", "foreign_reference", "bad_grade"]
)
def test_supported_grades_require_inspectable_sources(tools, change):
    packet, review, _ = tools.prepare(study(), "a" * 64)
    complete_review(review)
    claim = next(unit for unit in review["units"] if unit["claims"])["claims"][0]
    if change == "no_rationale":
        claim["rationale"] = ""
    elif change == "no_reference":
        claim["evidence"] = []
    elif change == "foreign_reference":
        claim["evidence"][0]["id"] = "another-episode"
    else:
        claim["grade"] = "correct"
    with pytest.raises(ValueError):
        tools.summarize(packet, review)


def test_review_stack_preserves_credentials_and_targets_only_own_project(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    workspace = importlib.import_module("review_workspace")
    monkeypatch.setattr(workspace, "STATE", tmp_path)
    monkeypatch.setattr(workspace, "docker_executable", lambda: "docker")
    workspace.prepare()
    initial = (tmp_path / ".env").read_bytes()
    workspace.prepare()
    assert (tmp_path / ".env").read_bytes() == initial
    override = (tmp_path / "compose.review.yaml").read_text(encoding="utf-8")
    assert "127.0.0.1:18011:8000" in override
    assert "AGENT_MODE: disabled" in override
    assert "GEMINI_API_KEY: ''" in override
    assert "ARTIFACT_BACKEND: local" in override
    args = workspace.command("stop")
    assert args[args.index("-p") + 1] == "ii-review-workspace"
    assert args[-1] == "stop"
    assert "down" not in args and "-v" not in args
