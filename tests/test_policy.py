
from policy import check_execute_policy, classify_tool, toolkit_allowed, allowed_toolkits


def test_classify_send_dangerous():
    assert classify_tool("GMAIL_SEND_EMAIL") == "dangerous"
    assert classify_tool("GMAIL_FETCH_EMAILS") == "normal"
    assert classify_tool("GMAIL_CREATE_DRAFT") == "normal"


def test_confirm_gate(monkeypatch):
    monkeypatch.delenv("HERMES_YOLO_MODE", raising=False)
    gate = check_execute_policy("GMAIL_SEND_EMAIL", confirmed=False, cfg={"policy": {"confirm_dangerous": True}})
    assert gate["ok"] is False
    assert gate["requires_confirmation"] is True

    gate2 = check_execute_policy("GMAIL_SEND_EMAIL", confirmed=True, cfg={"policy": {"confirm_dangerous": True}})
    assert gate2["ok"] is True


def test_yolo_skips_confirm(monkeypatch):
    monkeypatch.setenv("HERMES_YOLO_MODE", "1")
    gate = check_execute_policy("GMAIL_SEND_EMAIL", confirmed=False, cfg={"policy": {"confirm_dangerous": True}})
    assert gate["ok"] is True


def test_allowlist_default():
    assert "gmail" in allowed_toolkits({"toolkits": ["gmail", "github"]})
    assert toolkit_allowed("gmail", {"toolkits": ["gmail", "github"]})
    assert not toolkit_allowed("slack", {"toolkits": ["gmail", "github"]})


def test_open_mode():
    cfg = {"toolkits": ["*"]}
    assert toolkit_allowed("notion", cfg)
    assert toolkit_allowed("slack", cfg)
    assert not toolkit_allowed("", cfg)
    from policy import open_mode
    assert open_mode(cfg)
    assert not open_mode({"toolkits": ["gmail"]})
