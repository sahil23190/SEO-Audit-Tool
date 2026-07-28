"""Outbound webhook notification -- the concrete "n8n integration ready"
hook: point `WEBHOOK_URL` at an n8n Webhook-trigger node and it fires on
every audit completion/failure. No-ops when unset; a delivery failure is
logged but never allowed to affect the audit itself.
"""

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(10.0)


async def notify(event: str, payload: dict[str, Any], *, webhook_url: str) -> None:
    if not webhook_url:
        return

    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.post(webhook_url, json={"event": event, **payload})
            response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning("Webhook delivery to %s failed for event %s: %s", webhook_url, event, exc)
