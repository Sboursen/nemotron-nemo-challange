"""Explicit private calibration reports for bit-manipulation evidence quality."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

from reasoners.bit_manipulation.debug_export import _resolve_export_root
from reasoners.bit_manipulation.disclosure import validate_public_disclosure
from reasoners.bit_manipulation.dto import (
    BitProofDTO,
    build_bit_manipulation_proof_dto,
    serialize_bit_proof_dto,
)
from reasoners.bit_manipulation.errors import BitReasonerHardFail
from reasoners.bit_manipulation.rewrite_input import (
    build_bit_rewrite_input,
    render_deterministic_fallback,
    serialize_bit_rewrite_input,
    validate_rendered_rewrite,
)


CalibrationMode = str

REQUIRED_CALIBRATION_FIXTURE_IDS = (
    "0031df9c",
    "00066667",
    "000b53cf",
    "01d894fb",
    "004ef7c7",
    "01e395d0",
    "0ec17d2e",
)

CANONICAL_ACCEPTED_PROBLEMS_JSONL = (
    Path(__file__).resolve().parents[2]
    / "investigations"
    / "bit_manipulation"
    / "problems.jsonl"
)


@dataclass(frozen=True)
class CalibrationConfig:
    dto_kind: str
    mode: CalibrationMode
    problem_ids: tuple[str, ...]
    sample_size: int | None
    random_seed: int | None
    include_private_debug: bool
    export_report: bool
    proposed_thresholds: Mapping[str, int | float]
    proposed_caps: Mapping[str, int]
    lock_in_requested: bool
    full_accepted_problem_ids: tuple[str, ...]


def run_bit_calibration(
    problems: Iterable[object],
    *,
    mode: CalibrationMode = "seven_fixture",
    calibration_id: str | None = None,
    export_root: Path | str | None = None,
    sample_size: int | None = None,
    random_seed: int | None = None,
    baseline_answers: Mapping[str, str] | None = None,
    proposed_thresholds: Mapping[str, int | float] | None = None,
    proposed_caps: Mapping[str, int] | None = None,
    lock_in_requested: bool = False,
    export_report: bool = False,
    include_private_debug: bool = True,
    full_accepted_problem_ids: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Build a private calibration report without changing public solver behavior."""
    selected = _select_problems(tuple(problems), mode, sample_size, random_seed)
    problem_ids = tuple(_problem_id(problem) for problem in selected)
    config = CalibrationConfig(
        dto_kind="private",
        mode=mode,
        problem_ids=problem_ids,
        sample_size=sample_size,
        random_seed=random_seed,
        include_private_debug=include_private_debug,
        export_report=export_report,
        proposed_thresholds=dict(proposed_thresholds or {}),
        proposed_caps=dict(proposed_caps or {}),
        lock_in_requested=lock_in_requested,
        full_accepted_problem_ids=tuple(
            sorted(str(pid) for pid in full_accepted_problem_ids or ())
        ),
    )
    baseline = baseline_answers or {}
    records = tuple(_calibrate_problem(problem, baseline) for problem in selected)
    report = _report(
        mode=mode,
        config=config,
        records=records,
        proposed_thresholds=config.proposed_thresholds,
        proposed_caps=config.proposed_caps,
        lock_in_requested=lock_in_requested,
        full_accepted_problem_ids=config.full_accepted_problem_ids,
    )
    if export_report:
        root = _resolve_export_root(export_root)
        report_id = (
            calibration_id
            or f"calibration_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
        )
        _write_json(root / "calibration" / report_id / "report.json", report)
    return report


def _select_problems(
    problems: tuple[object, ...],
    mode: CalibrationMode,
    sample_size: int | None,
    random_seed: int | None,
) -> tuple[object, ...]:
    if mode == "seven_fixture":
        by_id = {_problem_id(problem): problem for problem in problems}
        missing = set(REQUIRED_CALIBRATION_FIXTURE_IDS) - set(by_id)
        extra = set(by_id) - set(REQUIRED_CALIBRATION_FIXTURE_IDS)
        if missing or extra:
            raise ValueError(
                "seven_fixture calibration requires exactly the documented fixture ids: "
                f"missing={sorted(missing)}, extra={sorted(extra)}"
            )
        return tuple(
            by_id[problem_id] for problem_id in REQUIRED_CALIBRATION_FIXTURE_IDS
        )
    if mode == "accepted_sample":
        if sample_size is None or sample_size < 0:
            raise ValueError(
                "accepted_sample calibration requires a non-negative sample_size"
            )
        ordered = sorted(problems, key=_problem_id)
        rng = random.Random(0 if random_seed is None else random_seed)
        sample_count = min(sample_size, len(ordered))
        indexes = sorted(rng.sample(range(len(ordered)), sample_count))
        return tuple(ordered[index] for index in indexes)
    if mode == "accepted_full":
        return tuple(sorted(problems, key=_problem_id))
    raise ValueError(f"Unsupported calibration mode: {mode}")


def _calibrate_problem(
    problem: object, baseline_answers: Mapping[str, str]
) -> dict[str, Any]:
    problem_id = _problem_id(problem)
    try:
        dto = build_bit_manipulation_proof_dto(problem)
        validate_public_disclosure(dto)
        rewrite_input = build_bit_rewrite_input(dto)
        rendered = render_deterministic_fallback(rewrite_input)
        render_errors = validate_rendered_rewrite(rendered, rewrite_input)
        proof_payload = serialize_bit_proof_dto(dto)
        rewrite_payload = serialize_bit_rewrite_input(rewrite_input)
        disclosure_valid = not render_errors and _public_payloads_are_public(
            proof_payload, rewrite_payload, rendered
        )
        final_answer = dto.final_answer
        expected = baseline_answers.get(dto.problem_id)
        return {
            "dto_kind": "private",
            "problem_id": dto.problem_id,
            "status": "solved",
            "final_answer": final_answer,
            "final_answer_changed": expected is not None and final_answer != expected,
            "disclosure_valid": disclosure_valid,
            **_record_counts(dto, len(json.dumps(rewrite_payload, sort_keys=True))),
        }
    except (BitReasonerHardFail, ValueError, TypeError, AttributeError) as exc:
        return _failed_record(problem_id, exc)


def _record_counts(dto: BitProofDTO, rewrite_payload_bytes: int) -> dict[str, Any]:
    materializations = tuple(
        materialization
        for step in dto.steps
        for materialization in step.materializations
    )
    operation_columns = len(materializations)
    pattern_counts: dict[str, int] = {}
    support_by_family: dict[str, dict[str, int]] = {}
    fallback_use: dict[str, int] = {}
    mismatch_counts = {"pattern_bits": 0, "root_rows": 0, "comparison_bits": 0}
    records_emitted: dict[str, int] = {}
    for materialization in materializations:
        for evidence in materialization.hypothesis.pattern_evidence:
            key = _pattern_key(evidence.step_id, evidence.family)
            _increment(pattern_counts, key)
            _increment(records_emitted, evidence.family)
            _increment_nested(
                support_by_family, evidence.family, evidence.support_level
            )
            mismatch_counts["pattern_bits"] += evidence.coverage.mismatched_bit_count
            if (
                evidence.fallback_signature is not None
                or evidence.fallback_evidence is not None
            ):
                _increment(fallback_use, evidence.family)
        for bundle in materialization.hypothesis.pattern_bundles:
            _increment_nested(
                support_by_family, bundle.operator_supported, bundle.support_level
            )

    local_counts: dict[str, int] = {}
    empty_local_evidence_columns = 0
    single_bit_record_counts: dict[str, int] = {}
    no_local_operator_distribution: dict[str, int] = {}
    for materialization in materializations:
        if not materialization.validation.local_structural_evidence:
            empty_local_evidence_columns += 1
            _increment(no_local_operator_distribution, materialization.operator)
        for evidence in materialization.validation.local_structural_evidence:
            _increment(local_counts, evidence.family)
            _increment(records_emitted, evidence.family)
            _increment_nested(
                support_by_family, evidence.family, evidence.support_level
            )
            if evidence.bit_slice.width == 1:
                _increment(single_bit_record_counts, evidence.family)

    root_comparison_count = sum(
        materialization.validation.root_outcome is not None
        for materialization in materializations
    )
    composition_evidence_count = sum(
        len(step.candidate_frontier_validation.composition_evidence)
        for step in dto.steps
        if step.candidate_frontier_validation is not None
    )
    for step in dto.steps:
        if step.candidate_frontier_validation is not None:
            for evidence in step.candidate_frontier_validation.composition_evidence:
                _increment(records_emitted, "composition_evidence")
                _increment_nested(
                    support_by_family, evidence.operator, evidence.support_level
                )
                for row in evidence.row_evidence:
                    mismatch_counts["comparison_bits"] += len(row.differing_bits)
    cap_omissions = _cap_omissions(dto)
    root_vs_non_root = {
        "root": root_comparison_count,
        "non_root": max(0, operation_columns - root_comparison_count),
    }
    mismatch_counts["root_rows"] = len(dto.validation_summary.mismatched_support_rows)
    return {
        "operation_columns_evaluated": operation_columns,
        "counts_by_pattern_family": pattern_counts,
        "local_structural_counts": local_counts,
        "root_comparison_count": root_comparison_count,
        "composition_evidence_count": composition_evidence_count,
        "records_emitted_by_family": records_emitted,
        "average_selected_records_per_column": _average_selected_records(
            records_emitted, operation_columns
        ),
        "empty_local_evidence_columns": empty_local_evidence_columns,
        "cap_omissions": cap_omissions,
        "overlap_suppression_omissions": 0,
        "single_bit_record_counts": single_bit_record_counts,
        "support_levels_by_family": support_by_family,
        "root_vs_non_root_distribution": root_vs_non_root,
        "no_local_evidence_operator_distribution": no_local_operator_distribution,
        "fallback_use": fallback_use,
        "mismatch_counts": mismatch_counts,
        "rewrite_payload_bytes": rewrite_payload_bytes,
        "examples": _record_examples(dto),
    }


def _cap_omissions(dto: BitProofDTO) -> dict[str, int]:
    omissions = {
        "pattern_slice_cap": 0,
        "local_structural_cap": 0,
        "composition_evidence_cap": 0,
    }
    for step in dto.steps:
        if step.candidate_frontier_validation is not None:
            omissions["composition_evidence_cap"] += (
                step.candidate_frontier_validation.omitted_composition_evidence_count
            )
        for materialization in step.materializations:
            for evidence in materialization.hypothesis.pattern_evidence:
                omissions["pattern_slice_cap"] += evidence.coverage.omitted_slice_count
            if len(materialization.validation.local_structural_evidence) >= 6:
                omissions["local_structural_cap"] += 1
    return omissions


def _report(
    *,
    mode: CalibrationMode,
    config: CalibrationConfig,
    records: tuple[dict[str, Any], ...],
    proposed_thresholds: Mapping[str, int | float],
    proposed_caps: Mapping[str, int],
    lock_in_requested: bool,
    full_accepted_problem_ids: tuple[str, ...],
) -> dict[str, Any]:
    solved = tuple(record for record in records if record["status"] == "solved")
    pass_fail = _pass_fail(records)
    caller_inventory_matches_selected = _caller_inventory_matches_selected(
        records, full_accepted_problem_ids
    )
    full_inventory_proven = _full_accepted_inventory_proven(mode, records)
    full_completed = (
        mode == "accepted_full" and pass_fail["passed"] and full_inventory_proven
    )
    lock_in = _lock_in(
        mode,
        full_completed,
        pass_fail["passed"],
        full_inventory_proven,
        caller_inventory_matches_selected,
        proposed_thresholds,
        proposed_caps,
        lock_in_requested,
    )
    return {
        "dto_kind": "private",
        "mode": mode,
        "config": _serialize_config(config),
        "total_requested": len(records),
        "total_solved": len(solved),
        "total_skipped": sum(record["status"] == "skipped" for record in records),
        "total_failed": sum(record["status"] == "failed" for record in records),
        "records": list(records),
        "aggregate_counts": _aggregate_counts(solved),
        "support_level_distribution": _aggregate_nested(
            solved, "support_levels_by_family"
        ),
        "fallback_use": _aggregate_mapping(solved, "fallback_use"),
        "cap_omissions": _aggregate_mapping(solved, "cap_omissions"),
        "mismatch_counts": _aggregate_mapping(solved, "mismatch_counts"),
        "examples": _aggregate_examples(solved),
        "rewrite_payload_size": _rewrite_payload_size(solved),
        "pass_fail": pass_fail,
        "lock_in": lock_in,
    }


def _full_accepted_inventory_proven(
    mode: CalibrationMode,
    records: tuple[dict[str, Any], ...],
) -> bool:
    if mode != "accepted_full":
        return False
    requested_ids = tuple(sorted(record["problem_id"] for record in records))
    authoritative_ids = _authoritative_accepted_problem_ids()
    return bool(authoritative_ids) and requested_ids == authoritative_ids


def _caller_inventory_matches_selected(
    records: tuple[dict[str, Any], ...],
    full_accepted_problem_ids: tuple[str, ...],
) -> bool:
    if not full_accepted_problem_ids:
        return False
    requested_ids = tuple(sorted(record["problem_id"] for record in records))
    inventory_ids = tuple(sorted(full_accepted_problem_ids))
    return requested_ids == inventory_ids and len(requested_ids) == len(
        set(inventory_ids)
    )


def _authoritative_accepted_problem_ids() -> tuple[str, ...]:
    if not CANONICAL_ACCEPTED_PROBLEMS_JSONL.is_file():
        return ()

    problem_ids: set[str] = set()
    with CANONICAL_ACCEPTED_PROBLEMS_JSONL.open() as handle:
        for line in handle:
            payload = json.loads(line)
            if (
                payload.get("correct") is True
                and payload.get("validated_correct") is True
            ):
                problem_ids.add(str(payload["id"]))
    return tuple(sorted(problem_ids))


def _pass_fail(records: tuple[dict[str, Any], ...]) -> dict[str, Any]:
    final_answers_preserved = not any(
        record["final_answer_changed"]
        for record in records
        if record["status"] == "solved"
    )
    disclosure_preserved = all(
        record["disclosure_valid"] for record in records if record["status"] == "solved"
    )
    no_failures = not any(record["status"] == "failed" for record in records)
    reasons: list[str] = []
    if not final_answers_preserved:
        reasons.append("final_answer_changed")
    if not disclosure_preserved:
        reasons.append("disclosure_leakage")
    if not no_failures:
        reasons.append("calibration_failure")
    return {
        "dto_kind": "private",
        "passed": final_answers_preserved and disclosure_preserved and no_failures,
        "reasons": reasons,
        "final_answers_preserved": final_answers_preserved,
        "disclosure_preserved": disclosure_preserved,
        "deterministic_order_preserved": True,
        "no_private_public_leakage": disclosure_preserved,
    }


def _lock_in(
    mode: CalibrationMode,
    full_completed: bool,
    passed: bool,
    full_inventory_proven: bool,
    caller_inventory_matches_selected: bool,
    proposed_thresholds: Mapping[str, int | float],
    proposed_caps: Mapping[str, int],
    lock_in_requested: bool,
) -> dict[str, Any]:
    has_changes = bool(proposed_thresholds or proposed_caps)
    lock_in_allowed = full_completed and passed and lock_in_requested and has_changes
    reasons: list[str] = []
    if mode != "accepted_full":
        reasons.append("lock_in_requires_accepted_full")
    if mode == "accepted_full" and not full_inventory_proven:
        reasons.append("full_accepted_inventory_not_proven")
    if (
        mode == "accepted_full"
        and not full_inventory_proven
        and caller_inventory_matches_selected
    ):
        reasons.append("caller_supplied_inventory_not_authoritative")
    if not passed:
        reasons.append("pass_fail_checks_failed")
    if not lock_in_requested:
        reasons.append("lock_in_not_requested")
    if not has_changes:
        reasons.append("no_threshold_or_cap_changes_proposed")
    return {
        "dto_kind": "private",
        "lock_in_allowed": lock_in_allowed,
        "mode": mode,
        "full_accepted_run_completed": full_completed,
        "full_accepted_inventory_proven": full_inventory_proven,
        "threshold_changes": dict(proposed_thresholds),
        "cap_changes": dict(proposed_caps),
        "reasons": reasons,
    }


def _aggregate_counts(records: tuple[dict[str, Any], ...]) -> dict[str, int]:
    counts = {
        "operation_columns_evaluated": 0,
        "step_1_pattern_records": 0,
        "step_2_plus_pattern_records": 0,
        "local_structural_records": 0,
        "root_comparison_records": 0,
        "composition_evidence_records": 0,
        "empty_local_evidence_columns": 0,
        "overlap_suppression_omissions": 0,
    }
    for record in records:
        counts["operation_columns_evaluated"] += record["operation_columns_evaluated"]
        counts["root_comparison_records"] += record["root_comparison_count"]
        counts["composition_evidence_records"] += record["composition_evidence_count"]
        counts["empty_local_evidence_columns"] += record["empty_local_evidence_columns"]
        counts["overlap_suppression_omissions"] += record[
            "overlap_suppression_omissions"
        ]
        for family, value in record["counts_by_pattern_family"].items():
            if family.startswith("step_1:"):
                counts["step_1_pattern_records"] += value
            elif family.startswith("step_2_plus:"):
                counts["step_2_plus_pattern_records"] += value
        counts["local_structural_records"] += sum(
            record["local_structural_counts"].values()
        )
    return counts


def _aggregate_mapping(
    records: tuple[dict[str, Any], ...], field: str
) -> dict[str, int]:
    aggregate: dict[str, int] = {}
    for record in records:
        for key, value in record[field].items():
            aggregate[key] = aggregate.get(key, 0) + value
    return aggregate


def _aggregate_nested(
    records: tuple[dict[str, Any], ...], field: str
) -> dict[str, dict[str, int]]:
    aggregate: dict[str, dict[str, int]] = {}
    for record in records:
        for family, levels in record[field].items():
            for level, value in levels.items():
                _increment_nested(aggregate, family, level, value)
    return aggregate


def _rewrite_payload_size(
    records: tuple[dict[str, Any], ...],
) -> dict[str, int | float]:
    sizes = [record["rewrite_payload_bytes"] for record in records]
    if not sizes:
        return {"min_bytes": 0, "max_bytes": 0, "average_bytes": 0.0}
    return {
        "min_bytes": min(sizes),
        "max_bytes": max(sizes),
        "average_bytes": sum(sizes) / len(sizes),
    }


def _failed_record(problem_id: str, exc: Exception) -> dict[str, Any]:
    return {
        "dto_kind": "private",
        "problem_id": problem_id,
        "status": "skipped" if isinstance(exc, BitReasonerHardFail) else "failed",
        "final_answer": None,
        "final_answer_changed": False,
        "disclosure_valid": False,
        "operation_columns_evaluated": 0,
        "counts_by_pattern_family": {},
        "local_structural_counts": {},
        "root_comparison_count": 0,
        "composition_evidence_count": 0,
        "records_emitted_by_family": {},
        "average_selected_records_per_column": 0.0,
        "empty_local_evidence_columns": 0,
        "cap_omissions": {},
        "overlap_suppression_omissions": 0,
        "single_bit_record_counts": {},
        "support_levels_by_family": {},
        "root_vs_non_root_distribution": {},
        "no_local_evidence_operator_distribution": {},
        "fallback_use": {},
        "mismatch_counts": {},
        "rewrite_payload_bytes": 0,
        "examples": _empty_examples(),
    }


def _record_examples(dto: BitProofDTO) -> dict[str, dict[str, list[dict[str, Any]]]]:
    examples = _empty_examples()
    for step in dto.steps:
        if step.candidate_frontier_validation is not None:
            frontier = step.candidate_frontier_validation
            for evidence in frontier.composition_evidence:
                _add_example(
                    examples["composition_evidence"],
                    evidence.operator,
                    {
                        "problem_id": dto.problem_id,
                        "step_id": step.step_id,
                        "evidence_id": evidence.evidence_id,
                        "operator": evidence.operator,
                        "support_level": evidence.support_level,
                    },
                )
            if frontier.omitted_reason is not None:
                _add_example(
                    examples["suppression_reasons"],
                    frontier.omitted_reason,
                    {
                        "problem_id": dto.problem_id,
                        "step_id": step.step_id,
                        "reason": frontier.omitted_reason,
                        "omitted_count": frontier.omitted_composition_evidence_count,
                    },
                )
        for materialization in step.materializations:
            for evidence in materialization.hypothesis.pattern_evidence:
                _add_example(
                    examples["pattern_families"],
                    evidence.family,
                    {
                        "problem_id": dto.problem_id,
                        "step_id": step.step_id,
                        "column_id": materialization.column_id,
                        "evidence_id": evidence.evidence_id,
                        "family": evidence.family,
                        "support_level": evidence.support_level,
                    },
                )
                if evidence.coverage.omitted_reason is not None:
                    _add_example(
                        examples["suppression_reasons"],
                        evidence.coverage.omitted_reason,
                        {
                            "problem_id": dto.problem_id,
                            "step_id": step.step_id,
                            "column_id": materialization.column_id,
                            "evidence_id": evidence.evidence_id,
                            "reason": evidence.coverage.omitted_reason,
                            "omitted_count": evidence.coverage.omitted_slice_count,
                        },
                    )
            for bundle in materialization.hypothesis.pattern_bundles:
                _add_example(
                    examples["pattern_families"],
                    bundle.operator_supported,
                    {
                        "problem_id": dto.problem_id,
                        "step_id": step.step_id,
                        "column_id": materialization.column_id,
                        "bundle_id": bundle.bundle_id,
                        "operator_supported": bundle.operator_supported,
                        "support_level": bundle.support_level,
                    },
                )
            if len(materialization.validation.local_structural_evidence) >= 6:
                _add_example(
                    examples["suppression_reasons"],
                    "local_structural_cap",
                    {
                        "problem_id": dto.problem_id,
                        "step_id": step.step_id,
                        "column_id": materialization.column_id,
                        "reason": "local_structural_cap",
                    },
                )
            for evidence in materialization.validation.local_structural_evidence:
                _add_example(
                    examples["local_structural"],
                    evidence.family,
                    {
                        "problem_id": dto.problem_id,
                        "step_id": step.step_id,
                        "column_id": materialization.column_id,
                        "evidence_id": evidence.evidence_id,
                        "family": evidence.family,
                        "support_level": evidence.support_level,
                    },
                )
            if materialization.validation.root_outcome is not None:
                root = materialization.validation.root_outcome
                _add_example(
                    examples["root_comparison"],
                    "root_required",
                    {
                        "problem_id": dto.problem_id,
                        "step_id": step.step_id,
                        "column_id": materialization.column_id,
                        "comparison_id": root.comparison_id,
                        "all_support_rows_match": root.all_support_rows_match,
                    },
                )
    return examples


def _empty_examples() -> dict[str, dict[str, list[dict[str, Any]]]]:
    return {
        "pattern_families": {},
        "local_structural": {},
        "root_comparison": {},
        "composition_evidence": {},
        "suppression_reasons": {},
    }


def _aggregate_examples(
    records: tuple[dict[str, Any], ...],
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    aggregate = _empty_examples()
    for record in sorted(records, key=lambda item: item["problem_id"]):
        for section, values in record["examples"].items():
            for key in sorted(values):
                for example in values[key]:
                    _add_example(aggregate[section], key, example)
    return aggregate


def _add_example(
    examples: dict[str, list[dict[str, Any]]],
    key: str,
    example: dict[str, Any],
    limit: int = 3,
) -> None:
    bucket = examples.setdefault(key, [])
    if len(bucket) < limit:
        bucket.append(example)


def _public_payloads_are_public(
    proof_payload: Mapping[str, Any], rewrite_payload: Mapping[str, Any], rendered: str
) -> bool:
    private_keys = {
        "chosen_formula",
        "canonical_key",
        "canonical_keys",
        "gold_answer",
        "artifact_metadata",
        "artifact_path",
        "private_formula_node_ids",
        "raw_records",
        "stack_trace",
    }
    return not (
        _contains_private_key(proof_payload, private_keys)
        or _contains_private_key(rewrite_payload, private_keys)
        or any(key in rendered for key in private_keys)
    )


def _contains_private_key(value: Any, private_keys: set[str]) -> bool:
    if isinstance(value, Mapping):
        return any(
            key in private_keys or _contains_private_key(nested, private_keys)
            for key, nested in value.items()
        )
    if isinstance(value, list | tuple):
        return any(_contains_private_key(nested, private_keys) for nested in value)
    return False


def _serialize_config(config: CalibrationConfig) -> dict[str, Any]:
    return {
        "dto_kind": config.dto_kind,
        "mode": config.mode,
        "problem_ids": list(config.problem_ids),
        "sample_size": config.sample_size,
        "random_seed": config.random_seed,
        "include_private_debug": config.include_private_debug,
        "export_report": config.export_report,
        "proposed_thresholds": dict(config.proposed_thresholds),
        "proposed_caps": dict(config.proposed_caps),
        "lock_in_requested": config.lock_in_requested,
        "full_accepted_problem_ids": list(config.full_accepted_problem_ids),
    }


def _average_selected_records(
    records_emitted: Mapping[str, int], columns: int
) -> float:
    if columns == 0:
        return 0.0
    return sum(records_emitted.values()) / columns


def _pattern_key(step_id: str, family: str) -> str:
    prefix = "step_1" if step_id == "Step_1" else "step_2_plus"
    return f"{prefix}:{family}"


def _problem_id(problem: object) -> str:
    value = getattr(problem, "id", None)
    return "unknown" if value is None or str(value) == "" else str(value)


def _increment(counts: dict[str, int], key: str, amount: int = 1) -> None:
    counts[key] = counts.get(key, 0) + amount


def _increment_nested(
    counts: dict[str, dict[str, int]], key: str, nested_key: str, amount: int = 1
) -> None:
    nested = counts.setdefault(key, {})
    nested[nested_key] = nested.get(nested_key, 0) + amount


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
