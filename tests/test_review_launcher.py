import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "review_launcher", ROOT / "scripts/review_workspace.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_rag_launcher_keeps_archive_mounts_and_disables_hosted_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "STATE", tmp_path / "state")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    weights = tmp_path / "weights"
    weights.mkdir()
    (tmp_path / "knowledge").mkdir()
    (tmp_path / "knowledge/embedding-lock.json").write_text(json.dumps({"files": {}}))
    module.prepare(weights)
    content = (module.STATE / "compose.review.yaml").read_text()
    assert "artifact_spool:/artifacts/spool" in content
    assert "artifact_objects:/artifacts/objects" in content
    assert "KNOWLEDGE_ENABLED: '0'" not in content
    assert "CACHE_ENABLED: '0'" in content
    assert "REPORT_MODE: disabled" in content
    assert "INVESTIGATION_WORKFLOW: evidence_report" in content
    assert "GROQ_API_KEY: ''" in content
    assert "AGENT_MODE: disabled" in content
    assert "GEMINI_API_KEY: ''" in content
    assert "127.0.0.1:18011:8000" in content
    assert module.model_directory() == weights
    # A normal later start preserves the explicitly selected local RAG mode.
    module.prepare()
    assert "KNOWLEDGE_ENABLED: '1'" in (module.STATE / "compose.review.yaml").read_text()
