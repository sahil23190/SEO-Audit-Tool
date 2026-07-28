from app.core.config import get_settings
from app.core.redis_settings import get_redis_settings
from app.workers.tasks import run_audit_job

_settings = get_settings()


class WorkerSettings:
    functions = [run_audit_job]
    redis_settings = get_redis_settings(_settings.redis_url)
    max_jobs = 5
    # Every phase now has its own tight internal timeout (crawl ~18s,
    # PageSpeed ~15s, AI ~12s, link-checking ~8s, ...) targeting a ~50s
    # audit end-to-end. This is a generous outer safety net on top of that
    # -- not the primary bound -- covering things those internal timeouts
    # can't see (e.g. Supabase/DB latency, PDF rendering, scheduling delay
    # under heavy concurrent load).
    job_timeout = 150
    max_tries = 3  # retries on transient crawl failures -- see workers/tasks.py

    @staticmethod
    async def on_startup(ctx: dict) -> None:  # noqa: ANN401
        import logging

        logging.getLogger("arq.worker").info("Sanddex worker ready (resilient Redis connection)")
