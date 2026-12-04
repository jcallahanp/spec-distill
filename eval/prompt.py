"""The one prompt every model gets (teacher labels, Claude baselines, base and fine-tuned student)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTRACT = (ROOT / "reference" / "prompts" / "extract.md").read_text()
SCHEMA = (ROOT / "reference" / "schema" / "requirements.schema.json").read_text()
SYSTEM = (EXTRACT + "\n\nReturn ONLY one JSON object that validates against this JSON Schema "
          "(no markdown fences, no commentary):\n" + SCHEMA)


def user(transcript: str) -> str:
    return "Transcript (call 1):\n\n" + transcript
