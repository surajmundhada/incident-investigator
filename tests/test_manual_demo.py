import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from investigator.agent.provider import ModelFailure
from investigator.agent.workflow import Investigator
from investigator.repository import LostLease
from investigator.schemas import IncidentCreate
from test_agent import ScriptedProvider, prepare

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from demo_worker_once import PacedProvider  # noqa: E402


def test_selected_claim_cannot_take_another_queued_job(repo, payload):
    older = repo.admit(IncidentCreate(**payload), "older")
    selected = repo.admit(IncidentCreate(**{**payload, "title": "Selected case"}), "selected")
    claim = repo.claim(investigation_id=selected["investigation_id"])
    assert claim.investigation_id == selected["investigation_id"]
    assert repo.investigation(older["investigation_id"])["status"] == "queued"
    assert repo.claim(investigation_id="f" * 32) is None
    assert repo.claim(investigation_id=selected["investigation_id"]) is None


def test_cancellation_during_request_preparation_prevents_provider_send(repo, payload):
    claim, incident, initial, tools = prepare(repo, payload)
    provider = ScriptedProvider([])

    def request(context, output_tokens):
        repo.cancel(claim.investigation_id)
        return context

    provider.request = request
    with pytest.raises(LostLease):
        Investigator(repo, provider, tools).run(claim, incident, initial)
    assert provider.calls == 0


def test_time_spent_preparing_request_counts_toward_budget(repo, payload):
    claim, incident, initial, tools = prepare(repo, payload)
    now = [1.0]
    provider = ScriptedProvider([])

    def request(context, output_tokens):
        now[0] = 200.0
        return context

    provider.request = request
    report = Investigator(repo, provider, tools, clock=lambda: now[0]).run(claim, incident, initial)
    assert report["termination_reason"] == "time_budget_exhausted"
    assert report["usage"]["model_calls"] == 0
    assert provider.calls == 0


def test_pacing_happens_before_next_send_and_actual_starts_are_bounded():
    now = [0.0]
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        now[0] += seconds

    reply = SimpleNamespace(
        usage={"total": 10},
        model_version="fake",
        decision=SimpleNamespace(model_dump=lambda **kw: {}),
    )
    base = SimpleNamespace(
        identity="fake", origin="groq", request=lambda *args: {}, invoke=lambda *args: reply
    )
    record = {"provider_starts": 0, "traces": []}
    provider = PacedProvider(base, record, lambda: None, clock=lambda: now[0], sleep=sleep)
    provider.invoke(provider.request({}, 2048), 120)
    now[0] = 10
    provider.invoke(provider.request({}, 2048), 100)
    assert sleeps == [50]
    assert record["provider_starts"] == 2
    with pytest.raises(ModelFailure):
        provider.invoke({}, 30)


def test_first_error_latches_demo_stop():
    calls = []

    def fail(*args):
        calls.append(1)
        raise ModelFailure("provider_rate_limited", status_code=429)

    base = SimpleNamespace(identity="fake", origin="groq", invoke=fail)
    record = {"provider_starts": 0, "traces": []}
    provider = PacedProvider(base, record, lambda: None)
    with pytest.raises(ModelFailure):
        provider.invoke({}, 120)
    with pytest.raises(ModelFailure):
        provider.invoke({}, 120)
    assert len(calls) == 1
    assert record["traces"][0]["http_status"] == 429


@pytest.mark.parametrize("status", [None, "running", "queued"])
def test_restore_refuses_unknown_or_nonterminal_selected_run(tmp_path, monkeypatch, status):
    import json

    import manual_demo

    monkeypatch.setattr(manual_demo, "ROOT", tmp_path)
    directory = tmp_path / "work/session"
    directory.mkdir(parents=True)
    (directory / "owner.json").write_text("{}")
    if status is not None:
        (directory / "result.json").write_text(json.dumps({"status": status}))
    monkeypatch.setattr(sys, "argv", ["manual_demo.py", "restore", "--directory", str(directory)])
    monkeypatch.setattr(
        manual_demo.subprocess, "run", lambda *a, **kw: pytest.fail("Must not restart worker")
    )
    with pytest.raises(ValueError):
        manual_demo.main()


def test_demo_build_uses_explicit_repository_dockerfile_and_no_credential_argument():
    import manual_demo

    args = manual_demo.build_arguments("docker")
    assert args[args.index("--file") + 1] == str(manual_demo.ROOT / "infra/Dockerfile")
    assert args[args.index("--target") + 1] == "agent"
    assert "--env-file" not in args


def test_worker_preflight_accepts_real_snapshot_digest_without_claim_or_provider_call(
    tmp_path, monkeypatch, capsys
):
    import demo_worker_once

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "demo_worker_once.py",
            "--investigation-id",
            "a" * 32,
            "--snapshot-id",
            "b" * 64,
            "--result",
            str(tmp_path / "unused.json"),
        ],
    )
    demo_worker_once.main()
    assert '"provider_starts": 0' in capsys.readouterr().out
    assert not (tmp_path / "unused.json").exists()
