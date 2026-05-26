from pathlib import Path

INSTRUCTIONS_PATH = Path(__file__).parent.parent / "instructions.md"


def load_instructions() -> str:
    try:
        return INSTRUCTIONS_PATH.read_text()
    except FileNotFoundError:
        return "You are a helpful internal engineering assistant."
