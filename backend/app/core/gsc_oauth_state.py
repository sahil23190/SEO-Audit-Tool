"""Short-lived signed `state` token carrying the initiating user's id
across the Google OAuth connect -> callback round trip. `/gsc/callback` is
hit by a bare browser redirect from Google with no Authorization header
available, so the user's identity has to travel through `state` itself
rather than a header.

A signed JWT rather than a server-side store (Redis, a DB row): this
codebase's Redis usage is a per-request pool (see app/api/routes/audit.py
-- create_pool()/close() each call, not a persistent connection), so using
it here would mean opening two separate pool lifecycles across the
connect/callback round trip for something a JWT does with zero I/O.
`exp` gives TTL for free; no delete-after-use step is needed since replaying
a valid state just re-runs the same (idempotent, upserting) token exchange
for the same user.
"""

import time

from jose import JWTError, jwt

from app.core.config import get_settings

_ALGORITHM = "HS256"
_PURPOSE = "gsc_oauth"
_TTL_SECONDS = 600


def mint_state(user_id: str) -> str:
    settings = get_settings()
    payload = {"user_id": user_id, "purpose": _PURPOSE, "exp": int(time.time()) + _TTL_SECONDS}
    return jwt.encode(payload, settings.oauth_state_secret, algorithm=_ALGORITHM)


def verify_state(state: str) -> str | None:
    """Returns the user_id encoded in `state`, or None if it's missing,
    expired, malformed, or wasn't minted by mint_state()."""
    settings = get_settings()
    try:
        payload = jwt.decode(state, settings.oauth_state_secret, algorithms=[_ALGORITHM])
    except JWTError:
        return None
    if payload.get("purpose") != _PURPOSE:
        return None
    return payload.get("user_id")
