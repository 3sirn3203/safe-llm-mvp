"""Project-wide configuration and path constants."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:  # pragma: no cover - optional at import-time
    def load_dotenv(path: Path, override: bool = False) -> bool:
        if not path.exists() or not path.is_file():
            return False

        loaded = False
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip("'").strip('"')
            if not key:
                continue
            if override or key not in os.environ:
                os.environ[key] = value
            loaded = True
        return loaded


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
INPUT_DIR = DATA_DIR / "input"
KB_DIR = DATA_DIR / "kb"
OUTPUT_SCHEMA_DIR = DATA_DIR / "output"
PROMPTS_DIR = DATA_DIR / "prompts"
OUTPUTS_DIR = ROOT_DIR / "outputs"

INPUT_EXAMPLE_PATH = INPUT_DIR / "input_example.json"
OUTPUT_SCHEMA_PATH = OUTPUT_SCHEMA_DIR / "output_schema.json"
LAWS_PATH = KB_DIR / "laws.json"
GUIDELINES_PATH = KB_DIR / "guidelines.json"
ACCIDENT_CASES_PATH = KB_DIR / "accident_cases.json"

SYSTEM_PROMPT_PATH = PROMPTS_DIR / "system_prompt.txt"
BASELINE_PROMPT_PATH = PROMPTS_DIR / "baseline_prompt.txt"
CONTEXT_PROMPT_PATH = PROMPTS_DIR / "context_prompt.txt"

DEFAULT_GEMINI_MODEL = "gemini-2.5-pro"
DEFAULT_TEMPERATURE = 0.2
DEFAULT_MAX_OUTPUT_TOKENS = 4096

load_dotenv(ROOT_DIR / ".env", override=False)


def _read_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise RuntimeError(f"Invalid {name}: {raw!r}. Expected a float.") from exc


def _read_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"Invalid {name}: {raw!r}. Expected an integer.") from exc


@dataclass(frozen=True)
class GeminiSettings:
    api_key: str
    model: str
    temperature: float
    max_output_tokens: int


def load_gemini_settings() -> GeminiSettings:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY. Set it in .env or environment variables."
        )

    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    temperature = _read_float("GEMINI_TEMPERATURE", DEFAULT_TEMPERATURE)
    max_output_tokens = _read_int(
        "GEMINI_MAX_OUTPUT_TOKENS", DEFAULT_MAX_OUTPUT_TOKENS
    )

    return GeminiSettings(
        api_key=api_key,
        model=model,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
    )
