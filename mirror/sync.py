"""Orchestrates codebase + DB mirror sync. Called by cron or manually."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)


def run_sync() -> None:
    from mirror.codebase import sync as sync_code
    from mirror.db import dump_schema

    results = [sync_code(), dump_schema()]
    for r in results:
        logger.info("Sync result: %s", r)


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    # Sync mirror on startup and then on every new release (cron: every hour).
    scheduler.add_job(run_sync, "interval", hours=1, id="mirror_sync")
    scheduler.start()
    logger.info("Mirror sync scheduler started (every 1h)")
    run_sync()  # initial sync on boot
    return scheduler


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_sync()
