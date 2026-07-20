
from hooks import match_router, build_context, on_pre_llm_call
import hooks as hooks_mod


def test_match_gmail():
    m = match_router("please triage my unread gmail inbox")
    assert m is not None
    assert "composio:composio-gmail" in m["skills"]
    assert "composio:composio" in m["skills"]


def test_match_github():
    m = match_router("summarize open pull requests that need review")
    assert m is not None
    assert "composio:composio-github" in m["skills"]


def test_no_match():
    assert match_router("what's the weather in fort worth") is None


def test_dedupe(monkeypatch):
    hooks_mod._LAST_INJECT.clear()
    monkeypatch.setenv("HERMES_HOME", "/tmp/hermes-composio-test-home")
    msg = "check my gmail inbox please"
    a = on_pre_llm_call(user_message=msg, session_id="s1")
    b = on_pre_llm_call(user_message=msg, session_id="s1")
    assert a is not None and "context" in a
    assert b is None  # deduped
