"""Sync a read-only snapshot of the source codebase, stripping secrets."""
import os
import subprocess
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

SNAPSHOT_DIR = Path(__file__).parent / "snapshot"

# Files/patterns to always exclude from the mirror.
EXCLUDE_PATTERNS = [
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "secrets/",
    ".git/",
    "__pycache__/",
    "*.pyc",
    "node_modules/",
    ".DS_Store",
]


def sync(source: str | None = None) -> str:
    source = source or os.environ.get("MIRROR_SOURCE_PATH")
    if not source:
        return "MIRROR_SOURCE_PATH is not set. Nothing to sync."

    if not Path(source).exists():
        return f"Source path does not exist: {source}"

    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)

    exclude_args: list[str] = []
    for pattern in EXCLUDE_PATTERNS:
        exclude_args += ["--exclude", pattern]

    cmd = [
        "rsync",
        "-a",
        "--delete",
        "--checksum",
        *exclude_args,
        source.rstrip("/") + "/",
        str(SNAPSHOT_DIR) + "/",
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            logger.error("rsync error: %s", result.stderr)
            return f"rsync failed: {result.stderr.strip()}"
        logger.info("Codebase mirror synced from %s", source)
        return f"Codebase mirror updated from {source}"
    except FileNotFoundError:
        return "rsync is not installed. Install it or sync the mirror manually."
    except subprocess.TimeoutExpired:
        return "rsync timed out after 120s."
    except Exception as e:
        logger.exception("Sync failed")
        return f"Sync error: {e}"
