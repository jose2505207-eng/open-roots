"""Worker entry point: structured heartbeat loop with graceful shutdown.

Run: python -m openroots_worker.main
"""

from __future__ import annotations

import logging
import signal
import sys
import threading
import time
from types import FrameType

import structlog

from openroots_worker import __version__

HEARTBEAT_SECONDS = 30.0

_shutdown = threading.Event()


def _configure_logging() -> None:
    logging.basicConfig(stream=sys.stdout, format="%(message)s", level="INFO")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(sys.stdout),
    )


def heartbeat_payload(started_at: float) -> dict[str, object]:
    return {
        "service": "openroots-worker",
        "version": __version__,
        "uptime_seconds": round(time.monotonic() - started_at, 1),
    }


def _handle_signal(signum: int, _frame: FrameType | None) -> None:
    structlog.get_logger("openroots.worker").info("shutdown_signal", signal=signum)
    _shutdown.set()


def run(heartbeat_seconds: float = HEARTBEAT_SECONDS) -> None:
    _configure_logging()
    log = structlog.get_logger("openroots.worker")
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    started_at = time.monotonic()
    log.info("worker_started", version=__version__)
    while not _shutdown.is_set():
        log.info("heartbeat", **heartbeat_payload(started_at))
        _shutdown.wait(heartbeat_seconds)
    log.info("worker_stopped")


if __name__ == "__main__":
    run()
