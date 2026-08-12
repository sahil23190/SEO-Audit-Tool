"""Optional and required auth dependencies for FastAPI routes. Verifies
Supabase-issued access tokens locally (HS256, the project's JWT secret)
rather than a remote auth.get_user() call per request.

Two dependencies, not one, because they have genuinely different failure
behavior: `get_current_user_id_optional` must never block a request just
because a token is missing/stale (audit-taking stays fully anonymous --
see the "Bring Back Accounts" plan), while `get_current_user_id_required`
is for routes that are meaningless without an owner (the audit-history
list).
"""

from fastapi import Header, HTTPException, status
from jose import JWTError, jwt

from app.core.config import get_settings

_ALGORITHM = "HS256"
_AUDIENCE = "authenticated"


def _decode(authorization: str | None) -> dict | None:
    if not authorization:
        return None
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        return None
    settings = get_settings()
    try:
        return jwt.decode(token, settings.supabase_jwt_secret, algorithms=[_ALGORITHM], audience=_AUDIENCE)
    except JWTError:
        return None


def get_current_user_id_optional(authorization: str | None = Header(default=None)) -> str | None:
    claims = _decode(authorization)
    return claims.get("sub") if claims else None


def get_current_user_id_required(authorization: str | None = Header(default=None)) -> str:
    claims = _decode(authorization)
    if not claims or not claims.get("sub"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
    return claims["sub"]
