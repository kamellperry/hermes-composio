
from auth import resolve_user_id, _slug


def test_profile_user_id(monkeypatch):
    monkeypatch.setenv("HERMES_PROFILE", "hazel")
    ident = resolve_user_id({"user_id_strategy": "profile"})
    assert ident["user_id"] == "hermes-hazel"
    assert ident["strategy"] == "profile"
    assert ident["profile"] == "hazel"


def test_static_user_id(monkeypatch):
    monkeypatch.delenv("HERMES_PROFILE", raising=False)
    ident = resolve_user_id({"user_id_strategy": "static", "static_user_id": "kamell-personal"})
    assert ident["user_id"] == "kamell-personal"
    assert ident["strategy"] == "static"


def test_slug():
    assert _slug("My Profile!") == "My-Profile"
