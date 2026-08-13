"""Keeps a gsc_connections row's access token valid, refreshing via the
stored refresh token when it's expired. Access tokens are short-lived
(Google issues ~1h expiry); refresh tokens are long-lived and only ever
exchanged for a new access token, never returned to the frontend."""

from datetime import datetime, timedelta, timezone
from typing import Any

from supabase import Client

from app.core.crypto import decrypt_token, encrypt_token
from app.db.queries import update_gsc_connection_tokens
from app.services import gsc_client

# Refresh a little before the real expiry rather than exactly at it, so a
# request in flight doesn't get a token that expires mid-call.
_EXPIRY_BUFFER = timedelta(minutes=2)


async def get_valid_access_token(db: Client, connection: dict[str, Any]) -> str:
    expires_at = datetime.fromisoformat(connection["access_token_expires_at"])
    if datetime.now(timezone.utc) < expires_at - _EXPIRY_BUFFER:
        return decrypt_token(connection["access_token_encrypted"])

    refresh_token = decrypt_token(connection["refresh_token_encrypted"])
    tokens = await gsc_client.refresh_access_token(refresh_token)
    access_token = tokens["access_token"]
    new_expires_at = datetime.now(timezone.utc) + timedelta(seconds=tokens.get("expires_in", 3600))

    update_gsc_connection_tokens(
        db,
        connection_id=connection["id"],
        access_token_encrypted=encrypt_token(access_token),
        access_token_expires_at=new_expires_at.isoformat(),
    )
    return access_token
