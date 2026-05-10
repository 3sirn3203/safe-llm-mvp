"""Generate a shareable side-by-side comparison site from latest run outputs."""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Iterable

from config import INPUT_EXAMPLE_PATH, OUTPUTS_DIR


EXTERNAL_SOURCE_TYPES = {"LAW", "GUIDELINE", "ACCIDENT_CASE"}


def _latest_run_dir(prefix: str) -> Path:
    candidates = sorted(
        [p for p in OUTPUTS_DIR.iterdir() if p.is_dir() and p.name.startswith(prefix)],
        key=lambda p: p.name,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"No run directory found for prefix: {prefix}")
    return candidates[0]


def _require_file(path: Path) -> Path:
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Required file not found: {path}")
    return path


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _strip_local_path_meta(report_path: Path) -> None:
    html = report_path.read_text(encoding="utf-8")
    html = re.sub(
        (
            r"<div class='meta-grid'>\s*"
            r"<div><div class='meta-key'>JSON</div><div class='meta-value'>.*?</div></div>\s*"
            r"<div><div class='meta-key'>RAW</div><div class='meta-value'>.*?</div></div>\s*"
            r"<div><div class='meta-key'>INPUT PROMPT</div><div class='meta-value'>.*?</div></div>\s*"
            r"</div>"
        ),
        "",
        html,
        flags=re.DOTALL,
    )
    report_path.write_text(html, encoding="utf-8")


def _as_list(value: object) -> list:
    return value if isinstance(value, list) else []


def _text(value: object, fallback: str = "-") -> str:
    if value is None:
        return fallback
    if isinstance(value, list):
        value = ", ".join(str(item) for item in value if item)
    value = str(value).strip()
    return value or fallback


def _source_label(source_type: str) -> str:
    return {
        "LAW": "법령",
        "GUIDELINE": "가이드",
        "ACCIDENT_CASE": "사고사례",
        "INPUT_OBSERVATION": "현장 관찰",
    }.get(source_type, source_type)


def _source_class(source_type: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", source_type.lower()).strip("_") or "source"


def _contains_external_evidence(items: Iterable[dict]) -> bool:
    for item in items:
        for evidence in _as_list(item.get("evidence_basis")):
            if isinstance(evidence, dict) and _text(evidence.get("source_type")) in EXTERNAL_SOURCE_TYPES:
                return True
    return False


def _field_html(label: str, value: object) -> str:
    if isinstance(value, list):
        values = [escape(_text(item)) for item in value if _text(item, "")]
        if not values:
            return ""
        content = "".join(f"<li>{item}</li>" for item in values)
        return f"<div class=\"field\"><span>{escape(label)}</span><ul>{content}</ul></div>"

    text = _text(value, "")
    if not text:
        return ""
    return f"<div class=\"field\"><span>{escape(label)}</span><p>{escape(text)}</p></div>"


def _evidence_html(item: dict) -> str:
    evidence_items = [e for e in _as_list(item.get("evidence_basis")) if isinstance(e, dict)]
    if not evidence_items:
        return '<div class="evidence empty">근거 없음</div>'

    chips = []
    seen_source_types: set[str] = set()
    grouped_details: dict[tuple[str, str], list[dict]] = {}
    for evidence in evidence_items:
        source_type = _text(evidence.get("source_type"))
        source_name = _text(evidence.get("source_name"), "")
        if source_type not in seen_source_types:
            seen_source_types.add(source_type)
            chips.append(
                f'<span class="chip chip-{escape(_source_class(source_type), quote=True)}">'
                f"{escape(_source_label(source_type))}</span>"
            )
        grouped_details.setdefault((source_type, source_name), []).append(evidence)

    details = []
    for (_source_type, source_name), group in grouped_details.items():
        detail_parts = []
        if source_name:
            detail_parts.append(f"<strong>{escape(source_name)}</strong>")
        for evidence in group:
            snippet = _text(evidence.get("evidence_snippet"), "")
            why = _text(evidence.get("why_relevant"), "")
            if snippet:
                detail_parts.append(f"<p>{escape(snippet)}</p>")
            if why:
                detail_parts.append(f"<small>{escape(why)}</small>")
        if detail_parts:
            details.append(f"<li>{''.join(detail_parts)}</li>")

    return (
        '<div class="evidence">'
        f'<div class="chips">{"".join(chips)}</div>'
        f'<ul class="evidence-list">{"".join(details)}</ul>'
        "</div>"
    )


def _card_html(label: str, raw_items: list[dict], fields: list[tuple[str, str]]) -> str:
    items = [item for item in raw_items if isinstance(item, dict)]
    modifier = "has-db" if label == "RAG + DB" and _contains_external_evidence(items) else ""
    if not items:
        return (
            f'<article class="answer-card {modifier} empty">'
            f"<header>{escape(label)}</header>"
            '<div class="empty-state">해당 항목 없음</div>'
            "</article>"
        )

    blocks = []
    for item in items:
        field_html = "".join(_field_html(field_label, item.get(key)) for field_label, key in fields)
        blocks.append(f'<div class="item-block">{field_html}{_evidence_html(item)}</div>')

    return (
        f'<article class="answer-card {modifier}">'
        f"<header>{escape(label)}</header>"
        f'{"".join(blocks)}'
        "</article>"
    )


def _basis_card_html(label: str, raw_items: list[dict]) -> str:
    items = [item for item in raw_items if isinstance(item, dict)]
    modifier = "has-db" if label == "RAG + DB" and any(
        _text(item.get("source_type")) in EXTERNAL_SOURCE_TYPES for item in items
    ) else ""
    if not items:
        return (
            f'<article class="answer-card {modifier} empty">'
            f"<header>{escape(label)}</header>"
            '<div class="empty-state">해당 항목 없음</div>'
            "</article>"
        )

    blocks = []
    for item in items:
        source_type = _text(item.get("source_type"))
        chip = (
            f'<span class="chip chip-{escape(_source_class(source_type), quote=True)}">'
            f"{escape(_source_label(source_type))}</span>"
        )
        blocks.append(
            '<div class="item-block">'
            f'<div class="chips">{chip}</div>'
            f'{_field_html("출처", item.get("source_name"))}'
            f'{_field_html("관련성", item.get("relevance"))}'
            "</div>"
        )

    return (
        f'<article class="answer-card {modifier}">'
        f"<header>{escape(label)}</header>"
        f'{"".join(blocks)}'
        "</article>"
    )


def _missing_card_html(label: str, raw_items: list[dict]) -> str:
    fields = [("누락 정보", "missing_field"), ("필요한 이유", "why_needed")]
    return _card_html(label, raw_items, fields)


def _row_html(title: str, baseline_html: str, context_html: str) -> str:
    return (
        '<article class="compare-row">'
        f'<h3>{escape(title)}</h3>'
        '<div class="answer-grid">'
        f"{baseline_html}"
        f"{context_html}"
        "</div>"
        "</article>"
    )


def _pair_by_index(baseline_items: list, context_items: list) -> list[tuple[list[dict], list[dict]]]:
    max_len = max(len(baseline_items), len(context_items))
    rows = []
    for index in range(max_len):
        baseline = [baseline_items[index]] if index < len(baseline_items) else []
        context = [context_items[index]] if index < len(context_items) else []
        rows.append((baseline, context))
    return rows


def _matches_keywords(item: dict, keywords: list[str]) -> bool:
    haystack = " ".join(_text(value, "") for value in item.values() if not isinstance(value, (list, dict)))
    return any(keyword in haystack for keyword in keywords)


def _topic_rows(
    baseline_items: list[dict],
    context_items: list[dict],
    topics: list[tuple[str, list[str]]],
    title_key: str,
    include_unmatched: bool = True,
) -> list[tuple[str, list[dict], list[dict]]]:
    used_baseline: set[int] = set()
    used_context: set[int] = set()
    rows: list[tuple[str, list[dict], list[dict]]] = []

    for title, keywords in topics:
        baseline_matches = [
            item
            for index, item in enumerate(baseline_items)
            if index not in used_baseline and _matches_keywords(item, keywords)
        ]
        context_matches = [
            item
            for index, item in enumerate(context_items)
            if index not in used_context and _matches_keywords(item, keywords)
        ]
        if baseline_matches or context_matches:
            used_baseline.update(index for index, item in enumerate(baseline_items) if item in baseline_matches)
            used_context.update(index for index, item in enumerate(context_items) if item in context_matches)
            rows.append((title, baseline_matches, context_matches))

    if include_unmatched:
        for index, item in enumerate(baseline_items):
            if index not in used_baseline:
                rows.append((_text(item.get(title_key)), [item], []))
        for index, item in enumerate(context_items):
            if index not in used_context:
                rows.append((_text(item.get(title_key)), [], [item]))

    return rows


def _risk_topic_rows(baseline_payload: dict, context_payload: dict) -> list[tuple[str, list[dict], list[dict]]]:
    baseline_risks = [item for item in _as_list(baseline_payload.get("priority_risks")) if isinstance(item, dict)]
    context_risks = [item for item in _as_list(context_payload.get("priority_risks")) if isinstance(item, dict)]
    topics = [
        ("화재", ["화재", "폭발", "불티", "가연"]),
        ("넘어짐 / 깔림", ["넘어짐", "전도", "깔림", "충돌", "통로"]),
        ("끼임 / 베임", ["끼임", "절단", "베임", "찔림", "가동부", "회전부"]),
    ]
    return _topic_rows(baseline_risks, context_risks, topics, "risk_type", include_unmatched=False)


def _priority_risk_section(baseline_payload: dict, context_payload: dict) -> str:
    fields = [
        ("위험", "risk_type"),
        ("위험원", "hazard_source"),
        ("공정", "affected_process"),
        ("중요성", "why_it_matters"),
        ("위험 수준", "severity_level"),
    ]
    rows = [
        _row_html(
            title,
            _card_html("Baseline", baseline_items, fields),
            _card_html("RAG + DB", context_items, fields),
        )
        for title, baseline_items, context_items in _risk_topic_rows(baseline_payload, context_payload)
    ]
    return _section_html("risks", "우선 위험요인", "".join(rows))


def _risk_assessment_section(baseline_payload: dict, context_payload: dict) -> str:
    fields = [
        ("작업", "task"),
        ("유해위험요인", "hazard"),
        ("가능 사고", "possible_accident"),
        ("현재 통제", "current_controls"),
        ("통제 공백", "control_gaps"),
        ("권장 통제", "recommended_controls"),
        ("위험 수준", "risk_level_estimate"),
    ]
    baseline_items = _as_list(baseline_payload.get("risk_assessment_draft"))
    context_items = _as_list(context_payload.get("risk_assessment_draft"))
    rows = []
    for index, (baseline, context) in enumerate(_pair_by_index(baseline_items, context_items), start=1):
        title = _text((context or baseline)[0].get("task"), f"항목 {index}") if context or baseline else f"항목 {index}"
        rows.append(
            _row_html(
                title,
                _card_html("Baseline", baseline, fields),
                _card_html("RAG + DB", context, fields),
            )
        )
    return _section_html("assessment", "위험성평가 초안", "".join(rows))


def _all_actions(payload: dict) -> list[dict]:
    phases = [
        ("immediate_actions", "즉시"),
        ("short_term_actions", "단기"),
        ("mid_term_actions", "중기"),
    ]
    actions: list[dict] = []
    for key, phase in phases:
        for item in _as_list(payload.get(key)):
            if isinstance(item, dict):
                action = dict(item)
                action["_phase"] = phase
                actions.append(action)
    return actions


def _is_kept_action_candidate(action: dict) -> bool:
    text = " ".join(_text(value, "") for value in action.values() if not isinstance(value, (list, dict)))
    excluded_keywords = (
        "소화기",
        "분전반",
        "청력보호구",
        "귀마개",
        "MSDS",
        "물질안전보건자료",
        "단독 작업",
        "비상 연락",
        "스마트폰",
    )
    return not any(keyword in text for keyword in excluded_keywords)


def _actions_section(baseline_payload: dict, context_payload: dict) -> str:
    fields = [
        ("구분", "_phase"),
        ("조치", "action"),
        ("이유", "reason"),
        ("관련 위험", "related_risk"),
        ("담당", "owner"),
        ("시점", "timeline"),
    ]
    topics = [
        ("용접 화재 예방", ["가연", "방화포", "불티"]),
        ("통로 / 적치 정리", ["통로", "적치", "보행", "구획", "바닥", "자재"]),
        ("보호구 / TBM", ["필수 보호구", "TBM", "안전점검회의", "상호 확인"]),
        ("기계 방호 / LOTO", ["방호", "LOTO", "잠금", "표지", "기계", "그라인더", "절단기", "덮개"]),
        ("분진 / 국소배기", ["국소배기", "집진", "분진", "흄", "호흡기"]),
        ("문서화 / 위험성평가", ["위험성평가", "문서", "기록", "보존"]),
    ]
    baseline_actions = [action for action in _all_actions(baseline_payload) if _is_kept_action_candidate(action)]
    context_actions = [action for action in _all_actions(context_payload) if _is_kept_action_candidate(action)]
    rows = [
        _row_html(
            title,
            _card_html("Baseline", baseline_items, fields),
            _card_html("RAG + DB", context_items, fields),
        )
        for title, baseline_items, context_items in _topic_rows(
            baseline_actions,
            context_actions,
            topics,
            "related_risk",
            include_unmatched=False,
        )
    ]
    return _section_html("actions", "조치", "".join(rows))


def _basis_section(baseline_payload: dict, context_payload: dict) -> str:
    baseline_items = _as_list(baseline_payload.get("legal_and_guideline_basis"))
    context_items = _as_list(context_payload.get("legal_and_guideline_basis"))
    rows = []
    for index, (baseline, context) in enumerate(_pair_by_index(baseline_items, context_items), start=1):
        title = _text((context or baseline)[0].get("source_name"), f"근거 {index}") if context or baseline else f"근거 {index}"
        rows.append(_row_html(title, _basis_card_html("Baseline", baseline), _basis_card_html("RAG + DB", context)))
    return _section_html("basis", "근거", "".join(rows))


def _missing_section(baseline_payload: dict, context_payload: dict) -> str:
    baseline_items = _as_list(baseline_payload.get("missing_information"))
    context_items = _as_list(context_payload.get("missing_information"))
    rows = []
    for index, (baseline, context) in enumerate(_pair_by_index(baseline_items, context_items), start=1):
        title = _text((context or baseline)[0].get("missing_field"), f"누락 정보 {index}") if context or baseline else f"누락 정보 {index}"
        rows.append(_row_html(title, _missing_card_html("Baseline", baseline), _missing_card_html("RAG + DB", context)))
    return _section_html("missing", "누락 정보", "".join(rows))


def _section_html(section_id: str, title: str, body: str) -> str:
    return f"""
    <section class="compare-section" id="{escape(section_id, quote=True)}">
      <h2>{escape(title)}</h2>
      {body}
    </section>
    """


def _common_input_text(input_payload: dict) -> str:
    profile = input_payload.get("business_profile", {})
    processes = input_payload.get("work_processes", {})
    request = input_payload.get("user_request", {})

    business_name = _text(profile.get("business_name"), "사업장")
    industry = _text(profile.get("industry"), "")
    worker_count = _text(profile.get("number_of_workers"), "")
    process_list = _as_list(processes.get("main_processes"))
    goal = _text(request.get("goal"))
    requested_outputs = _as_list(request.get("requested_outputs"))

    subject_parts = [business_name]
    if industry:
        subject_parts.append(industry)
    if worker_count:
        subject_parts.append(f"{worker_count}명")

    process_text = ", ".join(_text(item) for item in process_list)
    output_text = ", ".join(_text(item) for item in requested_outputs)
    return (
        f"{' / '.join(subject_parts)}의 현장 정보와 관찰 결과를 바탕으로 "
        f"{goal}. 주요 공정은 {process_text}이며, "
        f"요청 산출물은 {output_text}입니다."
    )


def _common_input_html(input_payload: dict) -> str:
    return (
        '<section class="common-input" aria-label="공통 입력">'
        "<span>공통 입력</span>"
        f"<p>{escape(_common_input_text(input_payload))}</p>"
        "</section>"
    )


def _write_index_html(
    index_path: Path,
    baseline_run: str,
    context_run: str,
    generated_at_utc: str,
    baseline_payload: dict,
    context_payload: dict,
    input_payload: dict,
) -> None:
    del baseline_run, context_run, generated_at_utc
    sections = "\n".join(
        [
            _priority_risk_section(baseline_payload, context_payload),
            _risk_assessment_section(baseline_payload, context_payload),
            _actions_section(baseline_payload, context_payload),
        ]
    )
    html = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Baseline vs RAG + DB</title>
  <style>
    :root {{
      --ink: #17212b;
      --muted: #5f6b76;
      --line: #dbe2e8;
      --soft: #f5f7f9;
      --baseline: #f1f3f5;
      --baseline-line: #dde2e7;
      --rag: #e9f7f5;
      --rag-line: #a8d9d4;
      --accent: #087d83;
      --accent-dark: #07595f;
      --shadow: 0 10px 24px rgba(23, 33, 43, 0.07);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      color: var(--ink);
      background: #fff;
      font-family: "Pretendard", "SUIT", "Noto Sans KR", Arial, sans-serif;
    }}
    .wrap {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto;
    }}
    .top {{
      position: sticky;
      top: 0;
      z-index: 10;
      border-bottom: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.94);
      backdrop-filter: blur(14px);
    }}
    .top-inner {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 20px;
      align-items: center;
      padding: 16px 0;
    }}
    h1 {{
      margin: 0;
      font-size: clamp(1.25rem, 2vw, 1.8rem);
      line-height: 1.2;
      letter-spacing: 0;
    }}
    nav {{
      display: flex;
      flex-wrap: wrap;
      justify-content: flex-end;
      gap: 6px;
    }}
    nav a {{
      padding: 8px 10px;
      border: 1px solid var(--line);
      border-radius: 7px;
      color: var(--ink);
      text-decoration: none;
      font-size: 13px;
      font-weight: 700;
      background: #fff;
    }}
    main {{
      padding: 24px 0 56px;
    }}
    .common-input {{
      margin-bottom: 22px;
      padding: 16px 18px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--soft);
    }}
    .common-input span {{
      display: block;
      margin-bottom: 8px;
      color: var(--muted);
      font-size: 12px;
      font-weight: 900;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }}
    .common-input p {{
      margin: 0;
      font-size: 1rem;
      line-height: 1.6;
      font-weight: 650;
    }}
    .compare-section {{
      scroll-margin-top: 92px;
      padding: 26px 0 18px;
      border-top: 1px solid var(--line);
    }}
    .compare-section:first-of-type {{
      border-top: 0;
      padding-top: 0;
    }}
    h2 {{
      margin: 0 0 14px;
      font-size: clamp(1.18rem, 1.7vw, 1.5rem);
      letter-spacing: 0;
    }}
    .subsection > h3 {{
      margin: 22px 0 10px;
      color: var(--muted);
      font-size: 0.95rem;
      font-weight: 900;
    }}
    .compare-row {{
      display: grid;
      grid-template-columns: 220px minmax(0, 1fr);
      gap: 14px;
      align-items: stretch;
      padding: 14px 0;
      border-top: 1px solid #edf1f4;
    }}
    .compare-row:first-of-type {{
      border-top: 0;
    }}
    .compare-row > h3 {{
      margin: 0;
      padding-top: 8px;
      font-size: 1rem;
      line-height: 1.45;
      letter-spacing: 0;
    }}
    .answer-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }}
    .answer-card {{
      min-width: 0;
      padding: 14px;
      border: 1px solid var(--baseline-line);
      border-radius: 8px;
      background: var(--baseline);
      box-shadow: var(--shadow);
    }}
    .answer-card.has-db {{
      border-color: var(--rag-line);
      background: var(--rag);
    }}
    .answer-card > header {{
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      margin-bottom: 14px;
      padding: 6px 10px;
      border: 1px solid var(--baseline-line);
      border-radius: 999px;
      color: #34424e;
      background: #fff;
      font-size: 13px;
      font-weight: 1000;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }}
    .answer-card.has-db > header {{
      border-color: var(--rag-line);
      color: var(--accent-dark);
      background: #d9f2ef;
    }}
    .item-block {{
      padding-top: 12px;
      border-top: 1px solid rgba(23, 33, 43, 0.10);
    }}
    .item-block:first-of-type {{
      padding-top: 0;
      border-top: 0;
    }}
    .item-block + .item-block {{
      margin-top: 14px;
    }}
    .field {{
      margin-top: 10px;
    }}
    .field:first-child {{
      margin-top: 0;
    }}
    .field span {{
      display: block;
      margin-bottom: 4px;
      color: var(--muted);
      font-size: 12px;
      font-weight: 900;
    }}
    .field p {{
      margin: 0;
      font-size: 0.95rem;
      line-height: 1.58;
    }}
    .field ul {{
      margin: 0;
      padding-left: 18px;
    }}
    .field li {{
      margin: 4px 0;
      line-height: 1.5;
    }}
    .evidence {{
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px dashed rgba(23, 33, 43, 0.18);
    }}
    .evidence.empty,
    .empty-state {{
      color: var(--muted);
      font-size: 0.92rem;
    }}
    .chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .chip {{
      display: inline-flex;
      align-items: center;
      min-height: 24px;
      padding: 4px 8px;
      border-radius: 999px;
      background: #e3e8ed;
      color: #46545f;
      font-size: 12px;
      font-weight: 900;
      white-space: nowrap;
    }}
    .chip-law {{ background: #e5f0ff; color: #185191; }}
    .chip-guideline {{ background: #e4f6ed; color: #11613d; }}
    .chip-accident_case {{ background: #fff0df; color: #8f4a13; }}
    .chip-input_observation {{ background: #e8ecef; color: #4f5d68; }}
    .evidence-list {{
      margin: 9px 0 0;
      padding-left: 18px;
    }}
    .evidence-list li {{
      margin: 8px 0;
      line-height: 1.45;
    }}
    .evidence-list strong {{
      display: block;
      font-size: 0.88rem;
    }}
    .evidence-list p {{
      margin: 3px 0 0;
      font-size: 0.9rem;
    }}
    .evidence-list small {{
      display: block;
      margin-top: 3px;
      color: var(--muted);
      font-size: 0.82rem;
      line-height: 1.45;
    }}
    .links {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      padding-top: 24px;
      border-top: 1px solid var(--line);
    }}
    .links a {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 40px;
      padding: 0 14px;
      border: 1px solid var(--line);
      border-radius: 8px;
      color: var(--ink);
      text-decoration: none;
      font-weight: 800;
      background: #fff;
    }}
    .links a.primary {{
      color: #fff;
      border-color: var(--accent-dark);
      background: var(--accent);
    }}
    @media (max-width: 980px) {{
      .top-inner,
      .compare-row,
      .answer-grid {{
        grid-template-columns: 1fr;
      }}
      nav {{
        justify-content: flex-start;
      }}
      .compare-row > h3 {{
        padding-top: 0;
      }}
    }}
    @media (max-width: 640px) {{
      .wrap {{
        width: min(100% - 24px, 1180px);
      }}
      .top {{
        position: static;
      }}
      nav a,
      .links a {{
        flex: 1 1 auto;
      }}
      main {{
        padding-top: 16px;
      }}
    }}
  </style>
</head>
<body>
  <header class="top">
    <div class="wrap top-inner">
      <div>
        <h1>Baseline vs RAG + DB 답변 비교</h1>
      </div>
      <nav aria-label="비교 섹션">
        <a href="#risks">위험요인</a>
        <a href="#assessment">위험성평가</a>
        <a href="#actions">조치</a>
      </nav>
    </div>
  </header>

  <main class="wrap">
    {_common_input_html(input_payload)}

    {sections}

    <div class="links">
      <a href="./baseline_report.html" target="_blank" rel="noopener">Baseline 원문</a>
      <a class="primary" href="./context_report.html" target="_blank" rel="noopener">RAG + DB 원문</a>
      <a href="./baseline_result.json" target="_blank" rel="noopener">Baseline JSON</a>
      <a href="./context_result.json" target="_blank" rel="noopener">RAG + DB JSON</a>
    </div>
  </main>
</body>
</html>
"""
    index_path.write_text(html, encoding="utf-8")


def generate_presentation_site() -> Path:
    baseline_dir = _latest_run_dir("baseline_")
    context_dir = _latest_run_dir("context_injected_")

    baseline_report = _require_file(baseline_dir / "report.html")
    baseline_json = _require_file(baseline_dir / "result.json")
    context_report = _require_file(context_dir / "report.html")
    context_json = _require_file(context_dir / "result.json")
    baseline_payload = _load_json(baseline_json)
    context_payload = _load_json(context_json)
    input_payload = _load_json(INPUT_EXAMPLE_PATH)

    presentation_dir = OUTPUTS_DIR / "presentation"
    presentation_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(baseline_report, presentation_dir / "baseline_report.html")
    shutil.copy2(baseline_json, presentation_dir / "baseline_result.json")
    shutil.copy2(context_report, presentation_dir / "context_report.html")
    shutil.copy2(context_json, presentation_dir / "context_result.json")
    _strip_local_path_meta(presentation_dir / "baseline_report.html")
    _strip_local_path_meta(presentation_dir / "context_report.html")

    generated_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    _write_index_html(
        index_path=presentation_dir / "index.html",
        baseline_run=baseline_dir.name,
        context_run=context_dir.name,
        generated_at_utc=generated_at_utc,
        baseline_payload=baseline_payload,
        context_payload=context_payload,
        input_payload=input_payload,
    )
    return presentation_dir


def main() -> int:
    try:
        presentation_dir = generate_presentation_site()
    except Exception as exc:
        print(f"[ERROR] failed to generate presentation site: {exc}")
        return 1

    print(f"[OK] presentation site generated: {presentation_dir}")
    print(f"[OK] open file: {presentation_dir / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
