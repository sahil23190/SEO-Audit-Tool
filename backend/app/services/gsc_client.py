"""Raw REST calls to Google's OAuth2 endpoints and the Search Console API
(`webmasters/v3`) -- no Google SDK, matching this codebase's existing style
of hand-rolled httpx calls over heavy client libraries (see
app/core/security.py's JWKS fetch). The Search Console API is plain
REST/JSON; a full SDK buys nothing here.

Two real API quirks worth calling out since they're easy to get wrong and
neither is obvious from casual reading of the docs:
- Country filter values are 3-letter ISO codes ("usa", not "us").
- searchAnalytics.query has no pagination cursor -- "there might be more
  rows" is inferred by getting back exactly `rowLimit` rows, not a token.
"""

import urllib.parse
from datetime import date
from typing import Any

import httpx

from app.core.config import get_settings

_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_SITES_URL = "https://www.googleapis.com/webmasters/v3/sites"
_SEARCH_ANALYTICS_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
_MAX_ROW_LIMIT = 25000


def build_authorize_url(state: str) -> str:
    settings = get_settings()
    params = {
        "client_id": settings.google_oauth_client_id,
        "redirect_uri": settings.google_oauth_redirect_uri,
        "response_type": "code",
        "scope": _SEARCH_ANALYTICS_SCOPE,
        "access_type": "offline",
        # Forces Google to re-issue a refresh_token even on a repeat
        # connect from a user who already granted access once before --
        # without this, a reconnect can silently come back with no
        # refresh_token at all (Google only issues it on first consent).
        "prompt": "consent",
        "state": state,
    }
    return f"{_AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"


async def exchange_code_for_tokens(code: str) -> dict[str, Any]:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            _TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.google_oauth_client_id,
                "client_secret": settings.google_oauth_client_secret,
                "redirect_uri": settings.google_oauth_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        response.raise_for_status()
        return response.json()


async def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            _TOKEN_URL,
            data={
                "refresh_token": refresh_token,
                "client_id": settings.google_oauth_client_id,
                "client_secret": settings.google_oauth_client_secret,
                "grant_type": "refresh_token",
            },
        )
        response.raise_for_status()
        return response.json()


async def list_sites(access_token: str) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(_SITES_URL, headers={"Authorization": f"Bearer {access_token}"})
        response.raise_for_status()
        # siteEntry is absent entirely (not an empty list) when the
        # account has zero verified properties -- guard, don't assume.
        entries = response.json().get("siteEntry") or []
        return [e for e in entries if e.get("permissionLevel") != "siteUnverifiedUser"]


async def query_search_analytics(
    access_token: str,
    site_url: str,
    *,
    start_date: date,
    end_date: date,
    dimensions: list[str],
    filters: list[dict[str, str]] | None = None,
    row_limit: int = 5000,
) -> list[dict[str, Any]]:
    """Returns every row for the date range, paginating internally (the API
    has no cursor -- "more rows exist" is inferred from a full page).

    `filters` is a flat list of `{"dimension", "operator", "expression"}`
    dicts, ANDed together (GSC's `dimensionFilterGroups` supports OR-of-AND
    groups; a single AND group covers every use in this app -- e.g. country
    equals "usa", or query equals "best running shoes" for a targeted
    single-keyword lookup). Remember: country values are 3-letter ISO
    codes ("usa", not "us")."""
    encoded_site = urllib.parse.quote(site_url, safe="")
    url = f"{_SITES_URL}/{encoded_site}/searchAnalytics/query"

    body: dict[str, Any] = {
        "startDate": start_date.isoformat(),
        "endDate": end_date.isoformat(),
        "dimensions": dimensions,
        "rowLimit": min(row_limit, _MAX_ROW_LIMIT),
        "dataState": "final",
    }
    if filters:
        body["dimensionFilterGroups"] = [{"filters": filters}]

    rows: list[dict[str, Any]] = []
    start_row = 0
    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.post(
                url, headers={"Authorization": f"Bearer {access_token}"}, json={**body, "startRow": start_row},
            )
            response.raise_for_status()
            page = response.json().get("rows") or []
            rows.extend(page)
            if len(page) < body["rowLimit"]:
                break
            start_row += body["rowLimit"]
    return rows
