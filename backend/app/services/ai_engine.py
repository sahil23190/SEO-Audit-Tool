"""OpenAI-powered AI analysis engine. Sends a compact summary of the audit
data (all `audit_results` sections + `seo_scores`) to OpenAI, prompting it
to: explain findings, prioritize issues, generate fixes, estimate impact,
and produce a 30/60/90-day roadmap. Uses Structured Outputs so the response
is strictly typed rather than free-form text that needs re-parsing.

If no `OPENAI_API_KEY` is configured, returns the same shape with empty
lists and `skipped: true` rather than failing the audit -- mirrors
`performance.fetch_pagespeed`'s graceful-degradation pattern.
"""

import json
from typing import Any

from openai import AsyncOpenAI

# The SDK's own default is 10 minutes -- far too generous for a tool that
# promises audits finish quickly. Measured directly against the real API
# with the actual prompt/schema this sends: 15.2s, 16.1s, 16.4s across 3
# runs -- a 15s timeout was failing on the *typical* case, not just a tail
# spike. max_retries=0 (SDK-level) because we do our own single retry below
# instead -- stacking both would silently double the worst-case latency.
_REQUEST_TIMEOUT = 30.0
_MAX_RETRIES = 1  # one retry on a transient timeout/error before giving up

_FIX_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "issue": {"type": "string"},
        "explanation": {"type": "string"},
        "fix": {"type": "string"},
        "estimated_impact": {"type": "string"},
    },
    "required": ["issue", "explanation", "fix", "estimated_impact"],
    "additionalProperties": False,
}

_ROADMAP_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "task": {"type": "string"},
        "impact": {"type": "string"},
        "difficulty": {"type": "string", "enum": ["low", "medium", "high"]},
        "expected_result": {"type": "string"},
    },
    "required": ["task", "impact", "difficulty", "expected_result"],
    "additionalProperties": False,
}

_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "high_priority": {"type": "array", "items": _FIX_ITEM_SCHEMA},
        "medium_priority": {"type": "array", "items": _FIX_ITEM_SCHEMA},
        "low_priority": {"type": "array", "items": _FIX_ITEM_SCHEMA},
        "roadmap_30_day": {"type": "array", "items": _ROADMAP_ITEM_SCHEMA},
        "roadmap_60_day": {"type": "array", "items": _ROADMAP_ITEM_SCHEMA},
        "roadmap_90_day": {"type": "array", "items": _ROADMAP_ITEM_SCHEMA},
    },
    "required": [
        "summary", "high_priority", "medium_priority", "low_priority",
        "roadmap_30_day", "roadmap_60_day", "roadmap_90_day",
    ],
    "additionalProperties": False,
}

_SYSTEM_PROMPT = """You are a senior SEO consultant producing an audit report for a client.
Given structured SEO audit findings, explain the findings, prioritize the
issues by real-world SEO impact, propose concrete fixes, estimate the impact
of each fix, and build a 30/60/90-day action roadmap. Be specific and
actionable -- avoid generic advice."""

_EMPTY_RESULT: dict[str, Any] = {
    "summary": "",
    "high_priority": [],
    "medium_priority": [],
    "low_priority": [],
    "roadmap_30_day": [],
    "roadmap_60_day": [],
    "roadmap_90_day": [],
}


def _summarize_for_prompt(audit_data: dict[str, Any]) -> dict[str, Any]:
    """Trims each section down to score + issues so the prompt stays small
    -- the model doesn't need full crawl HTML/link graphs to prioritize."""
    sections = {}
    for section, data in audit_data.get("sections", {}).items():
        sections[section] = {
            "score": data.get("score"),
            "issues": data.get("issues", []),
            "passed": data.get("passed", []),
        }
    return {"url": audit_data.get("url"), "score": audit_data.get("score"), "sections": sections}


async def generate_recommendations(audit_data: dict[str, Any], *, api_key: str, model: str) -> dict[str, Any]:
    if not api_key:
        return {**_EMPTY_RESULT, "skipped": True, "reason": "OPENAI_API_KEY not configured"}

    client = AsyncOpenAI(api_key=api_key, timeout=_REQUEST_TIMEOUT, max_retries=0)
    prompt_data = _summarize_for_prompt(audit_data)

    last_error: Exception | None = None
    for attempt in range(_MAX_RETRIES + 1):
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(prompt_data)},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "seo_recommendations", "schema": _RESPONSE_SCHEMA, "strict": True},
                },
            )
            parsed = json.loads(response.choices[0].message.content)
            return {**parsed, "skipped": False, "reason": None}
        except Exception as exc:  # noqa: BLE001 -- an AI failure must not fail the whole audit
            last_error = exc

    return {**_EMPTY_RESULT, "skipped": True, "reason": f"OpenAI request failed: {last_error}"}
