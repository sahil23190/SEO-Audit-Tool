"""Arq task definitions. `run_audit_job` is the single entry point enqueued
by `POST /audit`; it owns the full pipeline for one audit: crawl -> run
whichever of the 8 analysis modules were requested (the "Choose scope"
picker; all 8 by default) -> renormalized weighted score -> AI
recommendations -> PDF report -> persist. Transient crawl failures are
retried with backoff (see `_MAX_CRAWL_TRIES`, which must match
`WorkerSettings.max_tries`); a webhook fires on both terminal outcomes if
`WEBHOOK_URL` is configured.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from arq import Retry
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.core.supabase_client import get_supabase_admin
from app.db.queries import get_audit_row, update_audit_status, upsert_audit_result, upsert_seo_score
from app.services import (
    ai_engine, content_seo, crawler, geo_aeo_audit, mobile_audit, onpage_seo, pdf_generator, performance,
    schema_audit, scoring, security_audit, technical_seo, webhook,
)

logger = logging.getLogger(__name__)

# Must match WorkerSettings.max_tries (app/workers/worker_settings.py) --
# kept as a separate constant to avoid a tasks.py <-> worker_settings.py
# circular import.
_MAX_CRAWL_TRIES = 3


async def run_audit_job(ctx: dict[str, Any], audit_id: str) -> None:
    db = get_supabase_admin()
    settings = get_settings()
    audit = get_audit_row(db, audit_id=audit_id)
    url = audit["url"]
    requested_categories = set(audit.get("requested_categories") or scoring.WEIGHTS.keys() | {"mobile"})
    job_try = ctx.get("job_try", 1)

    update_audit_status(db, audit_id=audit_id, status="crawling", progress=10)

    # Crawling a real site is the slowest, most opaque phase (a couple of
    # minutes isn't unusual) -- without this, the progress bar sits frozen
    # at 10% the whole time and looks hung even when it isn't. Reported
    # progress is deduped so a burst of pages finishing together (workers
    # run concurrently) doesn't spam the DB with redundant writes.
    _last_reported = {"pct": 10}

    async def _report_crawl_progress(crawled: int, total: int) -> None:
        pct = 10 + min(int(crawled / max(total, 1) * 18), 18)
        if pct > _last_reported["pct"]:
            _last_reported["pct"] = pct
            update_audit_status(db, audit_id=audit_id, status="crawling", progress=pct)

    try:
        crawl = await crawler.crawl_site(url, on_progress=_report_crawl_progress)
    except Exception as exc:  # noqa: BLE001 -- decide retry vs. permanent failure below
        if job_try < _MAX_CRAWL_TRIES:
            logger.warning("Crawl attempt %s/%s failed for audit %s: %s", job_try, _MAX_CRAWL_TRIES, audit_id, exc)
            raise Retry(defer=2**job_try) from exc

        error_message = f"Crawl failed after {job_try} attempts: {exc}"
        update_audit_status(db, audit_id=audit_id, status="failed", error_message=error_message)
        await webhook.notify(
            "audit.failed", {"audit_id": audit_id, "url": url, "error_message": error_message},
            webhook_url=settings.webhook_url,
        )
        return

    if not crawl.pages:
        error_message = "Crawl returned no pages"
        update_audit_status(db, audit_id=audit_id, status="failed", error_message=error_message)
        await webhook.notify(
            "audit.failed", {"audit_id": audit_id, "url": url, "error_message": error_message},
            webhook_url=settings.webhook_url,
        )
        return

    # Unlike the crawl phase, nothing below has its own retry/failure
    # handling -- a real-world site can trip an edge case in any analysis
    # module (malformed HTML, an unusual TLS config, ...), and arq's own
    # job_timeout cancels this coroutine outright if it overruns. Either
    # way, an exception here must never leave the audit stuck at
    # "analyzing"/"generating_report" forever with nothing telling the user
    # what happened -- that silent-hang shape is the exact bug already hit
    # twice before (crawler hang, worker crash). CancelledError is caught
    # (and re-raised) too so arq's own job_timeout cancellation still marks
    # the audit "failed" before the task is torn down.
    try:
        update_audit_status(db, audit_id=audit_id, status="analyzing", progress=30)

        # Parsed once here and shared read-only across every module below
        # that needs it (technical/onpage/content/schema/mobile/geo_aeo) --
        # each used to call BeautifulSoup(page.html, "lxml") independently,
        # which measured as 204 redundant parses (51 pages x 4 of these
        # modules, in a profiled run) and roughly half of the whole
        # analysis window. Safe to share across the threaded modules below
        # (asyncio.to_thread) because nothing may mutate it -- the one
        # place that used to (content_seo/geo_aeo_audit's _visible_text,
        # via .decompose()) now copies first. security_audit and
        # performance don't touch page HTML at all, so they don't take it.
        pages_html = {page.url: BeautifulSoup(page.html, "lxml") for page in crawl.pages if page.html}

        # PageSpeed is a real server-side Lighthouse run (commonly 15-30s)
        # and doesn't depend on any of the other modules' output, so it runs
        # in the same gather() rather than being awaited afterward -- that
        # used to add its full latency on top of everything else instead of
        # overlapping with it.
        #
        # Only categories in requested_categories (the "Choose scope" pick,
        # see AuditCreate.categories) actually run -- factories rather than
        # already-created coroutines so a deselected category's coroutine is
        # never constructed (avoids a stray "coroutine was never awaited").
        category_factories: dict[str, Any] = {
            "technical": lambda: technical_seo.audit_technical(crawl, pages_html),
            "onpage": lambda: asyncio.to_thread(onpage_seo.audit_onpage, crawl, pages_html),
            "content": lambda: asyncio.to_thread(content_seo.audit_content, crawl, pages_html),
            "schema": lambda: asyncio.to_thread(schema_audit.audit_schema, crawl, pages_html),
            "security": lambda: security_audit.audit_security(crawl),
            "mobile": lambda: mobile_audit.audit_mobile(crawl, pages_html),
            "performance": lambda: performance.fetch_pagespeed(url, api_key=settings.google_pagespeed_api_key),
            "geo_aeo": lambda: asyncio.to_thread(geo_aeo_audit.audit_geo_aeo, crawl, pages_html),
        }
        selected = [key for key in category_factories if key in requested_categories]
        results = await asyncio.gather(*(category_factories[key]() for key in selected))
        sections = dict(zip(selected, results))

        update_audit_status(db, audit_id=audit_id, status="analyzing", progress=70)

        for section, data in sections.items():
            upsert_audit_result(db, audit_id=audit_id, section=section, data=data)

        score = scoring.compute_seo_score(
            {key: data["score"] for key, data in sections.items() if key in scoring.WEIGHTS}
        )
        upsert_seo_score(db, audit_id=audit_id, score=score)

        update_audit_status(db, audit_id=audit_id, status="generating_report", progress=90)

        ai_result = await ai_engine.generate_recommendations(
            {"url": url, "score": score["overall_score"], "sections": sections},
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )
        upsert_audit_result(db, audit_id=audit_id, section="ai_recommendations", data=ai_result)
    except asyncio.CancelledError:
        logger.error("Audit %s cancelled (likely job_timeout) during analysis phase", audit_id)
        update_audit_status(db, audit_id=audit_id, status="failed", error_message="Audit timed out during analysis")
        raise
    except Exception as exc:  # noqa: BLE001 -- must never leave the audit stuck; see comment above
        error_message = f"Analysis failed: {exc}"
        logger.exception("Audit %s failed during analysis/scoring/AI phase", audit_id)
        update_audit_status(db, audit_id=audit_id, status="failed", error_message=error_message)
        await webhook.notify(
            "audit.failed", {"audit_id": audit_id, "url": url, "error_message": error_message},
            webhook_url=settings.webhook_url,
        )
        return

    try:
        await pdf_generator.render_report(
            db,
            audit_id=audit_id,
            audit_data={
                "url": url,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "score": score,
                "sections": sections,
                "ai": ai_result,
            },
        )
    except Exception:  # noqa: BLE001 -- results/score are already saved; a PDF failure shouldn't fail the audit
        logger.exception("PDF generation failed for audit %s", audit_id)

    update_audit_status(db, audit_id=audit_id, status="completed", progress=100)
    await webhook.notify(
        "audit.completed",
        {"audit_id": audit_id, "url": url, "overall_score": score["overall_score"], "grade": score["grade"]},
        webhook_url=settings.webhook_url,
    )
