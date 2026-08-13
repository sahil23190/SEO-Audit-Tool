"""Google Search Console connection management: OAuth connect/callback,
listing verified properties, selecting one, and disconnecting. Separate
from Supabase's own login OAuth (different scope, optional per-user
integration) -- see app/core/gsc_oauth_state.py for why the callback route
below has no auth dependency."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from starlette.responses import RedirectResponse
from supabase import Client

from app.api.deps import get_db
from app.core.config import get_settings
from app.core.crypto import encrypt_token
from app.core.gsc_oauth_state import mint_state, verify_state
from app.core.security import get_current_user_id_required
from app.db.queries import (
    delete_gsc_connection, get_gsc_connection, select_gsc_property, upsert_gsc_connection,
)
from app.models.gsc import GscConnectUrlOut, GscPropertiesOut, GscPropertyOut, GscStatusOut
from app.services import gsc_client
from app.services.gsc_tokens import get_valid_access_token

router = APIRouter(prefix="/gsc", tags=["gsc"])


@router.get("/status", response_model=GscStatusOut)
def get_status(user_id: str = Depends(get_current_user_id_required), db: Client = Depends(get_db)) -> GscStatusOut:
    connection = get_gsc_connection(db, user_id=user_id)
    if not connection:
        return GscStatusOut(connected=False)
    return GscStatusOut(
        connected=True,
        selected_property=connection.get("selected_property"),
        last_synced_at=connection.get("last_synced_at"),
    )


@router.get("/connect", response_model=GscConnectUrlOut)
def connect(user_id: str = Depends(get_current_user_id_required)) -> GscConnectUrlOut:
    state = mint_state(user_id)
    return GscConnectUrlOut(authorize_url=gsc_client.build_authorize_url(state))


@router.get("/callback")
async def callback(code: str | None = None, state: str | None = None, db: Client = Depends(get_db)) -> RedirectResponse:
    settings = get_settings()
    user_id = verify_state(state) if state else None
    if not code or not user_id:
        return RedirectResponse(f"{settings.frontend_url}/keywords?gsc=error")

    try:
        tokens = await gsc_client.exchange_code_for_tokens(code)
        refresh_token = tokens.get("refresh_token")
        if not refresh_token:
            # Google only issues a refresh_token on first consent; since
            # /gsc/connect always passes prompt=consent this shouldn't
            # normally happen, but fail loudly rather than store a
            # connection that can never refresh its access token.
            return RedirectResponse(f"{settings.frontend_url}/keywords?gsc=error")

        expires_at = datetime.now(timezone.utc) + timedelta(seconds=tokens.get("expires_in", 3600))
        upsert_gsc_connection(
            db,
            user_id=user_id,
            refresh_token_encrypted=encrypt_token(refresh_token),
            access_token_encrypted=encrypt_token(tokens["access_token"]),
            access_token_expires_at=expires_at.isoformat(),
        )
    except Exception:  # noqa: BLE001 -- any failure here must still redirect somewhere sane, not 500 a bare browser redirect
        return RedirectResponse(f"{settings.frontend_url}/keywords?gsc=error")

    return RedirectResponse(f"{settings.frontend_url}/keywords?gsc=connected")


@router.get("/properties", response_model=GscPropertiesOut)
async def list_properties(
    user_id: str = Depends(get_current_user_id_required), db: Client = Depends(get_db),
) -> GscPropertiesOut:
    connection = get_gsc_connection(db, user_id=user_id)
    if not connection:
        raise HTTPException(status.HTTP_409_CONFLICT, "Search Console is not connected")
    access_token = await get_valid_access_token(db, connection)
    sites = await gsc_client.list_sites(access_token)
    return GscPropertiesOut(
        properties=[GscPropertyOut(site_url=s["siteUrl"], permission_level=s["permissionLevel"]) for s in sites],
    )


class SelectPropertyIn(BaseModel):
    property: str


@router.post("/select-property", response_model=GscStatusOut)
def select_property(
    payload: SelectPropertyIn, user_id: str = Depends(get_current_user_id_required), db: Client = Depends(get_db),
) -> GscStatusOut:
    connection = get_gsc_connection(db, user_id=user_id)
    if not connection:
        raise HTTPException(status.HTTP_409_CONFLICT, "Search Console is not connected")
    select_gsc_property(db, connection_id=connection["id"], property=payload.property)
    return GscStatusOut(connected=True, selected_property=payload.property, last_synced_at=connection.get("last_synced_at"))


@router.post("/disconnect", status_code=status.HTTP_204_NO_CONTENT)
def disconnect(user_id: str = Depends(get_current_user_id_required), db: Client = Depends(get_db)) -> None:
    delete_gsc_connection(db, user_id=user_id)
