from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ARTIFACT_ROOT = REPO_ROOT / ".tmp" / "ollama-exp"
DEFAULT_RESULTS_PATH = WORKSPACE_ROOT / ".ollama" / "results.md"


def make_run_root(
    base_root: Path = DEFAULT_ARTIFACT_ROOT, timestamp: str | None = None
) -> Path:
    run_root = base_root / (timestamp or datetime.now().strftime("%Y%m%d-%H%M%S"))
    run_root.mkdir(parents=True, exist_ok=True)
    return run_root


def make_variant_dir(run_root: Path, problem_id: str, variant_name: str) -> Path:
    variant_dir = run_root / problem_id / variant_name
    variant_dir.mkdir(parents=True, exist_ok=True)
    return variant_dir


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def write_json(path: Path, payload: Any) -> None:
    write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
    write_text(path, text)


def write_report(
    run_root: Path,
    summaries: list[dict[str, Any]],
    report_path: Path = DEFAULT_RESULTS_PATH,
) -> None:
    lines = [
        "# Direct Ollama Experiment Report",
        "",
        f"Run root: `{run_root}`",
        "",
        "| Problem | Variant | Exit | Contract | Answer | Grounding | bit_ops | Turns | Stop |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for summary in summaries:
        lines.append(
            "| {problem_id} | {variant_name} | {run_exit_ok} | {visible_contract_ok} | {answer_correct} | {visible_grounding_ok} | {bit_ops_call_count} | {assistant_turn_count} | {stop_reason} |".format(
                **summary,
            )
        )
    write_text(report_path, "\n".join(lines) + "\n")
