import time

import pytest
from fastapi import HTTPException
from jose import jwt

from app.core.security import get_current_user_id_optional, get_current_user_id_required

_SECRET = "test-secret"  # matches conftest.py's _isolate_secrets fixture
_USER_ID = "11111111-1111-1111-1111-111111111111"


def _make_token(*, sub: str = _USER_ID, aud: str = "authenticated", exp_delta: int = 3600) -> str:
    return jwt.encode(
        {"sub": sub, "aud": aud, "exp": int(time.time()) + exp_delta},
        _SECRET,
        algorithm="HS256",
    )


def test_optional_returns_none_with_no_header():
    assert get_current_user_id_optional(None) is None


def test_optional_returns_none_with_garbled_token():
    assert get_current_user_id_optional("Bearer not-a-real-token") is None


def test_optional_returns_none_with_expired_token():
    expired = _make_token(exp_delta=-3600)
    assert get_current_user_id_optional(f"Bearer {expired}") is None


def test_optional_returns_none_with_wrong_signature():
    wrong_secret_token = jwt.encode(
        {"sub": _USER_ID, "aud": "authenticated", "exp": int(time.time()) + 3600},
        "a-different-secret",
        algorithm="HS256",
    )
    assert get_current_user_id_optional(f"Bearer {wrong_secret_token}") is None


def test_optional_returns_sub_with_valid_token():
    token = _make_token()
    assert get_current_user_id_optional(f"Bearer {token}") == _USER_ID


def test_required_raises_401_with_no_header():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_id_required(None)
    assert exc_info.value.status_code == 401


def test_required_raises_401_with_invalid_token():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_id_required("Bearer garbage")
    assert exc_info.value.status_code == 401


def test_required_returns_sub_with_valid_token():
    token = _make_token()
    assert get_current_user_id_required(f"Bearer {token}") == _USER_ID
