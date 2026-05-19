"""Public final-answer derivation from materialized visible columns."""

from __future__ import annotations

from ..contracts.schemas import CandidateRecord
from ..pipeline import StepInput, StepResult


def materialized_column_bindings(
    *,
    step_input: StepInput,
    step_result: StepResult,
) -> list[dict[str, object]]:
    """Reconstruct public Col_N bindings created by a step's materializations."""
    columns = {
        column_id: list(values) for column_id, values in step_input.columns.items()
    }
    candidate_map = {
        candidate.candidate_id: candidate
        for candidate in step_result.candidate_output.candidates
    }
    bindings: list[dict[str, object]] = []
    for candidate_id in step_result.deduction.materialized_candidate_ids:
        candidate = candidate_map[candidate_id]
        column_id = _next_column_name(columns)
        values = _materialized_candidate_values(
            candidate,
            example_count=step_input.example_count,
        )
        target_value = values[step_input.example_count]
        binding = {
            "step_id": step_input.step_id,
            "column_id": column_id,
            "candidate_id": candidate.candidate_id,
            "expression": candidate.expression,
            "seed_refs": candidate.seed_refs,
            "observation_refs": candidate.observation_refs,
            "candidate_refs": candidate.candidate_refs,
            "target_row_index": step_input.example_count,
            "target_value": target_value,
            "values": values,
        }
        bindings.append(binding)
        columns[column_id] = values
    return bindings


def _next_column_name(columns: dict[str, list[str]]) -> str:
    existing = [
        int(column_id.removeprefix("Col_"))
        for column_id in columns
        if column_id.startswith("Col_") and column_id.removeprefix("Col_").isdigit()
    ]
    return f"Col_{max(existing, default=0) + 1}"


def _materialized_candidate_values(
    candidate: CandidateRecord, *, example_count: int
) -> list[str]:
    summary = candidate.materialization_value_summary
    visible_values = summary.get("visible_trace_value")
    if not isinstance(visible_values, list) or len(visible_values) < example_count:
        raise ValueError(
            f"Candidate {candidate.candidate_id} is missing public visible trace values"
        )
    values = [
        value for value in visible_values[:example_count] if isinstance(value, str)
    ]
    if len(values) != example_count:
        raise ValueError(
            f"Candidate {candidate.candidate_id} has non-string visible trace values"
        )
    target_value = summary.get("candidate_target_value")
    values.append(target_value if isinstance(target_value, str) else "?")
    return values


def derive_public_final_answer_path(
    *,
    step_inputs: list[StepInput],
    step_results: list[StepResult],
) -> dict[str, object]:
    """Return the final public materialized column path, if one exists."""
    final_binding: dict[str, object] | None = None
    for step_input, step_result in zip(step_inputs, step_results, strict=True):
        step_bindings = [
            binding
            for binding in materialized_column_bindings(
                step_input=step_input,
                step_result=step_result,
            )
            if isinstance(binding.get("target_value"), str)
            and binding.get("target_value") != "?"
        ]
        if step_bindings:
            final_binding = _select_final_binding(
                step_bindings,
                step_result=step_result,
                example_count=step_input.example_count,
            )
    if final_binding is None:
        return {}
    return {
        "source": "materialized_public_column",
        "step_id": final_binding["step_id"],
        "column_id": final_binding["column_id"],
        "candidate_id": final_binding["candidate_id"],
        "expression": final_binding["expression"],
        "target_row_index": final_binding["target_row_index"],
        "final_answer": final_binding["target_value"],
        "seed_refs": final_binding["seed_refs"],
        "observation_refs": final_binding["observation_refs"],
        "candidate_refs": final_binding["candidate_refs"],
    }


def _select_final_binding(
    bindings: list[dict[str, object]],
    *,
    step_result: StepResult,
    example_count: int,
) -> dict[str, object]:
    candidate_map = {
        candidate.candidate_id: candidate
        for candidate in step_result.candidate_output.candidates
    }
    for binding in bindings:
        candidate_id = binding.get("candidate_id")
        candidate = (
            candidate_map.get(candidate_id) if isinstance(candidate_id, str) else None
        )
        if candidate is not None and _exact_observed_out_match(
            candidate, example_count
        ):
            return binding
    # Materialization order is public proof order; when no exact public final fit is
    # available, keep the first binding instead of later ambiguity alternatives.
    return bindings[0]


def _exact_observed_out_match(candidate: CandidateRecord, example_count: int) -> bool:
    expected_rows = {f"Row_{index}" for index in range(example_count)}
    return not candidate.excluded_rows and expected_rows.issubset(
        candidate.matched_rows
    )
