"""Explicit debug/export artifacts for bit-manipulation reasoning."""

from __future__ import annotations

import json
import re
import traceback
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

from reasoners.bit_manipulation.dto import (
    build_bit_manipulation_proof_dto,
    serialize_bit_proof_dto,
)
from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail
from reasoners.bit_manipulation.rewrite_input import (
    build_bit_rewrite_input,
    render_deterministic_fallback,
    serialize_bit_rewrite_input,
    validate_rendered_rewrite,
)


PACKAGE_ROOT = Path(__file__).resolve().parent
EXPORT_BASE = PACKAGE_ROOT / ".tmp"
EXPORT_ROOT = EXPORT_BASE


def export_bit_debug_artifacts(
    problem: object,
    *,
    export_root: Path | str | None = None,
    export_private: bool = True,
) -> dict[str, Any]:
    """Build proof/render artifacts only when explicitly requested."""
    root = _resolve_export_root(export_root)
    problem_id = _sanitize_problem_id(getattr(problem, "id", None))
    private_dir = root / "private" / problem_id
    try:
        dto = build_bit_manipulation_proof_dto(problem)
        problem_id = _sanitize_problem_id(dto.problem_id)
        public_dir = root / "public" / problem_id
        private_dir = root / "private" / problem_id
        rewrite_input = build_bit_rewrite_input(dto)
        rendered = render_deterministic_fallback(rewrite_input)
        validation_errors = validate_rendered_rewrite(rendered, rewrite_input)
        if validation_errors:
            raise BitReasonerHardFail(
                BitReasonerFailure(
                    problem_id=problem_id,
                    code="deterministic_render_validation_failed",
                    stage="render_validation",
                    message="Deterministic render failed public validation.",
                    details={"errors": validation_errors},
                )
            )
        proof_payload = serialize_bit_proof_dto(dto)
        rewrite_payload = serialize_bit_rewrite_input(rewrite_input)

        _write_json(public_dir / "bit_proof_dto.json", proof_payload)
        _write_json(public_dir / "rewrite_input.json", rewrite_payload)
        _write_text(public_dir / "rendered_cot.md", rendered)
        _write_json(
            public_dir / "render_status.json",
            {
                "dto_kind": "public",
                "problem_id": problem_id,
                "renderer": "deterministic_fallback",
                "rendered": True,
                "valid": not validation_errors,
                "validation_errors": list(validation_errors),
                "boxed_final_answer": rewrite_payload["boxed_final_answer"],
                "required_step_ids": list(
                    rewrite_input.rewrite_contract.required_step_ids
                ),
                "required_column_ids": list(
                    rewrite_input.rewrite_contract.required_column_ids
                ),
                "required_evidence_ids": list(
                    rewrite_input.rewrite_contract.required_evidence_ids
                ),
            },
        )
        _write_step_views(public_dir, proof_payload)
        if export_private:
            _write_private_debug(private_dir, problem_id, "complete", None, {})
            _write_private_pattern_diagnostics(private_dir, proof_payload)
        status = _status_payload(
            problem_id=problem_id,
            status="solved",
            stage="complete",
            code=None,
            public_dir=public_dir,
            private_dir=private_dir if export_private else None,
            boxed_final_answer=rewrite_payload["boxed_final_answer"],
            created_public_dto=True,
            created_rewrite_input=True,
            created_private_debug=export_private,
        )
        status["root_column_id"] = proof_payload["root_column_id"]
        status["render_valid"] = True
        _write_json(root / "status" / f"{problem_id}.json", status)
        return status
    except (BitReasonerHardFail, ValueError, TypeError, AttributeError) as exc:
        failure = _failure_details(problem_id, exc)
        if export_private:
            _write_json(private_dir / "failure.json", failure)
        status = _status_payload(
            problem_id=problem_id,
            status="skipped",
            stage=failure["stage"],
            code=failure["code"],
            public_dir=None,
            private_dir=private_dir if export_private else None,
            boxed_final_answer=None,
            created_public_dto=False,
            created_rewrite_input=False,
            created_private_debug=export_private,
        )
        _write_json(root / "status" / f"{problem_id}.json", status)
        return status


def _write_step_views(public_dir: Path, proof_payload: Mapping[str, Any]) -> None:
    proof_path = str(public_dir / "bit_proof_dto.json")
    visible_card_by_column: dict[str, Any] = {}
    for step in proof_payload["steps"]:
        step_dir = public_dir / "steps" / _sanitize_path_component(step["step_id"])
        materializations = step["materializations"]
        pattern_evidence = [
            {
                "column_id": materialization["column_id"],
                "phase_13_artifact": "visible_pattern_observations",
                "visible_pattern_observations": materialization["hypothesis"][
                    "visible_pattern_observations"
                ],
            }
            for materialization in materializations
        ]
        visible_pattern_observations = [
            {
                "candidate_id": materialization["candidate_id"],
                "column_id": materialization["column_id"],
                "visible_pattern_observations": materialization["hypothesis"][
                    "visible_pattern_observations"
                ],
            }
            for materialization in materializations
        ]
        operation_introductions = [
            {
                "candidate_id": materialization["candidate_id"],
                "column_id": materialization["column_id"],
                "operation_introduction": materialization["operation_introduction"],
            }
            for materialization in materializations
            if materialization["operation_introduction"] is not None
        ]
        calculations = [
            {
                "candidate_id": materialization["candidate_id"],
                "column_id": materialization["column_id"],
                "computed_column": materialization["computed_column"],
            }
            for materialization in materializations
        ]
        validation = [
            materialization["validation"] for materialization in materializations
        ]
        operation_pattern_validation_targets = [
            {
                "candidate_id": materialization["candidate_id"],
                "column_id": materialization["column_id"],
                "operation_pattern_validation_target": materialization["validation"][
                    "operation_pattern_validation"
                ]["target"],
            }
            for materialization in materializations
            if materialization["validation"]["operation_pattern_validation"] is not None
        ]
        operation_pattern_validation = [
            {
                "candidate_id": materialization["candidate_id"],
                "column_id": materialization["column_id"],
                "operation_pattern_validation": materialization["validation"][
                    "operation_pattern_validation"
                ],
            }
            for materialization in materializations
            if materialization["validation"]["operation_pattern_validation"] is not None
        ]
        root_output_validation_targets = [
            {
                "candidate_id": materialization["candidate_id"],
                "column_id": materialization["column_id"],
                "root_output_validation_target": materialization["validation"][
                    "root_output_validation_target"
                ],
            }
            for materialization in materializations
            if materialization["validation"]["root_output_validation_target"]
            is not None
        ]
        root_output_validation = [
            {
                "candidate_id": materialization["candidate_id"],
                "column_id": materialization["column_id"],
                "root_output_validation": materialization["validation"][
                    "root_output_validation"
                ],
            }
            for materialization in materializations
            if materialization["validation"]["root_output_validation"] is not None
        ]
        deltas = [
            materialization["visible_trace_delta"]
            for materialization in materializations
        ]
        first_delta = deltas[0] if deltas else {}

        _write_json(step_dir / "step_dto.json", step)
        _write_json(
            step_dir / "visible_trace_before.json",
            {
                "dto_kind": "public",
                "problem_id": proof_payload["problem_id"],
                "step_id": step["step_id"],
                "source_bit_proof_dto_path": proof_path,
                "visible_columns_before": step["visible_columns_before"],
                "column_justification_card_refs": [
                    column_id
                    for column_id in step["visible_columns_before"]
                    if column_id in visible_card_by_column
                ],
                "column_justification_cards": [
                    visible_card_by_column[column_id]
                    for column_id in step["visible_columns_before"]
                    if column_id in visible_card_by_column
                ],
            },
        )
        _write_json(step_dir / "materializations.json", materializations)
        _write_json(
            step_dir / "pattern_evidence.json",
            {
                "dto_kind": "public",
                "problem_id": proof_payload["problem_id"],
                "step_id": step["step_id"],
                "source_bit_proof_dto_path": proof_path,
                "pattern_evidence": pattern_evidence,
            },
        )
        _write_json(
            step_dir / "visible_pattern_observations.json",
            {
                "dto_kind": "public",
                "problem_id": proof_payload["problem_id"],
                "step_id": step["step_id"],
                "source_bit_proof_dto_path": proof_path,
                "visible_pattern_observations": visible_pattern_observations,
            },
        )
        if operation_introductions:
            _write_json(
                step_dir / "operation_introductions.json",
                {
                    "dto_kind": "public",
                    "problem_id": proof_payload["problem_id"],
                    "step_id": step["step_id"],
                    "source_bit_proof_dto_path": proof_path,
                    "operation_introductions": operation_introductions,
                },
            )
        _write_json(
            step_dir / "calculations.json",
            {
                "dto_kind": "public",
                "problem_id": proof_payload["problem_id"],
                "step_id": step["step_id"],
                "source_bit_proof_dto_path": proof_path,
                "calculations": calculations,
            },
        )
        _write_json(
            step_dir / "validation.json",
            {
                "dto_kind": "public",
                "problem_id": proof_payload["problem_id"],
                "step_id": step["step_id"],
                "source_bit_proof_dto_path": proof_path,
                "validation": validation,
            },
        )
        if operation_pattern_validation_targets:
            _write_json(
                step_dir / "operation_pattern_validation_target.json",
                {
                    "dto_kind": "public",
                    "problem_id": proof_payload["problem_id"],
                    "step_id": step["step_id"],
                    "source_bit_proof_dto_path": proof_path,
                    "operation_pattern_validation_targets": (
                        operation_pattern_validation_targets
                    ),
                },
            )
        if operation_pattern_validation:
            _write_json(
                step_dir / "operation_pattern_validation.json",
                {
                    "dto_kind": "public",
                    "problem_id": proof_payload["problem_id"],
                    "step_id": step["step_id"],
                    "source_bit_proof_dto_path": proof_path,
                    "operation_pattern_validation": operation_pattern_validation,
                },
            )
        if root_output_validation_targets:
            _write_json(
                step_dir / "root_output_validation_target.json",
                {
                    "dto_kind": "public",
                    "problem_id": proof_payload["problem_id"],
                    "step_id": step["step_id"],
                    "source_bit_proof_dto_path": proof_path,
                    "root_output_validation_targets": root_output_validation_targets,
                },
            )
        if root_output_validation:
            _write_json(
                step_dir / "root_output_validation.json",
                {
                    "dto_kind": "public",
                    "problem_id": proof_payload["problem_id"],
                    "step_id": step["step_id"],
                    "source_bit_proof_dto_path": proof_path,
                    "root_output_validation": root_output_validation,
                },
            )
        if any(
            materialization["column_id"] == proof_payload["root_column_id"]
            for materialization in materializations
        ):
            _write_json(
                step_dir / "target_formula_replay.json",
                {
                    "dto_kind": "public",
                    "problem_id": proof_payload["problem_id"],
                    "step_id": step["step_id"],
                    "source_bit_proof_dto_path": proof_path,
                    "target_formula_replay": proof_payload["target_formula_replay"],
                },
            )
        _write_json(
            step_dir / "visible_trace_delta.json",
            {
                "dto_kind": "public",
                "problem_id": proof_payload["problem_id"],
                "step_id": step["step_id"],
                "source_bit_proof_dto_path": proof_path,
                "visible_trace_delta": first_delta,
                "visible_trace_deltas": deltas,
            },
        )
        frontier = step["candidate_frontier_validation"]
        if frontier is not None:
            _write_json(
                step_dir / "frontier_composition_evidence.json",
                {
                    "dto_kind": "public",
                    "problem_id": proof_payload["problem_id"],
                    "step_id": step["step_id"],
                    "source_bit_proof_dto_path": proof_path,
                    "frontier_composition_evidence": frontier["composition_evidence"],
                },
            )
        for delta in deltas:
            card = delta.get("column_justification_card")
            if card is not None:
                visible_card_by_column[delta["added_column_id"]] = card


def _write_private_debug(
    private_dir: Path,
    problem_id: str,
    stage: str,
    code: str | None,
    raw_records: Mapping[str, object],
) -> None:
    payload = {
        "dto_kind": "private",
        "problem_id": problem_id,
        "stage": stage,
        "code": code,
        "chosen_formula": None,
        "private_formula_node_ids": [],
        "canonical_keys": [],
        "raw_records": dict(raw_records),
        "stack_trace": None,
    }
    _write_json(private_dir / "solver_debug.json", payload)


def _write_private_pattern_diagnostics(
    private_dir: Path, proof_payload: Mapping[str, Any]
) -> None:
    diagnostics = []
    for step in proof_payload["steps"]:
        diagnostics.append(
            {
                "step_id": step["step_id"],
                "legacy_hypotheses": [
                    {
                        "candidate_id": materialization["candidate_id"],
                        "column_id": materialization["column_id"],
                        "hypothesis": materialization["hypothesis"],
                    }
                    for materialization in step["materializations"]
                ],
            }
        )
    _write_json(
        private_dir / "legacy_pattern_diagnostics.json",
        {
            "dto_kind": "private",
            "problem_id": proof_payload["problem_id"],
            "diagnostics": diagnostics,
        },
    )


def _failure_details(problem_id: str, exc: Exception) -> dict[str, Any]:
    if isinstance(exc, BitReasonerHardFail):
        return {
            "dto_kind": "private",
            "problem_id": problem_id,
            "stage": exc.failure.stage,
            "code": exc.failure.code,
            "message": exc.failure.message,
            "details": dict(exc.failure.details),
            "stack_trace": traceback.format_exc(),
        }
    return {
        "dto_kind": "private",
        "problem_id": problem_id,
        "stage": "dto_build",
        "code": "proof_build_failed",
        "message": "Could not build public proof DTO.",
        "details": {"error": str(exc)},
        "stack_trace": traceback.format_exc(),
    }


def _status_payload(
    *,
    problem_id: str,
    status: str,
    stage: str,
    code: str | None,
    public_dir: Path | None,
    private_dir: Path | None,
    boxed_final_answer: str | None,
    created_public_dto: bool,
    created_rewrite_input: bool,
    created_private_debug: bool,
) -> dict[str, Any]:
    return {
        "dto_kind": "public",
        "problem_id": problem_id,
        "status": status,
        "stage": stage,
        "code": code,
        "public_artifact_dir": str(public_dir) if public_dir is not None else None,
        "private_artifact_dir": str(private_dir) if private_dir is not None else None,
        "boxed_final_answer": boxed_final_answer,
        "created_public_dto": created_public_dto,
        "created_rewrite_input": created_rewrite_input,
        "created_private_debug": created_private_debug,
    }


def _sanitize_problem_id(value: object) -> str:
    if value is None or str(value) == "":
        return "unknown"
    return _sanitize_path_component(str(value))


def _sanitize_path_component(value: str) -> str:
    sanitized = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return sanitized or "unknown"


def _resolve_export_root(export_root: Path | str | None) -> Path:
    if export_root is not None:
        return Path(export_root)
    return EXPORT_BASE / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _write_text(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload)
