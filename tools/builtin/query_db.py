"""Run read-only SQL queries against the DB mirror."""
import os
import logging

logger = logging.getLogger(__name__)


def query_db(sql: str) -> str:
    dsn = os.environ.get("MIRROR_DB_DSN")
    if not dsn:
        return (
            "No database configured. "
            "Set MIRROR_DB_DSN in .env (e.g. postgresql://user:pass@host/db)."
        )

    sql_upper = sql.strip().upper()
    if not sql_upper.startswith("SELECT") and not sql_upper.startswith("WITH"):
        return "Only SELECT / WITH queries are allowed."

    try:
        import psycopg2
        import psycopg2.extras

        conn = psycopg2.connect(dsn, options="-c default_transaction_read_only=on")
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute(sql)
        rows = cur.fetchmany(100)
        cur.close()
        conn.close()

        if not rows:
            return "Query returned no rows."

        headers = [d[0] for d in cur.description]
        lines = ["\t".join(headers)]
        for row in rows:
            lines.append("\t".join(str(v) for v in row))
        if len(rows) == 100:
            lines.append("(limited to 100 rows)")
        return "\n".join(lines)

    except ImportError:
        return "psycopg2 is not installed. Run: uv add psycopg2-binary"
    except Exception as e:
        logger.exception("DB query failed")
        return f"Query error: {e}"


def register_tool() -> None:
    from tools.registry import register

    register(
        name="query_db",
        description=(
            "Run a read-only SELECT query against the database. "
            "Returns up to 100 rows as tab-separated text. "
            "Only SELECT and WITH statements are permitted."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "A read-only SQL SELECT statement"},
            },
            "required": ["sql"],
        },
        fn=query_db,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run a read-only DB query")
    parser.add_argument("sql")
    args = parser.parse_args()
    print(query_db(args.sql))
