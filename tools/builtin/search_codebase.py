"""Search the codebase mirror with grep."""
import subprocess
import os
from pathlib import Path

SNAPSHOT_DIR = Path(__file__).parent.parent.parent / "mirror" / "snapshot"


def search_codebase(query: str, path: str = ".", file_pattern: str = "*") -> str:
    base = (SNAPSHOT_DIR / path).resolve()
    if not base.exists():
        return f"Mirror not found at {SNAPSHOT_DIR}. Run scripts/sync_mirror.sh first."

    try:
        result = subprocess.run(
            [
                "grep",
                "-rn",
                "--include", f"{file_pattern}",
                "--max-count", "5",
                "-m", "50",
                query,
                str(base),
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        output = result.stdout.strip()
        if not output:
            return f"No matches for '{query}' in {path}."
        lines = output.splitlines()
        if len(lines) > 50:
            lines = lines[:50]
            lines.append(f"… ({len(result.stdout.splitlines()) - 50} more lines truncated)")
        # Strip the long snapshot prefix for readability
        prefix = str(SNAPSHOT_DIR)
        return "\n".join(l.replace(prefix + "/", "") for l in lines)
    except subprocess.TimeoutExpired:
        return "Search timed out."
    except Exception as e:
        return f"Search error: {e}"


def register_tool() -> None:
    from tools.registry import register

    register(
        name="search_codebase",
        description=(
            "Search the codebase mirror using grep. "
            "Returns file paths and matching lines. "
            "Use file_pattern to narrow to specific extensions, e.g. '*.py'."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search string or regex"},
                "path": {
                    "type": "string",
                    "description": "Sub-path within the mirror to search (default: repo root)",
                    "default": ".",
                },
                "file_pattern": {
                    "type": "string",
                    "description": "Glob pattern to filter files, e.g. '*.py' (default: all files)",
                    "default": "*",
                },
            },
            "required": ["query"],
        },
        fn=search_codebase,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Search the codebase mirror")
    parser.add_argument("query")
    parser.add_argument("--path", default=".")
    parser.add_argument("--pattern", default="*")
    args = parser.parse_args()
    print(search_codebase(args.query, args.path, args.pattern))
