"""Minimal output-schema validation helpers."""

from __future__ import annotations

from typing import Any, Dict, List


JsonDict = Dict[str, Any]


def required_top_level_keys(schema: JsonDict) -> List[str]:
    required = schema.get("required", [])
    if not isinstance(required, list):
        return []
    return [str(item) for item in required]


def validate_required_top_level(output_json: JsonDict, schema: JsonDict) -> List[str]:
    missing: List[str] = []
    for key in required_top_level_keys(schema):
        if key not in output_json:
            missing.append(key)
    return missing
