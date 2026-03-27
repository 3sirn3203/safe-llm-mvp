"""Render JSON outputs into a report-style HTML page."""

from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


JsonDict = Dict[str, Any]


def _esc(value: Any) -> str:
    return html.escape(str(value))


def _list_items(items: List[Any]) -> str:
    if not items:
        return '<li class="muted">없음</li>'
    return "".join(f"<li>{_esc(item)}</li>" for item in items)


def _render_evidence_basis(items: List[Any]) -> str:
    if not items:
        return '<p class="muted">근거 없음</p>'

    cards: List[str] = []
    for item in items:
        if not isinstance(item, dict):
            cards.append(
                "<article class='evidence-card'>"
                f"<div class='evidence-snippet'>{_esc(item)}</div>"
                "</article>"
            )
            continue

        source_type = item.get("source_type", "")
        source_id = item.get("source_id", "")
        source_name = item.get("source_name", "")
        evidence_snippet = item.get("evidence_snippet", "")
        why_relevant = item.get("why_relevant", "")

        cards.append(
            "<article class='evidence-card'>"
            "<div class='evidence-head'>"
            f"<span class='pill pill-type'>{_esc(source_type)}</span>"
            f"<span class='pill pill-id'>{_esc(source_id)}</span>"
            "</div>"
            f"<div class='evidence-source'>{_esc(source_name)}</div>"
            f"<div class='evidence-snippet'><strong>근거 발췌:</strong> {_esc(evidence_snippet)}</div>"
            f"<div class='evidence-why'><strong>적용 이유:</strong> {_esc(why_relevant)}</div>"
            "</article>"
        )

    return "<div class='evidence-grid'>" + "".join(cards) + "</div>"


def _render_kv_table(data: JsonDict) -> str:
    if not isinstance(data, dict) or not data:
        return '<p class="muted">데이터가 없습니다.</p>'
    rows = []
    for key, value in data.items():
        if isinstance(value, list):
            if value and all(isinstance(x, dict) for x in value):
                value_html = _render_evidence_basis(value) if key == "evidence_basis" else _render_object_cards(value)  # type: ignore[arg-type]
            else:
                value_html = "<ul>" + _list_items(value) + "</ul>"
        else:
            value_html = _esc(value)
        rows.append(
            "<tr>"
            f"<th>{_esc(key)}</th>"
            f"<td>{value_html}</td>"
            "</tr>"
        )
    return '<table class="kv-table">' + "".join(rows) + "</table>"


def _ordered_item_fields(
    item: JsonDict,
    preferred_order: List[str] | None = None,
) -> List[tuple[str, Any]]:
    if not preferred_order:
        return list(item.items())

    ordered: List[tuple[str, Any]] = []
    used = set()
    for key in preferred_order:
        if key in item:
            ordered.append((key, item[key]))
            used.add(key)
    for key, value in item.items():
        if key not in used:
            ordered.append((key, value))
    return ordered


def _render_object_cards(
    items: List[JsonDict],
    preferred_order: List[str] | None = None,
) -> str:
    if not items:
        return '<p class="muted">데이터가 없습니다.</p>'

    cards: List[str] = []
    for item in items:
        fields = []
        for key, value in _ordered_item_fields(item, preferred_order):
            if key == "evidence_basis" and isinstance(value, list):
                val_html = _render_evidence_basis(value)
            elif isinstance(value, list):
                if value and all(isinstance(x, dict) for x in value):
                    val_html = _render_object_cards(value)  # type: ignore[arg-type]
                else:
                    val_html = "<ul>" + _list_items(value) + "</ul>"
            elif isinstance(value, dict):
                val_html = _render_kv_table(value)
            else:
                val_html = _esc(value)
            fields.append(
                '<div class="field">'
                f"<div class='field-key'>{_esc(key)}</div>"
                f"<div class='field-value'>{val_html}</div>"
                "</div>"
            )
        cards.append('<article class="item-card">' + "".join(fields) + "</article>")
    return "".join(cards)


def _render_section(title: str, body_html: str) -> str:
    return (
        '<section class="glass section reveal">'
        f"<h2>{_esc(title)}</h2>"
        f"{body_html}"
        "</section>"
    )


def _render_meta(
    report_label: str,
    json_output_path: Path,
    raw_output_path: Path,
    input_prompt_path: Path,
) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return (
        '<section class="glass section hero reveal">'
        "<div class='hero-top'>"
        f"<span class='badge'>{_esc(report_label)}</span>"
        f"<span class='timestamp'>생성 시각: {_esc(now)}</span>"
        "</div>"
        "<h1>Safety LLM 실행 결과 보고서</h1>"
        "<p>입력 프롬프트와 JSON 결과를 한 페이지에서 확인할 수 있도록 구성한 리포트입니다.</p>"
        "<div class='meta-grid'>"
        f"<div><div class='meta-key'>JSON</div><div class='meta-value'>{_esc(json_output_path)}</div></div>"
        f"<div><div class='meta-key'>RAW</div><div class='meta-value'>{_esc(raw_output_path)}</div></div>"
        f"<div><div class='meta-key'>INPUT PROMPT</div><div class='meta-value'>{_esc(input_prompt_path)}</div></div>"
        "</div>"
        "</section>"
    )


def _render_json_debug(payload: JsonDict) -> str:
    pretty = json.dumps(payload, ensure_ascii=False, indent=2)
    return (
        "<details class='json-debug'>"
        "<summary>원본 JSON 펼치기</summary>"
        f"<pre>{_esc(pretty)}</pre>"
        "</details>"
    )


def _render_prompt_debug(input_prompt_path: Path) -> str:
    if not input_prompt_path.exists():
        return '<p class="muted">저장된 입력 프롬프트 파일이 없습니다.</p>'
    prompt = input_prompt_path.read_text(encoding="utf-8")
    return (
        "<details class='json-debug'>"
        "<summary>최종 입력 프롬프트 펼치기</summary>"
        f"<pre>{_esc(prompt)}</pre>"
        "</details>"
    )


def render_report_html(
    payload: JsonDict,
    report_label: str,
    output_path: Path,
    json_output_path: Path,
    raw_output_path: Path,
    input_prompt_path: Path,
) -> Path:
    priority_order = [
        "priority",
        "risk_type",
        "hazard_source",
        "affected_process",
        "why_it_matters",
        "severity_level",
        "evidence_basis",
    ]
    risk_draft_order = [
        "task",
        "hazard",
        "possible_accident",
        "current_controls",
        "control_gaps",
        "recommended_controls",
        "risk_level_estimate",
        "evidence_basis",
    ]
    immediate_order = [
        "action",
        "reason",
        "related_risk",
        "owner",
        "evidence_basis",
    ]
    plan_order = [
        "action",
        "reason",
        "related_risk",
        "timeline",
        "evidence_basis",
    ]

    workplace_summary = payload.get("workplace_summary", {})
    priority_risks = payload.get("priority_risks", [])
    risk_assessment = payload.get("risk_assessment_draft", [])
    immediate_actions = payload.get("immediate_actions", [])
    short_term_actions = payload.get("short_term_actions", [])
    mid_term_actions = payload.get("mid_term_actions", [])
    checklist = payload.get("self_inspection_checklist", [])
    basis = payload.get("legal_and_guideline_basis", [])
    missing = payload.get("missing_information", [])
    final_note = payload.get("final_note", "")

    html_doc = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(report_label)} - Safety LLM Report</title>
  <style>
    :root {{
      --bg-0: #f4fbff;
      --bg-1: #e8f5ff;
      --bg-2: #dff2ef;
      --ink: #163043;
      --muted: #4e6b7d;
      --glass: rgba(255, 255, 255, 0.55);
      --glass-border: rgba(255, 255, 255, 0.75);
      --accent: #0a8ea0;
      --shadow: 0 18px 40px rgba(15, 58, 78, 0.14);
    }}
    * {{
      box-sizing: border-box;
    }}
    body {{
      margin: 0;
      font-family: "Pretendard", "SUIT", "Noto Sans KR", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(1400px 520px at -10% -10%, rgba(145, 212, 255, 0.5), transparent),
        radial-gradient(1200px 520px at 110% 10%, rgba(157, 230, 220, 0.55), transparent),
        linear-gradient(165deg, var(--bg-0), var(--bg-1) 55%, var(--bg-2));
      min-height: 100vh;
      padding: 28px 16px 60px;
    }}
    .container {{
      max-width: 1160px;
      margin: 0 auto;
      display: grid;
      gap: 16px;
    }}
    .glass {{
      background: var(--glass);
      border: 1px solid var(--glass-border);
      box-shadow: var(--shadow);
      backdrop-filter: blur(18px) saturate(145%);
      -webkit-backdrop-filter: blur(18px) saturate(145%);
      border-radius: 18px;
    }}
    .section {{
      padding: 18px 18px 16px;
      overflow: hidden;
    }}
    .hero h1 {{
      margin: 10px 0 8px;
      font-size: clamp(1.4rem, 2.2vw, 1.9rem);
      letter-spacing: -0.02em;
    }}
    .hero p {{
      margin: 0 0 12px;
      color: var(--muted);
    }}
    .hero-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .badge {{
      display: inline-block;
      padding: 6px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.03em;
      background: rgba(10, 142, 160, 0.15);
      color: #076775;
      border: 1px solid rgba(10, 142, 160, 0.25);
      text-transform: uppercase;
    }}
    .timestamp {{
      font-size: 12px;
      color: var(--muted);
    }}
    .meta-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 10px;
    }}
    .meta-key {{
      font-size: 11px;
      font-weight: 700;
      color: var(--muted);
      margin-bottom: 4px;
      letter-spacing: 0.05em;
    }}
    .meta-value {{
      font-size: 12px;
      line-height: 1.4;
      word-break: break-all;
    }}
    h2 {{
      margin: 0 0 10px;
      font-size: 1.06rem;
      letter-spacing: -0.01em;
    }}
    .kv-table {{
      width: 100%;
      border-collapse: collapse;
      border-radius: 14px;
      overflow: hidden;
      background: rgba(255, 255, 255, 0.42);
    }}
    .kv-table th, .kv-table td {{
      padding: 10px 12px;
      border-bottom: 1px solid rgba(22, 48, 67, 0.08);
      text-align: left;
      vertical-align: top;
      font-size: 13px;
    }}
    .kv-table th {{
      width: 240px;
      color: #13425f;
      background: rgba(255, 255, 255, 0.28);
    }}
    .item-card {{
      border: 1px solid rgba(255, 255, 255, 0.7);
      border-radius: 14px;
      padding: 12px;
      background: rgba(255, 255, 255, 0.37);
      margin-bottom: 10px;
    }}
    .field {{
      display: grid;
      grid-template-columns: 210px 1fr;
      gap: 10px;
      padding: 5px 0;
      border-bottom: 1px dashed rgba(19, 66, 95, 0.14);
    }}
    .field:last-child {{
      border-bottom: none;
    }}
    .field-key {{
      font-size: 12px;
      font-weight: 700;
      color: #184f70;
      text-transform: uppercase;
      letter-spacing: 0.02em;
    }}
    .field-value {{
      font-size: 13px;
      line-height: 1.45;
    }}
    ul {{
      margin: 0;
      padding-left: 18px;
    }}
    .muted {{
      color: var(--muted);
    }}
    .evidence-grid {{
      display: grid;
      gap: 8px;
    }}
    .evidence-card {{
      border: 1px solid rgba(22, 48, 67, 0.12);
      border-radius: 10px;
      padding: 10px;
      background: rgba(255, 255, 255, 0.52);
    }}
    .evidence-head {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      margin-bottom: 6px;
    }}
    .pill {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.02em;
    }}
    .pill-type {{
      background: rgba(7, 103, 117, 0.13);
      color: #0a5e6e;
      border: 1px solid rgba(7, 103, 117, 0.25);
    }}
    .pill-id {{
      background: rgba(22, 48, 67, 0.08);
      color: #234258;
      border: 1px solid rgba(22, 48, 67, 0.2);
    }}
    .evidence-source {{
      font-weight: 700;
      font-size: 13px;
      color: #173f5a;
      margin-bottom: 6px;
    }}
    .evidence-snippet, .evidence-why {{
      font-size: 12px;
      line-height: 1.45;
      margin-bottom: 4px;
    }}
    .evidence-why {{
      margin-bottom: 0;
    }}
    .json-debug summary {{
      cursor: pointer;
      font-weight: 700;
      margin-bottom: 8px;
      color: #0b5f74;
    }}
    pre {{
      white-space: pre-wrap;
      word-break: break-word;
      padding: 12px;
      border-radius: 12px;
      background: rgba(246, 252, 255, 0.88);
      border: 1px solid rgba(22, 48, 67, 0.1);
      font-family: "JetBrains Mono", "Menlo", "Consolas", monospace;
      font-size: 12px;
      line-height: 1.45;
      max-height: 420px;
      overflow: auto;
    }}
    .reveal {{
      animation: rise 440ms ease both;
    }}
    @keyframes rise {{
      from {{
        opacity: 0;
        transform: translateY(8px);
      }}
      to {{
        opacity: 1;
        transform: translateY(0);
      }}
    }}
    @media (max-width: 860px) {{
      .field {{
        grid-template-columns: 1fr;
      }}
      .kv-table th {{
        width: 140px;
      }}
    }}
  </style>
</head>
<body>
  <main class="container">
    {_render_meta(report_label, json_output_path, raw_output_path, input_prompt_path)}
    {_render_section("1) 사업장 요약", _render_kv_table(workplace_summary if isinstance(workplace_summary, dict) else {{}}))}
    {_render_section("2) 우선 위험요인", _render_object_cards(priority_risks if isinstance(priority_risks, list) else [], priority_order))}
    {_render_section("3) 위험성평가 초안", _render_object_cards(risk_assessment if isinstance(risk_assessment, list) else [], risk_draft_order))}
    {_render_section("4) 즉시 조치", _render_object_cards(immediate_actions if isinstance(immediate_actions, list) else [], immediate_order))}
    {_render_section("5) 단기 조치", _render_object_cards(short_term_actions if isinstance(short_term_actions, list) else [], plan_order))}
    {_render_section("6) 중기 조치", _render_object_cards(mid_term_actions if isinstance(mid_term_actions, list) else [], plan_order))}
    {_render_section("7) 자체 점검 체크리스트", _render_object_cards(checklist if isinstance(checklist, list) else []))}
    {_render_section("8) 법령/가이드라인 근거", _render_object_cards(basis if isinstance(basis, list) else []))}
    {_render_section("9) 추가 확인 필요 정보", _render_object_cards(missing if isinstance(missing, list) else []))}
    {_render_section("10) 최종 메모", f"<p>{_esc(final_note)}</p>")}
    {_render_section("부록 A) 최종 입력 프롬프트", _render_prompt_debug(input_prompt_path))}
    {_render_section("부록 B) 원본 JSON", _render_json_debug(payload))}
  </main>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_doc, encoding="utf-8")
    return output_path
