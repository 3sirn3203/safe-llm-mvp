"""Prompt builders for baseline and context-injected runs."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

from config import BASELINE_PROMPT_PATH, CONTEXT_PROMPT_PATH, SYSTEM_PROMPT_PATH


JsonDict = Dict[str, Any]


@dataclass(frozen=True)
class PromptBundle:
    system_prompt: str
    user_prompt: str


def render_final_input_prompt(bundle: PromptBundle) -> str:
    """Render the final model input view (system + user prompt)."""
    return (
        "[SYSTEM_PROMPT]\n"
        f"{bundle.system_prompt}\n\n"
        "[USER_PROMPT]\n"
        f"{bundle.user_prompt}\n"
    )


def _read_text(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    if not path.is_file():
        raise RuntimeError(f"Prompt path is not a file: {path}")
    return path.read_text(encoding="utf-8").strip()


def serialize_json(data: JsonDict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _keywords_as_text(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    if value is None:
        return ""
    return str(value)


def _serialize_docs(docs: List[JsonDict], section: str) -> List[str]:
    lines: List[str] = []
    for doc in docs:
        lines.append(f"[{section}]")
        lines.append(f"- title: {doc.get('title', '')}")
        lines.append(f"- source_name: {doc.get('source_name', '')}")
        lines.append(f"- summary: {doc.get('summary', '')}")
        lines.append(f"- keywords: {_keywords_as_text(doc.get('keywords', []))}")

        if section == "ACCIDENT_CASE":
            hazard = doc.get("hazard_type", "")
            causal_object = doc.get("causal_object", "")
            cause_text = ", ".join(
                part for part in [f"hazard_type={hazard}", f"causal_object={causal_object}"] if part
            )
            if cause_text:
                lines.append(f"- cause: {cause_text}")

            prevention = doc.get("prevention_implications", [])
            if isinstance(prevention, list):
                prevention = [str(item).strip() for item in prevention if str(item).strip()]
                lines.append(f"- prevention: {'; '.join(prevention[:3])}")
            elif prevention:
                lines.append(f"- prevention: {prevention}")

        lines.append("")
    return lines


def serialize_kb_context(kb_data: JsonDict) -> str:
    laws = kb_data.get("laws", {}).get("documents", [])
    guidelines = kb_data.get("guidelines", {}).get("documents", [])
    accident_cases = kb_data.get("accident_cases", {}).get("documents", [])

    if not isinstance(laws, list) or not isinstance(guidelines, list) or not isinstance(
        accident_cases, list
    ):
        raise RuntimeError("Invalid KB payload format. Expected 'documents' list in each KB file.")

    lines: List[str] = []
    lines.extend(_serialize_docs(laws, "LAW"))
    lines.extend(_serialize_docs(guidelines, "GUIDELINE"))
    lines.extend(_serialize_docs(accident_cases, "ACCIDENT_CASE"))
    return "\n".join(lines).strip()


def _render_template(template: str, replacements: Dict[str, str]) -> str:
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace(key, value)
    return rendered


def load_system_prompt(path: Path = SYSTEM_PROMPT_PATH) -> str:
    return _read_text(path)


def build_baseline_prompt(
    input_data: JsonDict,
    output_schema: JsonDict,
    system_prompt_path: Path = SYSTEM_PROMPT_PATH,
    baseline_prompt_path: Path = BASELINE_PROMPT_PATH,
) -> PromptBundle:
    system_prompt = _read_text(system_prompt_path)
    baseline_template = _read_text(baseline_prompt_path)

    user_prompt = _render_template(
        baseline_template,
        {
            "{{INPUT_JSON}}": serialize_json(input_data),
            "{{OUTPUT_SCHEMA}}": serialize_json(output_schema),
        },
    )
    return PromptBundle(system_prompt=system_prompt, user_prompt=user_prompt)


def build_context_prompt(
    input_data: JsonDict,
    kb_data: JsonDict,
    output_schema: JsonDict,
    system_prompt_path: Path = SYSTEM_PROMPT_PATH,
    context_prompt_path: Path = CONTEXT_PROMPT_PATH,
) -> PromptBundle:
    system_prompt = _read_text(system_prompt_path)
    context_template = _read_text(context_prompt_path)

    user_prompt = _render_template(
        context_template,
        {
            "{{INPUT_JSON}}": serialize_json(input_data),
            "{{KB_CONTEXT}}": serialize_kb_context(kb_data),
            "{{OUTPUT_SCHEMA}}": serialize_json(output_schema),
        },
    )
    return PromptBundle(system_prompt=system_prompt, user_prompt=user_prompt)
