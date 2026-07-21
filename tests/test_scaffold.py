from pathlib import Path

from scaffold import scaffold_skill_pack


def test_scaffold_creates_pack(tmp_path):
    out = scaffold_skill_pack("notion", tmp_path)
    assert out["success"] is True
    md = tmp_path / "skills" / "composio-notion" / "SKILL.md"
    assert md.exists()
    text = md.read_text()
    assert "name: composio-notion" in text
    assert "Notion" in text
    assert (tmp_path / "skills" / "composio-notion" / "references" / "tool-map.md").exists()


def test_scaffold_refuses_overwrite(tmp_path):
    assert scaffold_skill_pack("slack", tmp_path)["success"] is True
    out = scaffold_skill_pack("slack", tmp_path)
    assert out["success"] is False
    assert "already exists" in out["error"]


def test_scaffold_sanitizes_slug(tmp_path):
    out = scaffold_skill_pack("Google Calendar!", tmp_path)
    assert out["success"] is True
    assert out["slug"] == "google-calendar"
