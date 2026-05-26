import logging
import threading
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)

logger = logging.getLogger(__name__)


def main() -> None:
    from agent.task_queue import start_worker
    from slack_app.app import create_handler, post_message
    from mirror.sync import start_scheduler

    # Background: keep mirror fresh every hour.
    start_scheduler()

    # Background: process the task queue one job at a time.
    worker = threading.Thread(
        target=start_worker,
        args=(post_message,),
        daemon=True,
        name="queue-worker",
    )
    worker.start()
    logger.info("Queue worker started")

    # Foreground: Slack Bolt (Socket Mode) — blocks until process is killed.
    handler = create_handler()
    logger.info("Connecting to Slack via Socket Mode…")
    handler.start()


if __name__ == "__main__":
    main()
