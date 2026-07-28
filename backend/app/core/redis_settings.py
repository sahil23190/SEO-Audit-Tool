"""Builds a resilient `arq.RedisSettings` from a REDIS_URL.

arq's defaults (`conn_timeout=1` second, `retry_on_timeout=False`, no retry
policy) are tuned for a local Redis on the same box. Against a hosted/
serverless Redis (e.g. Upstash's free tier) that occasionally has a slow or
dropped connection, those defaults mean a single transient blip raises
straight out of arq's own polling loop and kills the entire worker process
-- with no crash log beyond a bare traceback, and no automatic recovery.
This showed up in practice: the worker died silently more than once,
leaving audits stuck at "pending"/"crawling" indefinitely with nothing left
to consume the queue.

`RedisSettings.retry`/`retry_on_timeout`/`retry_on_error` are passed
straight through into the underlying `redis.asyncio.Redis` client that arq
uses for every command -- including the steady-state polling loop, not just
the initial connection -- so this fixes the actual failure mode, not just
the startup case.

Used by both `workers/worker_settings.py` (the long-lived polling
connection, where this matters most) and `api/routes/audit.py` (the
short-lived connection used just to enqueue a job).
"""

from arq.connections import RedisSettings
from redis.asyncio.retry import Retry
from redis.backoff import ExponentialBackoff
from redis.exceptions import ConnectionError, TimeoutError

_RETRY_POLICY = Retry(ExponentialBackoff(cap=10, base=1), retries=5)


def get_redis_settings(dsn: str) -> RedisSettings:
    settings = RedisSettings.from_dsn(dsn)
    settings.conn_timeout = 10
    settings.conn_retries = 10
    settings.conn_retry_delay = 2
    settings.retry_on_timeout = True
    settings.retry_on_error = [ConnectionError, TimeoutError]
    settings.retry = _RETRY_POLICY
    return settings
