"""Run context-injected experiment using KB JSON context."""

from __future__ import annotations

import argparse
from pathlib import Path

from build_prompt import build_context_prompt, render_final_input_prompt
from config import INPUT_EXAMPLE_PATH, OUTPUTS_DIR, OUTPUT_SCHEMA_PATH
from gemini_client import GeminiClient
from load_json import load_all_kb, load_input_json, load_output_schema
from render_html_report import render_report_html
from save_output import (
    build_run_output_dir,
    cleanup_run_output_dir,
    default_run_id_utc,
    parse_json_response,
    save_input_prompt,
    save_output,
)
from validate_output import validate_required_top_level


RUN_TYPE = "context_injected"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run context-injected prompt (with KB context).")
    parser.add_argument(
        "--input-path",
        type=Path,
        default=INPUT_EXAMPLE_PATH,
        help="Path to input JSON file.",
    )
    parser.add_argument(
        "--output-schema-path",
        type=Path,
        default=OUTPUT_SCHEMA_PATH,
        help="Path to output schema JSON file.",
    )
    parser.add_argument(
        "--run-id",
        type=str,
        default=None,
        help="Optional UTC run id. If omitted, auto-generated in UTC.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    run_id = args.run_id or default_run_id_utc()
    run_dir = OUTPUTS_DIR / f"{RUN_TYPE}_{run_id}"
    run_dir_existed_before = run_dir.exists()
    run_dir = build_run_output_dir(RUN_TYPE, run_id)
    raw_output_path = run_dir / "result_raw.txt"
    json_output_path = run_dir / "result.json"
    input_prompt_path = run_dir / "input_prompt.txt"
    html_output_path = run_dir / "report.html"
    print(f"[INFO] run_id: {run_id}")
    print(f"[INFO] run_dir: {run_dir}")

    try:
        input_data = load_input_json(args.input_path)
        output_schema = load_output_schema(args.output_schema_path)
        kb_data = load_all_kb()
        bundle = build_context_prompt(
            input_data=input_data,
            kb_data=kb_data,
            output_schema=output_schema,
        )
        final_input_prompt = render_final_input_prompt(bundle)
        prompt_save_result = save_input_prompt(
            prompt_text=final_input_prompt,
            prompt_output_path=input_prompt_path,
        )
        print(f"[OK] input prompt saved: {prompt_save_result.prompt_path}")
        print("[INFO] Final input prompt (context-injected):")
        print(final_input_prompt)
        print("[INFO] End of final input prompt (context-injected)")

        client = GeminiClient.from_env()
        raw_text = client.generate_from_bundle(bundle)
        result = save_output(
            raw_text=raw_text,
            raw_output_path=raw_output_path,
            json_output_path=json_output_path,
        )
    except Exception as exc:
        if not run_dir_existed_before:
            try:
                cleanup_run_output_dir(run_dir)
                print(f"[INFO] cleaned failed run directory: {run_dir}")
            except Exception as cleanup_exc:
                print(f"[WARN] failed to clean run directory: {cleanup_exc}")
        print(f"[ERROR] context-injected run failed: {exc}")
        return 1

    print(f"[OK] raw output saved: {result.raw_path}")

    if result.json_saved:
        print(f"[OK] parsed JSON saved: {result.json_path}")

        parsed_output = parse_json_response(raw_text)
        missing = validate_required_top_level(parsed_output, output_schema)
        if missing:
            print(f"[WARN] Missing required top-level keys: {missing}")

        report_path = render_report_html(
            payload=parsed_output,
            report_label="context-injected",
            output_path=html_output_path,
            json_output_path=json_output_path,
            raw_output_path=raw_output_path,
            input_prompt_path=input_prompt_path,
        )
        print(f"[OK] html report saved: {report_path}")
    else:
        print(f"[WARN] JSON parsing failed: {result.parse_error}")
        print("[WARN] raw output was still saved.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
