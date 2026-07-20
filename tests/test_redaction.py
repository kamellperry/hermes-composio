
from redaction import redact_text, truncate_value


def test_redact_bearer():
    s = redact_text("Authorization: Bearer abcdefghijklmnop")
    assert "REDACTED" in s
    assert "abcdefghijklmnop" not in s


def test_truncate():
    big = {"data": "x" * 5000}
    out = truncate_value(big, max_chars=200)
    assert isinstance(out, dict)
    assert out.get("truncated") is True
