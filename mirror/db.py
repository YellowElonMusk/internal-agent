"""Dump the database schema (not data) into the mirror for reference."""
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)
SCHEMA_FILE = Path(__file__).parent / "snapshot" / "_schema.sql"


def dump_schema() -> str:
    dsn = os.environ.get("MIRROR_DB_DSN")
    if not dsn:
        return "MIRROR_DB_DSN is not set. Skipping schema dump."

    # Parse the DSN to extract connection details for pg_dump.
    # Expected format: postgresql://user:pass@host:port/dbname
    try:
        from urllib.parse import urlparse

        p = urlparse(dsn)
        env = os.environ.copy()
        if p.password:
            env["PGPASSWORD"] = p.password

        cmd = [
            "pg_dump",
            "--schema-only",
            "--no-owner",
            "--no-acl",
            f"--host={p.hostname or 'localhost'}",
            f"--port={p.port or 5432}",
            f"--username={p.username or 'postgres'}",
            p.path.lstrip("/"),
        ]

        import subprocess

        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, env=env
        )
        if result.returncode != 0:
            return f"pg_dump failed: {result.stderr.strip()}"

        SCHEMA_FILE.parent.mkdir(parents=True, exist_ok=True)
        SCHEMA_FILE.write_text(result.stdout)
        logger.info("Schema dumped to %s", SCHEMA_FILE)
        return f"Schema dumped to {SCHEMA_FILE}"

    except FileNotFoundError:
        return "pg_dump not found. Install postgresql-client or dump the schema manually."
    except Exception as e:
        logger.exception("Schema dump failed")
        return f"Schema dump error: {e}"
