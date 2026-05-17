"""Grounded step/problem summary builders.

Consumes public observation, candidate, deduction outputs to produce
grounded summaries for rewrite or final output.
"""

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
    """Build a grounded summary for a single step.

    Consumes only public phase outputs.
    """
    # Grounded observations
    observations: list[GroundedObservation] = []

    for claim in observation.pattern_claims:
        # Find hypotheses anchored to this claim
        anchored_hyps = [
            h
            for h in observation.operation_hypotheses
            if h.anchor_claim_id == claim.claim_id
        ]
        # Find seeds derived from those hypotheses
        derived_seeds = []
        hyp_ids = {h.hypothesis_id for h in anchored_hyps}
        for seed in observation.candidate_seeds:
            if set(seed.hypothesis_refs) & hyp_ids:
                derived_seeds.append(seed.seed_id)

        observations.append(
            GroundedObservation(
                claim_id=claim.claim_id,
                claim_summary=claim.claim_summary,
                hypothesis_summaries=[
                    f"{h.name}: {h.transformation_note}" for h in anchored_hyps
                ],
                seed_ids=derived_seeds,
            )
        )

    # Grounded candidate summaries
    candidate_summaries: list[GroundedCandidateSummary] = []
    decision_map = {d.candidate_id: d for d in deduction.candidate_decisions}
    for cand in candidate_output.candidates:
        dec = decision_map.get(cand.candidate_id)
        candidate_summaries.append(
            GroundedCandidateSummary(
                candidate_id=cand.candidate_id,
                label=cand.label,
                expression=cand.expression,
                fit_summary=cand.fit_explanation,
                decision=dec.decision if dec else "reject",
                decision_basis=dec.decision_basis if dec else "row_failures",
            )
        )

    # Grounded deduction summary
    mat_labels = [
        cs.label
        for cs in candidate_summaries
        if cs.candidate_id in deduction.materialized_candidate_ids
    ]
    deduction_summary = GroundedDeductionSummary(
        materialized_ids=deduction.materialized_candidate_ids,
        rejected_ids=deduction.rejected_candidate_ids,
        justification=(
            f"Materialized {len(mat_labels)} candidate(s): "
            f"{', '.join(mat_labels) if mat_labels else 'none'}. "
            f"{deduction.symbolic_justification.statement}"
        ),
    )

    # Materialized column names
    materialized_columns = [
        cs.expression
        for cs in candidate_summaries
        if cs.candidate_id in deduction.materialized_candidate_ids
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
) -> GroundedProblemSummary:
    """Build a grounded summary for the full problem."""
    return GroundedProblemSummary(
        problem_id=problem_id,
        target_input=target_input,
        step_summaries=step_summaries,
        final_formula_summary=final_formula,
        target_evaluation_summary=f"Evaluating {final_formula}({target_input}) = {target_value}",
        final_answer=final_answer,
    )
