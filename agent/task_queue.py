import sqlite3
import time
import logging
from pathlib import Path
from typing import Callable

logger = logging.getLogger(__name__)
DB_PATH = Path(__file__).parent.parent / "queue.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = _connect()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            channel      TEXT NOT NULL,
            thread_ts    TEXT,
            user_id      TEXT,
            prompt       TEXT NOT NULL,
            status       TEXT DEFAULT 'PENDING',
            result       TEXT,
            created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def enqueue(channel: str, thread_ts: str | None, user_id: str, prompt: str) -> int:
    conn = _connect()
    cur = conn.execute(
        "INSERT INTO tasks (channel, thread_ts, user_id, prompt) VALUES (?, ?, ?, ?)",
        (channel, thread_ts, user_id, prompt),
    )
    task_id = cur.lastrowid
    conn.commit()
    conn.close()
    logger.info("Enqueued task %d", task_id)
    return task_id


def start_worker(post_message: Callable[[str, str | None, str], None]) -> None:
    """Blocking worker loop. Run in a daemon thread."""
    from agent.claude_runner import run_claude

    init_db()
    logger.info("Queue worker started")

    while True:
        try:
            conn = _connect()
            row = conn.execute(
                "SELECT * FROM tasks WHERE status = 'PENDING' ORDER BY created_at ASC LIMIT 1"
            ).fetchone()

            if not row:
                conn.close()
                time.sleep(1)
                continue

            task_id = row["id"]
            conn.execute(
                "UPDATE tasks SET status='RUNNING', updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (task_id,),
            )
            conn.commit()
            conn.close()

            logger.info("Running task %d: %.80s", task_id, row["prompt"])

            try:
                result = run_claude(row["prompt"])
                status = "DONE"
            except Exception:
                logger.exception("Task %d failed", task_id)
                result = "Sorry, something went wrong while processing your request."
                status = "FAILED"

            conn = _connect()
            conn.execute(
                "UPDATE tasks SET status=?, result=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (status, result, task_id),
            )
            conn.commit()
            conn.close()

            post_message(row["channel"], row["thread_ts"], result)

        except Exception:
            logger.exception("Worker loop error")
            time.sleep(5)
