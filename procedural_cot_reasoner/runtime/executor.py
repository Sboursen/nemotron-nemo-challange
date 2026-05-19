"""Single-row and batch execution helpers for investigation problems."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any

from ..runner import ArtifactWritingRunner, DEFAULT_ARTIFACT_ROOT, RunnerResult
from .models import BatchRunSummary, InvestigationProblem


def run_investigation_problem(
    problem: InvestigationProblem,
    *,
    runner: ArtifactWritingRunner,
    run_id: str | None = None,
) -> RunnerResult:
    return runner.run_problem(problem, run_id=run_id)


def run_investigation_batch(
    problems: list[InvestigationProblem],
    *,
    runner: ArtifactWritingRunner,
    batch_id: str | None = None,
    batch_root: Path | None = None,
) -> BatchRunSummary:
    batch_id = batch_id or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    batch_root = batch_root or (DEFAULT_ARTIFACT_ROOT / "batches")
    batch_dir = batch_root / _sanitize_path_component(batch_id)
    runs_dir = batch_dir / "runs"
    batch_dir.mkdir(parents=True, exist_ok=False)
    runs_dir.mkdir(parents=True, exist_ok=True)

    original_artifacts_root = runner.artifacts_root
    runner.artifacts_root = runs_dir

    run_summary_path = batch_dir / "run_summary.jsonl"
    problems_with_cot_path = batch_dir / "problems_with_cot.jsonl"
    _write_json(
        batch_dir / "batch_request.json",
        {
            "batch_id": batch_id,
            "problem_ids": [problem.id for problem in problems],
            "attempted": len(problems),
        },
    )

    succeeded = 0
    failed = 0
    try:
        with (
            run_summary_path.open("w", encoding="utf-8") as summary_handle,
            problems_with_cot_path.open("w", encoding="utf-8") as cot_handle,
        ):
            for index, problem in enumerate(problems, start=1):
                run_id = f"{index:04d}"
                artifact_dir = ""
                try:
                    result = run_investigation_problem(
                        problem,
                        runner=runner,
                        run_id=run_id,
                    )
                    succeeded += 1
                    artifact_dir = _relative_to(result.paths.run_dir, batch_dir)
                    status = _read_json(result.paths.run_dir / "status.json")
                    final_markdown = (
                        result.paths.run_dir / "final_markdown.md"
                    ).read_text(encoding="utf-8")
                    cot_handle.write(
                        json.dumps(
                            {
                                "id": problem.id,
                                "final_markdown": final_markdown,
                                "gold_answer": problem.gold_answer,
                                "artifact_dir": artifact_dir,
                            },
                            sort_keys=True,
                        )
                        + "\n"
                    )
                    summary_handle.write(
                        json.dumps(
                            {
                                "id": problem.id,
                                "success": True,
                                "artifact_dir": artifact_dir,
                                "error": None,
                                "validation_error_count": status.get(
                                    "validation_error_count", 0
                                ),
                                "rewrite_mode": status.get("rewrite_mode"),
                            },
                            sort_keys=True,
                        )
                        + "\n"
                    )
                except Exception as exc:
                    failed += 1
                    run_dir = _latest_problem_run_dir(runs_dir, run_id, problem.id)
                    status = _read_json(run_dir / "status.json") if run_dir else {}
                    artifact_dir = _relative_to(run_dir, batch_dir) if run_dir else ""
                    summary_handle.write(
                        json.dumps(
                            {
                                "id": problem.id,
                                "success": False,
                                "artifact_dir": artifact_dir,
                                "error": str(exc),
                                "validation_error_count": status.get(
                                    "validation_error_count", 0
                                ),
                                "rewrite_mode": status.get("rewrite_mode"),
                            },
                            sort_keys=True,
                        )
                        + "\n"
                    )
    finally:
        runner.artifacts_root = original_artifacts_root

    return BatchRunSummary(
        batch_id=batch_id,
        batch_dir=batch_dir,
        attempted=len(problems),
        succeeded=succeeded,
        failed=failed,
        run_summary_path=run_summary_path,
        problems_with_cot_path=problems_with_cot_path,
    )


def _latest_problem_run_dir(
    runs_dir: Path, run_id: str, problem_id: str
) -> Path | None:
    prefix = (
        f"{_sanitize_path_component(run_id)}-{_sanitize_path_component(problem_id)}"
    )
    matches = sorted(path for path in runs_dir.glob(f"{prefix}*") if path.is_dir())
    return matches[-1] if matches else None


def _relative_to(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _sanitize_path_component(value: str) -> str:
    safe = [char if char.isalnum() or char in {"-", "_"} else "-" for char in value]
    normalized = "".join(safe).strip("-")
    return normalized or "run"


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(_json_ready(payload), indent=2, sort_keys=True) + "\n")


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _json_ready(payload: Any) -> Any:
    if is_dataclass(payload):
        return _json_ready(asdict(payload))
    if isinstance(payload, Path):
        return str(payload)
    if isinstance(payload, dict):
        return {str(key): _json_ready(value) for key, value in payload.items()}
    if isinstance(payload, list | tuple):
        return [_json_ready(value) for value in payload]
    return payload
