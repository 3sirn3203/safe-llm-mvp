"""Generate a shareable presentation site from latest run outputs."""

from __future__ import annotations

import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from config import OUTPUTS_DIR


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


def _write_index_html(
    index_path: Path,
    baseline_run: str,
    context_run: str,
    generated_at_utc: str,
) -> None:
    html = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Safe-LLM Judge Preview</title>
  <style>
    :root {{
      --ink: #1b2e40;
      --muted: #4e6b7d;
      --accent: #0c8ea6;
      --glass: rgba(255,255,255,0.58);
      --glass-border: rgba(255,255,255,0.8);
      --shadow: 0 20px 42px rgba(15,58,78,0.18);
      --bg0: #f3faff;
      --bg1: #e3f2ff;
      --bg2: #dff5ef;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Pretendard", "SUIT", "Noto Sans KR", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(1200px 540px at -8% -18%, rgba(134,208,255,0.58), transparent),
        radial-gradient(950px 420px at 108% 8%, rgba(145,234,210,0.57), transparent),
        linear-gradient(160deg, var(--bg0), var(--bg1) 58%, var(--bg2));
      min-height: 100vh;
      padding: 28px 16px 42px;
    }}
    .container {{
      max-width: 1240px;
      margin: 0 auto;
      display: grid;
      gap: 16px;
    }}
    .glass {{
      background: var(--glass);
      border: 1px solid var(--glass-border);
      backdrop-filter: blur(16px) saturate(146%);
      -webkit-backdrop-filter: blur(16px) saturate(146%);
      border-radius: 18px;
      box-shadow: var(--shadow);
    }}
    .hero {{
      padding: 20px 20px 18px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: clamp(1.3rem, 2.2vw, 1.95rem);
      letter-spacing: -0.02em;
    }}
    .sub {{
      margin: 0;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.5;
    }}
    .meta {{
      margin-top: 12px;
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--muted);
    }}
    .pill {{
      display: inline-block;
      padding: 5px 10px;
      border-radius: 999px;
      font-weight: 700;
      font-size: 11px;
      border: 1px solid rgba(12, 142, 166, 0.28);
      background: rgba(12, 142, 166, 0.13);
      color: #0a6070;
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }}
    .grid {{
      display: grid;
      gap: 14px;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }}
    .card {{
      padding: 16px;
      display: grid;
      gap: 10px;
      align-content: start;
    }}
    .card h2 {{
      margin: 0;
      font-size: 1.05rem;
      letter-spacing: -0.01em;
    }}
    .card .desc {{
      margin: 0;
      color: var(--muted);
      font-size: 13px;
    }}
    .buttons {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .btn {{
      display: inline-block;
      text-decoration: none;
      color: #fff;
      background: linear-gradient(135deg, #0b8598, #0b6f82);
      border: 1px solid rgba(11, 111, 130, 0.6);
      border-radius: 10px;
      padding: 8px 12px;
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.01em;
    }}
    .btn.sub {{
      background: rgba(255,255,255,0.56);
      color: #1b435b;
      border: 1px solid rgba(19,66,95,0.24);
    }}
    iframe {{
      width: 100%;
      height: 620px;
      border: 1px solid rgba(19,66,95,0.16);
      border-radius: 12px;
      background: rgba(255,255,255,0.46);
    }}
    .note {{
      padding: 14px 16px;
      font-size: 13px;
      color: #21435a;
    }}
    @media (max-width: 1000px) {{
      .grid {{ grid-template-columns: 1fr; }}
      iframe {{ height: 520px; }}
    }}
  </style>
</head>
<body>
  <main class="container">
    <section class="glass hero">
      <span class="pill">judge preview</span>
      <h1>Baseline vs Context-injected 결과 비교</h1>
      <p class="sub">평가 포인트: 근거 추적성(evidence_basis), 위험-조치 인과 일관성, 실행 가능성(owner/timeline), 입력-출력 정합성.</p>
      <div class="meta">
        <span>generated (UTC): {generated_at_utc}</span>
        <span>baseline run: {baseline_run}</span>
        <span>context run: {context_run}</span>
      </div>
    </section>

    <section class="grid">
      <article class="glass card">
        <h2>Baseline</h2>
        <p class="desc">입력 JSON만 기반으로 생성된 결과</p>
        <div class="buttons">
          <a class="btn" href="./baseline_report.html" target="_blank" rel="noopener">새 탭으로 보기</a>
          <a class="btn sub" href="./baseline_result.json" target="_blank" rel="noopener">JSON 보기</a>
        </div>
        <iframe src="./baseline_report.html" title="Baseline report"></iframe>
      </article>

      <article class="glass card">
        <h2>Context-injected</h2>
        <p class="desc">입력 + KB 컨텍스트 기반으로 생성된 결과</p>
        <div class="buttons">
          <a class="btn" href="./context_report.html" target="_blank" rel="noopener">새 탭으로 보기</a>
          <a class="btn sub" href="./context_result.json" target="_blank" rel="noopener">JSON 보기</a>
        </div>
        <iframe src="./context_report.html" title="Context-injected report"></iframe>
      </article>
    </section>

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
