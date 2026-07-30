from app.core.config import get_settings
from app.core.redis_settings import get_redis_settings
from app.workers.tasks import run_audit_job

_settings = get_settings()


class WorkerSettings:
    functions = [run_audit_job]
    redis_settings = get_redis_settings(_settings.redis_url)
    max_jobs = 5
    # Crawling now covers a whole site (up to 75 pages, see crawler.py) so
    # this needs real headroom, not just a quick-scan budget. Measured
    # directly, run to run, on the same real site: crawl alone ranged
    # 42s-104s depending on shared-hosting load, and a full pipeline run
    # (crawl + all analysis modules + PageSpeed + AI recommendations)
    # landed at 137.7s even when the crawl itself got cut short. This is a
    # generous outer safety net on top of each phase's own internal timeout
    # (crawl ~150s, PageSpeed ~35s, AI ~30s, link-checking ~16s, ...) -- not
    # the primary bound -- covering things those internal timeouts can't
    # see (e.g. Supabase/DB latency, PDF rendering, scheduling delay under
    # heavy concurrent load).
    job_timeout = 300
    max_tries = 3  # retries on transient crawl failures -- see workers/tasks.py

    @staticmethod
    async def on_startup(ctx: dict) -> None:  # noqa: ANN401
        import logging

        logging.getLogger("arq.worker").info("Sanddex worker ready (resilient Redis connection)")
