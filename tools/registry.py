import importlib
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_tools: dict[str, dict] = {}
_initialised = False


def register(name: str, description: str, input_schema: dict, fn) -> None:
    _tools[name] = {"description": description, "input_schema": input_schema, "fn": fn}
    logger.debug("Registered tool: %s", name)


def get_tool_definitions() -> list[dict]:
    return [
        {"name": n, "description": t["description"], "input_schema": t["input_schema"]}
        for n, t in _tools.items()
    ]


def execute_tool(name: str, inputs: dict) -> str:
    if name not in _tools:
        return f"Unknown tool: {name}. Call list_tools to see what's available."
    try:
        return _tools[name]["fn"](**inputs)
    except Exception as e:
        logger.exception("Tool %s raised an exception", name)
        return f"Tool error: {e}"


def init() -> None:
    global _initialised
    if _initialised:
        return
    _initialised = True

    for module_name in (
        "tools.builtin.search_codebase",
        "tools.builtin.query_db",
        "tools.builtin.list_tools",
        "tools.coding_subagent",
    ):
        try:
            mod = importlib.import_module(module_name)
            mod.register_tool()
        except Exception:
            logger.exception("Failed to load built-in tool module: %s", module_name)

    _load_custom_tools()


def _load_custom_tools() -> None:
    custom_dir = Path(__file__).parent / "custom"
    for path in sorted(custom_dir.glob("*.py")):
        if path.stem.startswith("_"):
            continue
        module_name = f"tools.custom.{path.stem}"
        try:
            mod = importlib.import_module(module_name)
            if hasattr(mod, "register_tool"):
                mod.register_tool()
                logger.info("Loaded custom tool: %s", path.stem)
        except Exception:
            logger.exception("Failed to load custom tool: %s", path.stem)
