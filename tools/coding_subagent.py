"""Coding subagent: uses Claude to write a new tool and save it to tools/custom/."""
import re
import logging
import anthropic
from pathlib import Path

logger = logging.getLogger(__name__)
CUSTOM_DIR = Path(__file__).parent / "custom"

_SYSTEM = """\
You are a coding subagent. Your only job is to write a single Python tool file.

The file must:
1. Implement the requested functionality as a function.
2. Include a `register_tool()` function that calls `tools.registry.register(...)`.
3. Include a `if __name__ == "__main__":` block using argparse so it's also a CLI.
4. Have no external dependencies beyond the Python standard library unless absolutely necessary.
5. Be completely self-contained and safe to run.

Output ONLY the raw Python source code — no markdown fences, no commentary.
"""


def write_tool(name: str, description: str, requirements: str) -> str:
    """Ask Claude to write a new tool and save it to tools/custom/<name>.py."""
    if not re.match(r"^[a-z][a-z0-9_]*$", name):
        return "Tool name must be lowercase snake_case (e.g. 'my_tool')."

    dest = CUSTOM_DIR / f"{name}.py"
    if dest.exists():
        return f"Tool '{name}' already exists at {dest}. Delete it first to regenerate."

    client = anthropic.Anthropic()

    prompt = f"""\
Tool name: {name}
Description: {description}
Requirements / behaviour:
{requirements}
"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system=_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )

    code = response.content[0].text.strip()

    # Strip accidental markdown fences if the model added them.
    code = re.sub(r"^```python\n?", "", code)
    code = re.sub(r"\n?```$", "", code)

    CUSTOM_DIR.mkdir(parents=True, exist_ok=True)
    dest.write_text(code)
    logger.info("Wrote new tool to %s", dest)

    # Immediately load it so the agent can use it in this session.
    try:
        import importlib

        mod = importlib.import_module(f"tools.custom.{name}")
        if hasattr(mod, "register_tool"):
            mod.register_tool()
    except Exception as e:
        logger.warning("Tool written but failed to load: %s", e)
        return f"Tool written to {dest} but failed to auto-load: {e}"

    return (
        f"New tool `{name}` written to `{dest}` and registered for this session.\n"
        f"Description: {description}"
    )


def register_tool() -> None:
    from tools.registry import register

    register(
        name="write_tool",
        description=(
            "Write a brand-new Python tool and register it immediately. "
            "Use this when you need a capability that doesn't exist yet. "
            "The tool is saved to tools/custom/ and available for the rest of the session."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Snake_case name for the tool, e.g. 'fetch_pr_status'",
                },
                "description": {
                    "type": "string",
                    "description": "One-sentence description of what the tool does",
                },
                "requirements": {
                    "type": "string",
                    "description": "Detailed description of the tool's behaviour and expected inputs/outputs",
                },
            },
            "required": ["name", "description", "requirements"],
        },
        fn=write_tool,
    )
