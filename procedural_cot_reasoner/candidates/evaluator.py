"""Role-blind candidate evaluation."""

from __future__ import annotations

from ..contracts.schemas import (
    CandidateExcludedExample,
    CandidateMatchedExample,
    CandidateOutput,
    CandidateRecord,
    ObservationOutput,
)
from ..core.bit_labels import bit_range_label
from ..core.bit_ops import WIDTH, xor_bits
from ..core.expressions import parse_expression
from ..core.evaluator import Evaluator
from ..core.step_rules import parse_step_id, validate_expression_sources_for_step
from .attachment import augment_refs_from_shared_claims, build_observation_refs
from .local_evidence import build_candidate_local_records
from .plan import CandidateFitAssessment, CandidatePlan


def _candidate_source_column_ids(expression: str) -> list[str]:
    try:
        return list(parse_expression(expression).arguments)
    except ValueError:
        return []


def _describe_fit_behavior(matched_rows: list[str], excluded_rows: list[str]) -> str:
    if matched_rows and not excluded_rows:
        if len(matched_rows) == 1:
            return f"matches OUT on {matched_rows[0]}"
        return f"matches OUT on {', '.join(matched_rows)}"
    if excluded_rows and not matched_rows:
        if len(excluded_rows) == 1:
            return f"differs from OUT on {excluded_rows[0]}"
        return f"differs from OUT on {', '.join(excluded_rows)}"
    return f"matches OUT on {', '.join(matched_rows)}; differs on {', '.join(excluded_rows)}"


def _describe_materialization_value(
    matched_rows: list[str], excluded_rows: list[str]
) -> str:
    if matched_rows and not excluded_rows:
        return "would preserve a clean visible-row match"
    if len(excluded_rows) == 1:
        return "would preserve a useful near-match for next-step comparison"
    if matched_rows:
        return "would expose a partially aligned intermediate for comparison"
    return "would expose a contradiction-heavy intermediate"


def _hamming_distance(left: str, right: str) -> int:
    return sum(
        1
        for left_bit, right_bit in zip(left, right, strict=True)
        if left_bit != right_bit
    )


def _equal_run_lengths(candidate_value: str, out_value: str) -> list[int]:
    runs: list[int] = []
    current = 0
    for candidate_bit, out_bit in zip(candidate_value, out_value, strict=True):
        if candidate_bit == out_bit:
            current += 1
        elif current:
            runs.append(current)
            current = 0
    if current:
        runs.append(current)
    return runs


def _row_id(row_index: int) -> str:
    return f"Row_{row_index}"


def _visible_col_ids(columns: dict[str, list[str]]) -> list[str]:
    return sorted(
        [
            column_id
            for column_id in columns
            if column_id.startswith("Col_") and column_id.removeprefix("Col_").isdigit()
        ],
        key=lambda column_id: int(column_id.removeprefix("Col_")),
    )


def _visible_diff_ids(columns: dict[str, list[str]]) -> list[str]:
    return sorted(
        [
            column_id
            for column_id in columns
            if column_id.startswith("Diff_Col_") and column_id.endswith("_X_OUT")
        ]
    )


def _stable_matching_slices(
    *, candidate_values: list[str], out_values: list[str], example_count: int
) -> list[dict[str, object]]:
    slices: list[dict[str, object]] = []
    for width in range(WIDTH, 1, -1):
        for start_index in range(0, WIDTH - width + 1):
            supported_rows: list[str] = []
            excluded_rows: list[str] = []
            for row_index in range(example_count):
                candidate_slice = candidate_values[row_index][
                    start_index : start_index + width
                ]
                out_slice = out_values[row_index][start_index : start_index + width]
                if candidate_slice == out_slice:
                    supported_rows.append(_row_id(row_index))
                else:
                    excluded_rows.append(_row_id(row_index))
            if len(supported_rows) >= 2 and len(supported_rows) > len(excluded_rows):
                slices.append(
                    {
                        "start_index": start_index,
                        "width": width,
                        "end_index_exclusive": start_index + width,
                        "bit_labels": bit_range_label(start_index, width),
                        "supported_rows": supported_rows,
                        "excluded_rows": excluded_rows,
                    }
                )
            if len(slices) >= 6:
                return slices
    return slices


def _candidate_xor_diff_rows(
    *, candidate_values: list[str], out_values: list[str], example_count: int
) -> tuple[list[dict[str, str]], list[int]]:
    rows: list[dict[str, str]] = []
    bit_counts: list[int] = []
    for row_index in range(example_count):
        diff = xor_bits(candidate_values[row_index], out_values[row_index])
        rows.append({"row_id": _row_id(row_index), "xor_diff": diff})
        bit_counts.append(diff.count("1"))
    return rows, bit_counts


def _residual_summary(
    *,
    columns: dict[str, list[str]],
    candidate_diff_counts: list[int],
    example_count: int,
) -> dict[str, object]:
    diff_ids = _visible_diff_ids(columns)
    reduction_rows: list[str] = []
    best_diff_column: str | None = None
    best_total: int | None = None
    for diff_id in diff_ids:
        diff_counts = [
            columns[diff_id][row_index].count("1") for row_index in range(example_count)
        ]
        total = sum(diff_counts)
        if best_total is None or total < best_total:
            best_total = total
            best_diff_column = diff_id
    if best_diff_column is not None:
        for row_index in range(example_count):
            visible_count = columns[best_diff_column][row_index].count("1")
            if candidate_diff_counts[row_index] < visible_count:
                reduction_rows.append(_row_id(row_index))
    return {
        "candidate_residual_bit_count": sum(candidate_diff_counts),
        "best_visible_diff_column": best_diff_column,
        "best_visible_residual_bit_count": best_total,
        "residual_reduction_rows": reduction_rows,
    }


def _redundancy_summary(
    *, columns: dict[str, list[str]], candidate_values: list[str], example_count: int
) -> dict[str, object]:
    redundant_with = [
        column_id
        for column_id in _visible_col_ids(columns)
        if columns[column_id][:example_count] == candidate_values[:example_count]
    ]
    return {
        "redundant_with_columns": redundant_with,
        "adds_distinct_visible_trace_value": not redundant_with,
    }


def _complementarity_summary(
    *,
    columns: dict[str, list[str]],
    candidate_values: list[str],
    out_values: list[str],
    example_count: int,
) -> dict[str, object]:
    visible_cols = _visible_col_ids(columns)
    solved_rows: list[str] = []
    solved_slices: list[dict[str, object]] = []
    for row_index in range(example_count):
        candidate_value = candidate_values[row_index]
        out_value = out_values[row_index]
        if candidate_value == out_value and all(
            columns[column_id][row_index] != out_value for column_id in visible_cols
        ):
            solved_rows.append(_row_id(row_index))
        start_index = 0
        while start_index < WIDTH:
            if candidate_value[start_index] != out_value[start_index] or any(
                columns[column_id][row_index][start_index] == out_value[start_index]
                for column_id in visible_cols
            ):
                start_index += 1
                continue
            end_index = start_index + 1
            while (
                end_index < WIDTH
                and candidate_value[end_index] == out_value[end_index]
                and all(
                    columns[column_id][row_index][end_index] != out_value[end_index]
                    for column_id in visible_cols
                )
            ):
                end_index += 1
            if end_index - start_index >= 2:
                solved_slices.append(
                    {
                        "row_id": _row_id(row_index),
                        "start_index": start_index,
                        "width": end_index - start_index,
                        "bit_labels": bit_range_label(
                            start_index, end_index - start_index
                        ),
                    }
                )
            start_index = end_index
    return {
        "solved_rows_where_visible_columns_fail": solved_rows,
        "solved_slices_where_visible_columns_fail": solved_slices[:6],
    }


def _public_evidence_features(
    *,
    candidate_values: list[str],
    out_values: list[str],
    columns: dict[str, list[str]],
    example_count: int,
) -> dict[str, object]:
    near_rows_hamming_le_1: list[str] = []
    near_rows_hamming_le_2: list[str] = []
    total_matching_bits = 0
    total_comparable_bits = example_count * WIDTH
    best_block = 0
    summed_blocks = 0
    for row_index in range(example_count):
        distance = _hamming_distance(candidate_values[row_index], out_values[row_index])
        if distance <= 1:
            near_rows_hamming_le_1.append(_row_id(row_index))
        if distance <= 2:
            near_rows_hamming_le_2.append(_row_id(row_index))
        runs = _equal_run_lengths(candidate_values[row_index], out_values[row_index])
        if runs:
            best_block = max(best_block, max(runs))
            summed_blocks += sum(runs)
            total_matching_bits += sum(runs)

    diff_rows, diff_counts = _candidate_xor_diff_rows(
        candidate_values=candidate_values,
        out_values=out_values,
        example_count=example_count,
    )
    residual = _residual_summary(
        columns=columns,
        candidate_diff_counts=diff_counts,
        example_count=example_count,
    )
    redundancy = _redundancy_summary(
        columns=columns,
        candidate_values=candidate_values,
        example_count=example_count,
    )
    complementarity = _complementarity_summary(
        columns=columns,
        candidate_values=candidate_values,
        out_values=out_values,
        example_count=example_count,
    )
    return {
        "near_rows_hamming_le_1": near_rows_hamming_le_1,
        "near_rows_hamming_le_2": near_rows_hamming_le_2,
        "total_matching_bits": total_matching_bits,
        "total_comparable_bits": total_comparable_bits,
        "best_contiguous_equal_bit_block": best_block,
        "summed_contiguous_equal_bit_blocks": summed_blocks,
        "stable_matching_slices": _stable_matching_slices(
            candidate_values=candidate_values,
            out_values=out_values,
            example_count=example_count,
        ),
        "candidate_xor_diff_rows": diff_rows,
        "residual_summary": residual,
        "redundancy_summary": redundancy,
        "complementarity_summary": complementarity,
        "materialization_value_summary": {
            "visible_trace_value": candidate_values[:example_count],
            "candidate_target_value": candidate_values[example_count]
            if example_count < len(candidate_values)
            else None,
            "adds_distinct_visible_trace_value": redundancy[
                "adds_distinct_visible_trace_value"
            ],
        },
    }


def _evaluate_candidate_values(
    *, evaluator: Evaluator, expression: str, row_count: int, candidate_id: str
) -> list[str]:
    try:
        candidate_values = evaluator.evaluate(expression, step_label=None)
    except Exception as exc:  # pragma: no cover - exercised via tests with monkeypatch
        raise RuntimeError(
            f"Failed to evaluate candidate {candidate_id} expression '{expression}'"
        ) from exc
    if len(candidate_values) != row_count:
        raise RuntimeError(
            f"Candidate {candidate_id} expression '{expression}' returned {len(candidate_values)} rows; expected {row_count}"
        )
    return candidate_values


def evaluate_candidates(
    *,
    candidate_plans: list[CandidatePlan],
    observation: ObservationOutput,
    columns: dict[str, list[str]],
    example_count: int,
) -> tuple[CandidateOutput, list[CandidateFitAssessment]]:
    evaluator = Evaluator(columns["IN"])
    for name, values in columns.items():
        if name != "IN":
            evaluator.state[name] = values
    out_values = columns["OUT"]
    step = parse_step_id(observation.step_id)

    candidates: list[CandidateRecord] = []
    candidate_pattern_records = []
    candidate_relation_records = []
    assessments: list[CandidateFitAssessment] = []
    local_counter = 1

    for plan in candidate_plans:
        source_errors = validate_expression_sources_for_step(
            plan.expression,
            step,
            columns,
        )
        if source_errors:
            joined = "; ".join(source_errors)
            raise ValueError(f"Candidate {plan.candidate_id}: {joined}")
        candidate_values = _evaluate_candidate_values(
            evaluator=evaluator,
            expression=plan.expression,
            row_count=len(out_values),
            candidate_id=plan.candidate_id,
        )

        matched_rows: list[str] = []
        excluded_rows: list[str] = []
        matched_examples: list[CandidateMatchedExample] = []
        excluded_examples: list[CandidateExcludedExample] = []
        visible_trace_value: list[str] = []
        candidate_target_value = (
            candidate_values[example_count]
            if example_count < len(candidate_values)
            else None
        )
        for row_index in range(example_count):
            row_id = f"Row_{row_index}"
            candidate_value = candidate_values[row_index]
            target_value = out_values[row_index]
            visible_trace_value.append(candidate_value)
            if candidate_value == target_value:
                matched_rows.append(row_id)
                if len(matched_examples) < 3:
                    matched_examples.append(
                        CandidateMatchedExample(
                            row_id=row_id,
                            candidate_value=candidate_value,
                            target_value=target_value,
                            why_it_matches="candidate output equals OUT on this visible row",
                        )
                    )
            else:
                excluded_rows.append(row_id)
                if len(excluded_examples) < 2:
                    diff = (
                        xor_bits(candidate_value, target_value)
                        if len(candidate_value) == 8 and len(target_value) == 8
                        else "?"
                    )
                    excluded_examples.append(
                        CandidateExcludedExample(
                            row_id=row_id,
                            candidate_value=candidate_value,
                            target_value=target_value,
                            why_it_fails=f"candidate differs from OUT with xor diff {diff}",
                        )
                    )

        observation_refs = build_observation_refs(
            seed_refs=plan.seed_refs,
            observation=observation,
        )
        observation_refs = augment_refs_from_shared_claims(
            current_refs=observation_refs,
            observation=observation,
            source_column_ids=_candidate_source_column_ids(plan.expression),
            expression=plan.expression,
            matched_rows=matched_rows,
            excluded_rows=excluded_rows,
        )
        new_pattern_records, new_relation_records, candidate_refs, local_counter = (
            build_candidate_local_records(
                candidate_id=plan.candidate_id,
                candidate_value_rows=candidate_values,
                out_values=out_values,
                matched_rows=matched_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched_examples,
                excluded_examples=excluded_examples,
                counter=local_counter,
            )
        )
        candidate_pattern_records.extend(new_pattern_records)
        candidate_relation_records.extend(new_relation_records)

        if excluded_rows:
            fit_classification = (
                "near_fit" if len(excluded_rows) == 1 else "partial_fit"
            )
        else:
            fit_classification = "strong_fit"
        fit_explanation = _describe_fit_behavior(matched_rows, excluded_rows)
        evidence_features = _public_evidence_features(
            candidate_values=candidate_values,
            out_values=out_values,
            columns=columns,
            example_count=example_count,
        )
        candidates.append(
            CandidateRecord(
                candidate_id=plan.candidate_id,
                label=plan.label,
                expression=plan.expression,
                seed_refs=plan.seed_refs,
                observation_refs=observation_refs,
                candidate_refs=candidate_refs,
                matched_rows=matched_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched_examples,
                excluded_examples=excluded_examples,
                symbolic_relation="candidate behavior is compared row-by-row against OUT",
                fit_explanation=fit_explanation,
                materialization_value=_describe_materialization_value(
                    matched_rows, excluded_rows
                ),
                near_rows_hamming_le_1=evidence_features["near_rows_hamming_le_1"],
                near_rows_hamming_le_2=evidence_features["near_rows_hamming_le_2"],
                total_matching_bits=evidence_features["total_matching_bits"],
                total_comparable_bits=evidence_features["total_comparable_bits"],
                best_contiguous_equal_bit_block=evidence_features[
                    "best_contiguous_equal_bit_block"
                ],
                summed_contiguous_equal_bit_blocks=evidence_features[
                    "summed_contiguous_equal_bit_blocks"
                ],
                stable_matching_slices=evidence_features["stable_matching_slices"],
                candidate_xor_diff_rows=evidence_features["candidate_xor_diff_rows"],
                residual_summary=evidence_features["residual_summary"],
                redundancy_summary=evidence_features["redundancy_summary"],
                complementarity_summary=evidence_features["complementarity_summary"],
                materialization_value_summary=evidence_features[
                    "materialization_value_summary"
                ],
            )
        )
        assessments.append(
            CandidateFitAssessment(
                candidate_id=plan.candidate_id,
                fit_classification=fit_classification,
                visible_trace_value=tuple(visible_trace_value),
                candidate_target_value=candidate_target_value,
                matched_rows=tuple(matched_rows),
                excluded_rows=tuple(excluded_rows),
                candidate_ref_ids=tuple(candidate_refs),
                near_rows_hamming_le_1=tuple(
                    evidence_features["near_rows_hamming_le_1"]
                ),
                near_rows_hamming_le_2=tuple(
                    evidence_features["near_rows_hamming_le_2"]
                ),
                total_matching_bits=evidence_features["total_matching_bits"],
                total_comparable_bits=evidence_features["total_comparable_bits"],
                best_contiguous_equal_bit_block=evidence_features[
                    "best_contiguous_equal_bit_block"
                ],
                residual_reduction_rows=tuple(
                    evidence_features["residual_summary"]["residual_reduction_rows"]
                ),
                solved_rows_where_visible_columns_fail=tuple(
                    evidence_features["complementarity_summary"][
                        "solved_rows_where_visible_columns_fail"
                    ]
                ),
                distinct_visible_trace_value=evidence_features["redundancy_summary"][
                    "adds_distinct_visible_trace_value"
                ],
            )
        )
    return (
        CandidateOutput(
            step_id=observation.step_id,
            candidate_pattern_records=candidate_pattern_records,
            candidate_relation_records=candidate_relation_records,
            candidates=candidates,
        ),
        assessments,
    )
