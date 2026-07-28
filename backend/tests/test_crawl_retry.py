"""Tests the crawl retry/backoff branch in `workers.tasks.run_audit_job`.
Calls the task directly with hand-built `ctx` dicts (as arq itself would
pass `job_try`) rather than running a real arq worker loop -- this is a
unit test of the retry-vs-fail decision, not an integration test of arq's
scheduler.
"""

import asyncio

import pytest
from arq import Retry

from app.workers import tasks
from tests.test_worker_pipeline import _RecordingClient


async def _failing_crawl(url, **kwargs):
    raise RuntimeError("simulated crawl failure")


def test_crawl_failure_raises_retry_when_attempts_remain(monkeypatch):
    client = _RecordingClient("https://example.com")
    monkeypatch.setattr(tasks, "get_supabase_admin", lambda: client)
    monkeypatch.setattr(tasks.crawler, "crawl_site", _failing_crawl)

    with pytest.raises(Retry) as exc_info:
        asyncio.run(tasks.run_audit_job({"job_try": 1}, "retry-audit-id"))

    assert exc_info.value.defer_score == 2000  # 2**1 seconds, in ms
    assert all(u["status"] != "failed" for u in client.status_updates)


def test_crawl_failure_marks_failed_after_max_tries(monkeypatch):
    client = _RecordingClient("https://example.com")
    monkeypatch.setattr(tasks, "get_supabase_admin", lambda: client)
    monkeypatch.setattr(tasks.crawler, "crawl_site", _failing_crawl)

    asyncio.run(tasks.run_audit_job({"job_try": tasks._MAX_CRAWL_TRIES}, "retry-audit-id"))

    statuses = [u["status"] for u in client.status_updates]
    assert statuses[-1] == "failed"
