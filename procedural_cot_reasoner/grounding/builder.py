"""Grounded public-only summary builders."""

from __future__ import annotations

from dataclasses import asdict

from ..contracts.schemas import (
    CandidateOutput,
    DeductionOutput,
    GroundedCandidateSummary,
    GroundedDeductionSummary,
    GroundedObservation,
    GroundedProblemSummary,
    GroundedStepSummary,
    ObservationOutput,
)


def build_grounded_step_summary(
    *,
    observation: ObservationOutput,
    candidate_output: CandidateOutput,
    deduction: DeductionOutput,
    visible_columns: dict[str, list[str]] | None = None,
    materialized_column_bindings: list[dict[str, object]] | None = None,
) -> GroundedStepSummary:
    observations: list[GroundedObservation] = []
    for claim in observation.pattern_claims:
        anchored_hypotheses = [
            hypothesis
            for hypothesis in observation.operation_hypotheses
            if hypothesis.anchor_claim_id == claim.claim_id
        ]
        seed_ids = [
            seed.seed_id
            for seed in observation.candidate_seeds
            if set(seed.hypothesis_refs)
            & {hypothesis.hypothesis_id for hypothesis in anchored_hypotheses}
        ]
        observations.append(
            GroundedObservation(
                claim_id=claim.claim_id,
                claim_summary=claim.claim_summary,
                evidence_refs=claim.evidence_refs,
                hypothesis_summaries=[
                    f"{hypothesis.name}: {hypothesis.transformation_note}"
                    for hypothesis in anchored_hypotheses
                ],
                seed_ids=seed_ids,
            )
        )

    decision_map = {
        decision.candidate_id: decision for decision in deduction.candidate_decisions
    }
    candidate_summaries = [
        GroundedCandidateSummary(
            candidate_id=candidate.candidate_id,
            label=candidate.label,
            expression=candidate.expression,
            observation_refs=candidate.observation_refs,
            candidate_refs=candidate.candidate_refs,
            matched_rows=candidate.matched_rows,
            excluded_rows=candidate.excluded_rows,
            fit_summary=candidate.fit_explanation,
            symbolic_relation=candidate.symbolic_relation,
            decision=decision_map[candidate.candidate_id].decision,
            decision_basis=decision_map[candidate.candidate_id].decision_basis,
        )
        for candidate in candidate_output.candidates
    ]
    deduction_summary = GroundedDeductionSummary(
        materialized_ids=deduction.materialized_candidate_ids,
        rejected_ids=deduction.rejected_candidate_ids,
        group_summaries=[
            group.justification for group in deduction.materialization_groups
        ],
        groups=[
            {
                "group_id": group.group_id,
                "group_basis": group.group_basis,
                "candidate_ids": group.candidate_ids,
                "observation_refs": group.observation_refs,
                "candidate_refs": group.candidate_refs,
                "justification": group.justification,
            }
            for group in deduction.materialization_groups
        ],
        justification=deduction.symbolic_justification.statement,
    )
    materialized_columns = [
        candidate.expression
        for candidate in candidate_output.candidates
        if candidate.candidate_id in deduction.materialized_candidate_ids
    ]
    return GroundedStepSummary(
        step_id=observation.step_id,
        observations=observations,
        candidate_summaries=candidate_summaries,
        deduction_summary=deduction_summary,
        materialized_columns=materialized_columns,
        materialized_column_bindings=materialized_column_bindings or [],
        visible_columns=_copy_columns(visible_columns or {}),
        observation_output=asdict(observation),
        candidate_output=asdict(candidate_output),
        deduction_output=asdict(deduction),
    )


def build_grounded_problem_summary(
    *,
    problem_id: str,
    target_input: str,
    step_summaries: list[GroundedStepSummary],
    final_formula: str,
    target_value: str,
    final_answer: str,
    original_prompt: str | None = None,
    final_answer_path: dict[str, object] | None = None,
) -> GroundedProblemSummary:
    public_path = require_public_final_answer_path(final_answer_path)
    public_answer = _path_answer(public_path)
    public_formula = _path_expression(public_path)
    return GroundedProblemSummary(
        problem_id=problem_id,
        target_input=target_input,
        original_prompt=original_prompt,
        step_summaries=step_summaries,
        final_formula_summary=public_formula,
        target_evaluation_summary=_target_evaluation_summary(
            target_input=target_input,
            final_answer=public_answer,
            final_formula=public_formula,
            final_answer_path=public_path,
        ),
        final_answer=public_answer,
        final_answer_path=public_path,
    )


def require_public_final_answer_path(
    final_answer_path: dict[str, object] | None,
) -> dict[str, object]:
    if not final_answer_path:
        raise ValueError("Grounding requires a public final_answer_path")
    if final_answer_path.get("source") != "materialized_public_column":
        raise ValueError(
            "Grounding requires final_answer_path.source='materialized_public_column'"
        )
    required_string_fields = [
        "step_id",
        "column_id",
        "candidate_id",
        "expression",
        "final_answer",
    ]
    missing = [
        field
        for field in required_string_fields
        if not isinstance(final_answer_path.get(field), str)
        or final_answer_path.get(field) == ""
    ]
    if not isinstance(final_answer_path.get("target_row_index"), int):
        missing.append("target_row_index")
    if missing:
        raise ValueError(
            "Grounding requires complete public final_answer_path fields: "
            + ", ".join(missing)
        )
    return dict(final_answer_path)


def _path_answer(path: dict[str, object]) -> str:
    value = path.get("final_answer")
    return value if isinstance(value, str) else ""


def _copy_columns(columns: dict[str, list[str]]) -> dict[str, list[str]]:
    return {column_id: list(values) for column_id, values in columns.items()}


def _path_expression(path: dict[str, object]) -> str:
    value = path.get("expression")
    return value if isinstance(value, str) else ""


def _target_evaluation_summary(
    *,
    target_input: str,
    final_answer: str,
    final_formula: str,
    final_answer_path: dict[str, object],
) -> str:
    column_id = final_answer_path.get("column_id")
    step_id = final_answer_path.get("step_id")
    candidate_id = final_answer_path.get("candidate_id")
    return (
        f"Public column {column_id} from {step_id} ({candidate_id}) evaluates "
        f"public expression {final_formula} on target input {target_input} "
        f"to {final_answer}"
    )
