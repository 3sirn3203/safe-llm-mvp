"""Output persistence utilities."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from config import OUTPUTS_DIR


JsonDict = Dict[str, Any]


@dataclass(frozen=True)
class SaveResult:
    raw_path: Path
    json_path: Path
    json_saved: bool
    parse_error: Optional[str] = None


@dataclass(frozen=True)
class PromptSaveResult:
    prompt_path: Path


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _write_text(path: Path, content: str) -> None:
    _ensure_parent(path)
    path.write_text(content, encoding="utf-8")


def _write_json(path: Path, payload: JsonDict) -> None:
    _ensure_parent(path)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _extract_json_candidate(raw_text: str) -> str:
    stripped = raw_text.strip()
    if stripped.startswith("```"):
        # Common fallback: model wraps JSON in markdown fences.
        stripped = stripped.strip("`")
        if stripped.lower().startswith("json"):
            stripped = stripped[4:].strip()

    if stripped.startswith("{") and stripped.endswith("}"):
        return stripped

    first = stripped.find("{")
    last = stripped.rfind("}")
    if first >= 0 and last > first:
        return stripped[first : last + 1]
    return stripped


def parse_json_response(raw_text: str) -> JsonDict:
    candidate = _extract_json_candidate(raw_text)
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Failed to parse model response as JSON (line {exc.lineno}, col {exc.colno})."
        ) from exc

    if not isinstance(parsed, dict):
        raise RuntimeError("Parsed response JSON root is not an object.")
    return parsed


def default_run_id_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build_run_output_dir(run_type: str, run_id: str) -> Path:
    run_dir = OUTPUTS_DIR / f"{run_type}_{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def cleanup_run_output_dir(run_dir: Path) -> None:
    """Remove a run output directory under outputs/."""
    if not run_dir.exists():
        return

    resolved_run_dir = run_dir.resolve()
    resolved_outputs = OUTPUTS_DIR.resolve()
    if resolved_outputs not in resolved_run_dir.parents:
        raise RuntimeError(f"Refusing to delete non-output directory: {run_dir}")

    shutil.rmtree(resolved_run_dir)


def save_output(
    raw_text: str,
    raw_output_path: Path,
    json_output_path: Path,
) -> SaveResult:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    _write_text(raw_output_path, raw_text)

    try:
        parsed = parse_json_response(raw_text)
        _write_json(json_output_path, parsed)
        return SaveResult(
            raw_path=raw_output_path,
            json_path=json_output_path,
            json_saved=True,
        )
    except Exception as exc:
        return SaveResult(
            raw_path=raw_output_path,
            json_path=json_output_path,
            json_saved=False,
            parse_error=str(exc),
        )


def save_input_prompt(
    prompt_text: str,
    prompt_output_path: Path,
) -> PromptSaveResult:
    """Save final assembled input prompt text."""
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    _write_text(prompt_output_path, prompt_text)

    return PromptSaveResult(
        prompt_path=prompt_output_path,
    )
