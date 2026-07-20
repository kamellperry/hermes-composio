
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "composio",
    "composio-gmail",
    "composio-gmail-inbox-triage",
    "composio-github",
    "composio-github-pr-triage",
]

REQUIRED_HEADINGS = ["## Overview", "## "]


def test_skill_packs_exist():
    for name in REQUIRED:
        md = ROOT / "skills" / name / "SKILL.md"
        assert md.exists(), name
        text = md.read_text()
        assert text.startswith("---\n")
        assert f"name: {name}" in text
        assert "description:" in text
        assert "## Overview" in text


def test_plugin_yaml():
    y = (ROOT / "plugin.yaml").read_text()
    assert "name: composio" in y
    assert "composio_execute" in y
