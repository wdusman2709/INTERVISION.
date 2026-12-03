"""Minimal structured operational logging without logging prompts, answers, or secrets."""
import logging
import os
import time
from contextlib import contextmanager


def configure_logging():
    level = os.getenv("INTERVISION_LOG_LEVEL", "INFO").upper()
    logging.basicConfig(level=getattr(logging, level, logging.INFO), format="%(asctime)s %(levelname)s %(name)s %(message)s")
    return logging.getLogger("intervision")


@contextmanager
def timed_operation(name: str, logger=None):
    logger = logger or logging.getLogger("intervision.performance")
    start = time.perf_counter()
    try:
        yield
    except Exception as exc:
        logger.error("operation_failed name=%s exception_type=%s", name, type(exc).__name__)
        raise
    finally:
        logger.info("operation_finished name=%s duration_ms=%.1f", name, (time.perf_counter() - start) * 1000)
