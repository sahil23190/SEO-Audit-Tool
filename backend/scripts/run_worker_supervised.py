"""Runs the arq worker as a supervised child process and restarts it on
crash, with exponential backoff.

Why this exists: the worker process died silently more than once (a
`redis.exceptions.TimeoutError` escaping arq's own polling loop, see
`app/core/redis_settings.py` for the underlying fix to that) and nothing
brought it back -- every audit already on the queue, or enqueued after,
sat stuck at "pending"/"crawling" forever with no error surfaced anywhere.
arq's queue is durable in Redis, so a job that was waiting when the worker
died is simply picked back up once a worker process is running again --
the only missing piece was something to notice the process is gone and
start a new one. `docker-compose.prod.yml` already gets this for free from
`restart: unless-stopped`; this script is the equivalent for running the
worker directly (dev machine, or a plain VPS without Docker).

Usage (from backend/, inside the venv):
    python scripts/run_worker_supervised.py

Stop with Ctrl+C (forwarded to the worker as a graceful shutdown signal,
same as running arq directly).
"""

import logging
import signal
import subprocess
import sys
import time
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_LOG_DIR = _BACKEND_DIR / "logs"
_LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s supervisor %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(_LOG_DIR / "worker_supervisor.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("supervisor")

_MIN_BACKOFF = 2.0
_MAX_BACKOFF = 60.0
# A restart after running longer than this counts as "the worker was
# healthy and something transient killed it" -- backoff resets to the
# minimum. A restart sooner than this counts toward the fast-crash streak
# below, since it suggests a real bug rather than a network blip.
_HEALTHY_RUN_SECONDS = 120.0
# If the worker crashes this many times in a row without ever staying up
# for _HEALTHY_RUN_SECONDS, stop retrying -- that pattern means a bad
# config or import error, not a transient Redis hiccup, and restarting
# forever would just hide the real error in an infinite loop.
_MAX_FAST_CRASHES = 5

_WORKER_CMD = [sys.executable, "-m", "arq", "app.workers.worker_settings.WorkerSettings"]

_shutdown_requested = False


def _handle_shutdown_signal(signum: int, _frame: object) -> None:
    global _shutdown_requested
    _shutdown_requested = True
    logger.info("Shutdown signal received (%s) -- stopping worker and exiting", signum)


def _terminate(proc: subprocess.Popen) -> None:
    if sys.platform == "win32":
        try:
            proc.send_signal(signal.CTRL_BREAK_EVENT)
        except (ValueError, OSError):
            proc.terminate()
    else:
        proc.terminate()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        logger.warning("Worker did not exit within 15s of stop signal -- killing")
        proc.kill()
        proc.wait()


def main() -> None:
    global _shutdown_requested
    signal.signal(signal.SIGINT, _handle_shutdown_signal)
    signal.signal(signal.SIGTERM, _handle_shutdown_signal)

    popen_kwargs: dict = {"cwd": _BACKEND_DIR}
    if sys.platform == "win32":
        # Required so CTRL_BREAK_EVENT can target the worker alone rather
        # than the whole console process group (which would include us).
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

    backoff = _MIN_BACKOFF
    fast_crash_streak = 0
    logger.info("Worker supervisor starting -- command: %s (cwd=%s)", " ".join(_WORKER_CMD), _BACKEND_DIR)

    while not _shutdown_requested:
        started_at = time.monotonic()
        logger.info("Launching arq worker")
        proc = subprocess.Popen(_WORKER_CMD, **popen_kwargs)

        try:
            while proc.poll() is None:
                if _shutdown_requested:
                    logger.info("Shutdown requested -- stopping worker process")
                    _terminate(proc)
                    break
                time.sleep(1)
        except KeyboardInterrupt:
            _shutdown_requested = True
            _terminate(proc)
            break

        if _shutdown_requested:
            break

        exit_code = proc.returncode
        uptime = time.monotonic() - started_at

        if exit_code == 0:
            logger.info("Worker exited cleanly (code 0) after %.1fs -- not restarting", uptime)
            break

        logger.error("Worker crashed (exit code %s) after %.1fs uptime", exit_code, uptime)

        if uptime >= _HEALTHY_RUN_SECONDS:
            backoff = _MIN_BACKOFF
            fast_crash_streak = 0
        else:
            fast_crash_streak += 1
            backoff = min(backoff * 2, _MAX_BACKOFF)

        if fast_crash_streak >= _MAX_FAST_CRASHES:
            logger.critical(
                "Worker crashed %d times in a row within %.0fs of starting each time -- this looks "
                "like a persistent bug (bad config, import error, ...), not a transient network blip. "
                "Giving up automatic restarts; fix the underlying issue, then restart this supervisor.",
                fast_crash_streak, _HEALTHY_RUN_SECONDS,
            )
            sys.exit(1)

        logger.info("Restarting worker in %.1fs", backoff)
        time.sleep(backoff)

    logger.info("Worker supervisor exiting")


if __name__ == "__main__":
    main()
