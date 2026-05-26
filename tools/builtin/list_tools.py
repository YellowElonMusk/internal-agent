"""List all registered tools."""


def list_tools() -> str:
    from tools.registry import get_tool_definitions

    defs = get_tool_definitions()
    if not defs:
        return "No tools registered."
    lines = []
    for t in defs:
        lines.append(f"**{t['name']}** — {t['description']}")
    return "\n".join(lines)


def register_tool() -> None:
    from tools.registry import register

    register(
        name="list_tools",
        description="List all tools currently available to the agent.",
        input_schema={"type": "object", "properties": {}, "required": []},
        fn=list_tools,
    )


if __name__ == "__main__":
    from tools.registry import init

    init()
    print(list_tools())
