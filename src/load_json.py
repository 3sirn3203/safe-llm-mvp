"""JSON loading utilities for input, schema, and KB files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from config import (
    ACCIDENT_CASES_PATH,
    GUIDELINES_PATH,
    INPUT_EXAMPLE_PATH,
    LAWS_PATH,
    OUTPUT_SCHEMA_PATH,
)


JsonDict = Dict[str, Any]


def load_json(path: Path) -> JsonDict:
    """Load a JSON file and return a dictionary payload."""
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")
    if not path.is_file():
        raise RuntimeError(f"JSON path is not a file: {path}")

    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Failed to parse JSON file: {path} (line {exc.lineno}, col {exc.colno})"
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(f"JSON root must be an object: {path}")
    return data


def load_input_json(path: Path = INPUT_EXAMPLE_PATH) -> JsonDict:
    """Load input payload JSON."""
    return load_json(path)


def load_output_schema(path: Path = OUTPUT_SCHEMA_PATH) -> JsonDict:
    """Load output schema JSON."""
    return load_json(path)


def load_laws(path: Path = LAWS_PATH) -> JsonDict:
    """Load law KB JSON."""
    return load_json(path)


def load_guidelines(path: Path = GUIDELINES_PATH) -> JsonDict:
    """Load guideline KB JSON."""
    return load_json(path)


def load_accident_cases(path: Path = ACCIDENT_CASES_PATH) -> JsonDict:
    """Load accident-case KB JSON."""
    return load_json(path)


def load_all_kb() -> JsonDict:
    """Load all KB files in one payload."""
    return {
        "laws": load_laws(),
        "guidelines": load_guidelines(),
        "accident_cases": load_accident_cases(),
    }
