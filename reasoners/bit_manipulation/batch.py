"""Explicit batch debug export for bit-manipulation reasoning."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

from reasoners.bit_manipulation.debug_export import (
    export_bit_debug_artifacts,
    _resolve_export_root,
    _sanitize_path_component,
)


def export_bit_debug_batch(
    problems: Iterable[object],
    *,
    batch_id: str,
    export_root: Path | str | None = None,
    export_private: bool = True,
) -> dict[str, Any]:
    """Run explicit debug export for multiple problems and write batch records."""
    root = _resolve_export_root(export_root)
    batch_dir = root / "batches" / _sanitize_path_component(batch_id)
    problem_list = tuple(problems)
    requested_problem_ids = tuple(_problem_id(problem) for problem in problem_list)
    _write_json(
        batch_dir / "batch_request.json",
        {
            "dto_kind": "public",
            "batch_id": batch_id,
            "mode": "debug_export",
            "requested_problem_ids": list(requested_problem_ids),
            "export_public": True,
            "export_private": export_private,
            "calibration_mode": None,
            "created_at_utc": datetime.now(UTC).isoformat(),
        },
    )

    run_records: list[dict[str, Any]] = []
    solved_records: list[dict[str, Any]] = []
    skipped_records: list[dict[str, Any]] = []
    for problem in problem_list:
        status = export_bit_debug_artifacts(
            problem, export_root=root, export_private=export_private
        )
        run_records.append(
            {
                "dto_kind": "public",
                "batch_id": batch_id,
                "problem_id": status["problem_id"],
                "status": status["status"],
                "stage": status["stage"],
                "code": status["code"],
                "boxed_final_answer": status["boxed_final_answer"],
                "public_artifact_dir": status["public_artifact_dir"],
                "root_column_id": status.get("root_column_id"),
            }
        )
        if status["status"] == "solved":
            solved_records.append(
                {
                    "dto_kind": "public",
                    "batch_id": batch_id,
                    "problem_id": status["problem_id"],
                    "boxed_final_answer": status["boxed_final_answer"],
                    "root_column_id": status["root_column_id"],
                    "public_artifact_dir": status["public_artifact_dir"],
                    "render_valid": _render_valid(status),
                }
            )
        elif status["status"] == "skipped":
            skipped_records.append(
                {
                    "dto_kind": "public",
                    "batch_id": batch_id,
                    "problem_id": status["problem_id"],
                    "stage": status["stage"],
                    "code": status["code"],
                    "message": "Problem skipped during explicit debug export.",
                    "source_line": None,
                }
            )

    summary = _summary(batch_id, run_records)
    _write_jsonl(batch_dir / "run_summary.jsonl", run_records)
    _write_jsonl(batch_dir / "skipped.jsonl", skipped_records)
    _write_jsonl(batch_dir / "solved.jsonl", solved_records)
    _write_json(batch_dir / "failure_summary.json", summary)
    return summary


def _summary(batch_id: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    counts_by_stage: dict[str, int] = {}
    counts_by_code: dict[str, int] = {}
    for record in records:
        _increment(counts_by_stage, record["stage"])
        if record["code"] is not None:
            _increment(counts_by_code, record["code"])
    return {
        "dto_kind": "public",
        "batch_id": batch_id,
        "total_requested": len(records),
        "solved_count": sum(record["status"] == "solved" for record in records),
        "skipped_count": sum(record["status"] == "skipped" for record in records),
        "failed_count": sum(record["status"] == "failed" for record in records),
        "counts_by_stage": counts_by_stage,
        "counts_by_code": counts_by_code,
    }


def _problem_id(problem: object) -> str:
    value = getattr(problem, "id", None)
    return "unknown" if value is None or str(value) == "" else str(value)


def _increment(counts: dict[str, int], key: str) -> None:
    counts[key] = counts.get(key, 0) + 1


def _render_valid(status: dict[str, Any]) -> bool:
    if "render_valid" in status:
        return bool(status["render_valid"])
    public_dir = status.get("public_artifact_dir")
    if not public_dir:
        return False
    render_status_path = Path(public_dir) / "render_status.json"
    if not render_status_path.is_file():
        return False
    return bool(json.loads(render_status_path.read_text()).get("valid"))


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(record, sort_keys=True) + "\n" for record in records)
    )
