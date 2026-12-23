import hashlib
import hmac

from src.dashboard.server import (
    _get_instance_secret,
    _hash_password,
    _verify_password_hash,
)


def test_hash_password_uses_salted_scrypt() -> None:
    pw = "SuperSecret123!"
    h1 = _hash_password(pw)
    h2 = _hash_password(pw)

    assert h1.startswith("scrypt$16384$8$1$")
    assert h2.startswith("scrypt$16384$8$1$")
    assert h1 != h2  # Per-hash random salt ensures distinct digests
    assert _verify_password_hash(pw, h1) is True
    assert _verify_password_hash(pw, h2) is True
    assert _verify_password_hash("wrong-password", h1) is False


def test_verify_password_hash_handles_empty_and_malformed() -> None:
    assert _hash_password("") == ""
    assert _verify_password_hash("", "scrypt$16384$8$1$00$00") is False
    assert _verify_password_hash("pw", "") is False
    assert _verify_password_hash("pw", "scrypt$bad$format") is False
    assert _verify_password_hash("pw", "scrypt$16384$8$1$not_hex$00") is False


def test_verify_password_hash_supports_legacy_hmac_fallback() -> None:
    pw = "LegacyUserPass!"
    secret = _get_instance_secret()
    legacy_hash = hmac.new(secret, pw.encode(), hashlib.sha256).hexdigest()

    assert _verify_password_hash(pw, legacy_hash) is True
    assert _verify_password_hash("wrong", legacy_hash) is False
