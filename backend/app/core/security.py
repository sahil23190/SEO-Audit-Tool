"""Optional and required auth dependencies for FastAPI routes. Verifies
Supabase-issued access tokens locally against the project's JWKS (JSON Web
Key Set) rather than a remote auth.get_user() call per request. This
project's Supabase Auth uses asymmetric signing keys (ES256) -- there is no
shared secret to verify against, so verification means fetching the
project's public keys from its well-known JWKS endpoint and matching by the
token's `kid`.

Two dependencies, not one, because they have genuinely different failure
behavior: `get_current_user_id_optional` must never block a request just
because a token is missing/stale (audit-taking stays fully anonymous --
see the "Bring Back Accounts" plan), while `get_current_user_id_required`
is for routes that are meaningless without an owner (the audit-history
list).
"""

import time

import httpx
from fastapi import Header, HTTPException, status
from jose import JWTError, jwt

from app.core.config import get_settings

_AUDIENCE = "authenticated"
_JWKS_CACHE_TTL_SECONDS = 3600

_jwks_cache: dict[str, dict] = {}
_jwks_fetched_at = 0.0


def _fetch_jwks(*, force: bool = False) -> dict[str, dict]:
    global _jwks_cache, _jwks_fetched_at
    if not force and _jwks_cache and (time.monotonic() - _jwks_fetched_at) < _JWKS_CACHE_TTL_SECONDS:
        return _jwks_cache
    settings = get_settings()
    url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
    response = httpx.get(url, timeout=5.0)
    response.raise_for_status()
    _jwks_cache = {key["kid"]: key for key in response.json()["keys"]}
    _jwks_fetched_at = time.monotonic()
    return _jwks_cache


def _decode(authorization: str | None) -> dict | None:
    if not authorization:
        return None
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        return None
    try:
        header = jwt.get_unverified_header(token)
        kid, alg = header.get("kid"), header.get("alg")
        if not kid or not alg:
            return None
        matching_key = _fetch_jwks().get(kid)
        if matching_key is None:
            # Key rotation: refetch once before giving up on an unknown kid.
            matching_key = _fetch_jwks(force=True).get(kid)
        if matching_key is None:
            return None
        return jwt.decode(token, matching_key, algorithms=[alg], audience=_AUDIENCE)
    except (JWTError, httpx.HTTPError, KeyError, ValueError):
        return None


def get_current_user_id_optional(authorization: str | None = Header(default=None)) -> str | None:
    claims = _decode(authorization)
    return claims.get("sub") if claims else None


def get_current_user_id_required(authorization: str | None = Header(default=None)) -> str:
    claims = _decode(authorization)
    if not claims or not claims.get("sub"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
    return claims["sub"]
