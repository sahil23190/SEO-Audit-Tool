import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from app.core.security import get_current_user_id_optional, get_current_user_id_required

_USER_ID = "11111111-1111-1111-1111-111111111111"


def _other_private_pem() -> str:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()


def test_optional_returns_none_with_no_header():
    assert get_current_user_id_optional(None) is None


def test_optional_returns_none_with_garbled_token():
    assert get_current_user_id_optional("Bearer not-a-real-token") is None


def test_optional_returns_none_with_expired_token(make_token):
    expired = make_token(exp_delta=-3600)
    assert get_current_user_id_optional(f"Bearer {expired}") is None


def test_optional_returns_none_with_wrong_signature(make_token):
    # Same kid as what the mocked JWKS serves, but signed with a different
    # keypair -- the kid lookup succeeds, signature verification must not.
    token = make_token(key=_other_private_pem())
    assert get_current_user_id_optional(f"Bearer {token}") is None


def test_optional_returns_none_with_unknown_kid(make_token):
    token = make_token(kid="some-other-kid")
    assert get_current_user_id_optional(f"Bearer {token}") is None


def test_optional_returns_sub_with_valid_token(make_token):
    token = make_token()
    assert get_current_user_id_optional(f"Bearer {token}") == _USER_ID


def test_required_raises_401_with_no_header():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_id_required(None)
    assert exc_info.value.status_code == 401


def test_required_raises_401_with_invalid_token():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_id_required("Bearer garbage")
    assert exc_info.value.status_code == 401


def test_required_returns_sub_with_valid_token(make_token):
    token = make_token()
    assert get_current_user_id_required(f"Bearer {token}") == _USER_ID


def test_fetch_jwks_builds_url_from_settings_and_caches(monkeypatch):
    calls = []

    class _FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"keys": [{"kid": "abc", "kty": "RSA"}]}

    def _fake_get(url, timeout):
        calls.append(url)
        return _FakeResponse()

    import app.core.security as security_module
    from app.core.config import get_settings

    monkeypatch.setattr(security_module, "_jwks_cache", {}, raising=False)
    monkeypatch.setattr(security_module, "_jwks_fetched_at", 0.0, raising=False)
    monkeypatch.setattr(security_module.httpx, "get", _fake_get)
    monkeypatch.setenv("SUPABASE_URL", "https://proj.supabase.co")
    get_settings.cache_clear()

    keys = security_module._fetch_jwks()
    assert keys == {"abc": {"kid": "abc", "kty": "RSA"}}
    assert calls == ["https://proj.supabase.co/auth/v1/.well-known/jwks.json"]

    # Second call within the TTL window should be served from cache, not refetched.
    security_module._fetch_jwks()
    assert len(calls) == 1

    # force=True always refetches regardless of TTL.
    security_module._fetch_jwks(force=True)
    assert len(calls) == 2
