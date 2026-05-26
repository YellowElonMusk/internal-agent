import logging
import anthropic
from .instructions import load_instructions
from tools.registry import get_tool_definitions, execute_tool, init as init_tools

logger = logging.getLogger(__name__)

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def run_claude(prompt: str) -> str:
    init_tools()
    instructions = load_instructions()
    tool_defs = get_tool_definitions()

    messages: list[dict] = [{"role": "user", "content": prompt}]

    # Cache the system prompt (instructions.md) to avoid re-tokenising every turn.
    system = [{"type": "text", "text": instructions, "cache_control": {"type": "ephemeral"}}]

    client = _get_client()

    for _ in range(20):  # hard cap on agentic turns
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=8096,
            system=system,
            tools=tool_defs or anthropic.NOT_GIVEN,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            parts = [b.text for b in response.content if hasattr(b, "text")]
            return "\n".join(parts)

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            results = []
            for block in response.content:
                if block.type == "tool_use":
                    logger.info("Tool call: %s(%s)", block.name, block.input)
                    output = execute_tool(block.name, block.input)
                    results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": str(output),
                        }
                    )
            messages.append({"role": "user", "content": results})
            continue

        break  # unexpected stop_reason

    return "(agent reached turn limit without a final answer)"
