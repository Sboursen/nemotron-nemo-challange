"""Grounded public-only summary builders."""

from __future__ import annotations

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
) -> GroundedProblemSummary:
    return GroundedProblemSummary(
        problem_id=problem_id,
        target_input=target_input,
        original_prompt=original_prompt,
        step_summaries=step_summaries,
        final_formula_summary=final_formula,
        target_evaluation_summary=f"Evaluating {final_formula} on {target_input} gives {target_value}",
        final_answer=final_answer,
    )
