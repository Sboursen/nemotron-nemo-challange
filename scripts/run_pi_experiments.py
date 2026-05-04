#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from pi_experiment_tools import build_summary, extract_visible_text, load_json_lines

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = REPO_ROOT / "prompts" / "bit_manipulation_reasoners" / "examples"
EXTENSION_PATH = REPO_ROOT / ".pi" / "extensions" / "nemotron-bit-reasoner" / "index.ts"
ARTIFACT_ROOT = REPO_ROOT / ".tmp" / "pi-exp"
MODEL_REF = "ollama/nemotron-3-nano:30b-cloud"
PROVIDER = "ollama"
PROMPT = "Solve this using these three files only: problem_prompt.md v7_formula.md v7_steps.md"


@dataclass(frozen=True)
class Variant:
    name: str
    stage: str
    env: dict[str, str]
    temperature: float | None
    reasoning_flag: bool
    reasoning_effort_setting: str | None
    request_patch_variant: str


VARIANTS = [
    Variant(
        name="explicit-reasoning-defaults",
        stage="explicit-reasoning",
        env={
            "NEMOTRON_PI_MODEL_REASONING": "true",
            "NEMOTRON_PI_SUPPORTS_REASONING_EFFORT": "omit",
        },
        temperature=None,
        reasoning_flag=True,
        reasoning_effort_setting="explicit reasoning enabled; no effort or thinking-level override",
        request_patch_variant="explicit-reasoning-defaults",
    ),
    Variant(
        name="stage0-baseline",
        stage="stage0",
        env={},
        temperature=None,
        reasoning_flag=False,
        reasoning_effort_setting="supportsReasoningEffort=false",
        request_patch_variant="baseline",
    ),
    Variant(
        name="stage1-1a-thinking-off",
        stage="stage1",
        env={
            "NEMOTRON_PI_MODEL_REASONING": "true",
            "NEMOTRON_PI_SUPPORTS_REASONING_EFFORT": "omit",
            "NEMOTRON_PI_THINKING_LEVEL": "off",
        },
        temperature=None,
        reasoning_flag=True,
        reasoning_effort_setting="thinking_level=off",
        request_patch_variant="thinking-level-off",
    ),
    Variant(
        name="stage1-1b-reasoning-effort-none",
        stage="stage1",
        env={
            "NEMOTRON_PI_INJECT_REASONING_EFFORT": "none",
        },
        temperature=None,
        reasoning_flag=False,
        reasoning_effort_setting="reasoning_effort=none",
        request_patch_variant="reasoning-effort-none",
    ),
    Variant(
        name="stage1-1c-reasoning-object-none",
        stage="stage1",
        env={
            "NEMOTRON_PI_INJECT_REASONING_OBJECT_EFFORT": "none",
        },
        temperature=None,
        reasoning_flag=False,
        reasoning_effort_setting="reasoning.effort=none",
        request_patch_variant="reasoning-object-none",
    ),
    Variant(
        name="stage1-1d-both-none",
        stage="stage1",
        env={
            "NEMOTRON_PI_INJECT_REASONING_EFFORT": "none",
            "NEMOTRON_PI_INJECT_REASONING_OBJECT_EFFORT": "none",
        },
        temperature=None,
        reasoning_flag=False,
        reasoning_effort_setting="reasoning_effort=none + reasoning.effort=none",
        request_patch_variant="both-none",
    ),
]

PROBLEMS = ["0245b9bb", "4b8f6727"]


def run_variant(problem_id: str, variant: Variant, run_root: Path) -> dict[str, object]:
    example_dir = EXAMPLES_DIR / problem_id
    variant_dir = run_root / problem_id / variant.name
    variant_dir.mkdir(parents=True, exist_ok=True)

    raw_json = variant_dir / "raw.json"
    visible_path = variant_dir / "visible.md"
    stderr_path = variant_dir / "stderr.log"
    payload_log_path = variant_dir / "payloads.jsonl"
    summary_path = variant_dir / "summary.json"
    gold_path = example_dir / "gold_answer.md"

    env = os.environ.copy()
    env.update(variant.env)
    env["NEMOTRON_PI_VARIANT_NAME"] = variant.name
    env["NEMOTRON_PI_REQUEST_LOG_PATH"] = str(payload_log_path)

    with raw_json.open("w") as raw_handle, stderr_path.open("w") as stderr_handle:
        result = subprocess.run(
            [
                "pi",
                "--mode",
                "json",
                "-p",
                "--no-session",
                "--no-context-files",
                "--no-skills",
                "--no-prompt-templates",
                "--no-themes",
                "--no-extensions",
                "-e",
                str(EXTENSION_PATH),
                "--provider",
                PROVIDER,
                "--model",
                MODEL_REF,
                "--tools",
                "read,bit_ops",
                PROMPT,
            ],
            cwd=example_dir,
            env=env,
            stdout=raw_handle,
            stderr=stderr_handle,
            text=True,
            check=False,
        )

    visible_text = (
        extract_visible_text(load_json_lines(raw_json)) if raw_json.exists() else ""
    )
    visible_path.write_text(visible_text)

    summary = build_summary(
        type(
            "Args",
            (),
            {
                "raw_json": str(raw_json),
                "visible": str(visible_path),
                "gold": str(gold_path),
                "payload_log": str(payload_log_path)
                if payload_log_path.exists()
                else None,
                "provider": PROVIDER,
                "model": MODEL_REF,
                "variant": variant.name,
                "temperature": variant.temperature,
                "reasoning_flag": variant.reasoning_flag,
                "reasoning_effort_setting": variant.reasoning_effort_setting,
                "request_patch_variant": variant.request_patch_variant,
                "pi_exit_ok": result.returncode == 0,
            },
        )()
    )
    summary["problem_id"] = problem_id
    summary["stage"] = variant.stage
    summary["exit_code"] = result.returncode
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    return summary


def read_summary(summary_path: Path) -> dict[str, object]:
    return json.loads(summary_path.read_text())


def write_reports(run_root: Path, summaries: list[dict[str, object]]) -> None:
    report_json = run_root / "report.json"
    report_md = run_root / "report.md"
    report_json.write_text(json.dumps(summaries, indent=2, sort_keys=True) + "\n")

    lines = [
        "# Pi Nemotron Experiment Report",
        "",
        f"Run root: `{run_root}`",
        "",
        "| Problem | Variant | Exit | Contract | Answer | Grounding | bit_ops | Thinking events | Payload requests |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for summary in summaries:
        lines.append(
            "| {problem_id} | {variant_name} | {pi_exit_ok} | {visible_contract_ok} | {answer_correct} | {visible_grounding_ok} | {bit_ops_call_count} | {thinking_event_count} | {payload_request_count} |".format(
                **summary,
            )
        )

    report_md.write_text("\n".join(lines) + "\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run Pi Nemotron experiments.")
    parser.add_argument(
        "--run-root", help="Existing or new artifact root to write under."
    )
    parser.add_argument(
        "--problem",
        action="append",
        dest="problems",
        help="Problem id to run. May be repeated.",
    )
    parser.add_argument(
        "--variant",
        action="append",
        dest="variants",
        help="Variant name to run. May be repeated.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip variants with an existing summary.json.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.run_root:
        run_root = Path(args.run_root)
    else:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_root = ARTIFACT_ROOT / timestamp
    run_root.mkdir(parents=True, exist_ok=True)

    selected_problems = args.problems or PROBLEMS
    selected_variants = [
        variant
        for variant in VARIANTS
        if args.variants is None or variant.name in args.variants
    ]

    summaries: list[dict[str, object]] = []
    for problem_id in selected_problems:
        for variant in selected_variants:
            summary_path = run_root / problem_id / variant.name / "summary.json"
            if args.skip_existing and summary_path.exists():
                summary = read_summary(summary_path)
                summaries.append(summary)
                print(
                    f"Skipping {problem_id} / {variant.name} (existing summary)",
                    flush=True,
                )
                continue

            print(f"Running {problem_id} / {variant.name}...", flush=True)
            summary = run_variant(problem_id, variant, run_root)
            summaries.append(summary)
            print(
                f"  exit={summary['exit_code']} contract={summary['visible_contract_ok']} "
                f"answer={summary['answer_correct']} grounding={summary['visible_grounding_ok']} "
                f"thinking={summary['thinking_event_count']}",
                flush=True,
            )

    write_reports(run_root, summaries)
    print(f"Artifacts written to {run_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
