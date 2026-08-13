import time

from jose import jwt

from app.core.config import get_settings
from app.core.gsc_oauth_state import mint_state, verify_state

_USER_ID = "11111111-1111-1111-1111-111111111111"


def test_mint_then_verify_round_trip():
    state = mint_state(_USER_ID)
    assert verify_state(state) == _USER_ID


def test_verify_rejects_garbage():
    assert verify_state("not-a-real-token") is None


def test_verify_rejects_expired_token():
    settings = get_settings()
    expired = jwt.encode(
        {"user_id": _USER_ID, "purpose": "gsc_oauth", "exp": int(time.time()) - 60},
        settings.oauth_state_secret, algorithm="HS256",
    )
    assert verify_state(expired) is None


def test_verify_rejects_wrong_purpose():
    # A token signed with the same secret but minted for something else --
    # confirms the purpose claim actually gates reuse across contexts.
    settings = get_settings()
    token = jwt.encode(
        {"user_id": _USER_ID, "purpose": "something_else", "exp": int(time.time()) + 600},
        settings.oauth_state_secret, algorithm="HS256",
    )
    assert verify_state(token) is None


def test_verify_rejects_wrong_secret():
    token = jwt.encode(
        {"user_id": _USER_ID, "purpose": "gsc_oauth", "exp": int(time.time()) + 600},
        "a-different-secret", algorithm="HS256",
    )
    assert verify_state(token) is None
