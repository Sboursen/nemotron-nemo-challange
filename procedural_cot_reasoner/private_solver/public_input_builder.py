"""Builders for public DTOs passed into public layers."""

from __future__ import annotations

from ..contracts.schemas import (
    CandidateInputPublic,
    CandidateOutput,
    DeductionInputPublic,
    ObservationInputPublic,
    ObservationOutput,
)
from ..pipeline import StepInput


def build_observation_input(step_input: StepInput) -> ObservationInputPublic:
    return ObservationInputPublic(
        step_id=step_input.step_id,
        columns=step_input.columns,
        example_count=step_input.example_count,
        pattern_records=list(step_input.pattern_records or []),
    )


def build_candidate_input(
    step_input: StepInput, observation: ObservationOutput
) -> CandidateInputPublic:
    return CandidateInputPublic(
        step_id=step_input.step_id,
        columns=step_input.columns,
        example_count=step_input.example_count,
        observation=observation,
    )


def build_deduction_input(
    step_input: StepInput,
    observation: ObservationOutput,
    candidate_output: CandidateOutput,
) -> DeductionInputPublic:
    seeds_by_id = {seed.seed_id: seed for seed in observation.candidate_seeds}
    seed_lineage = {
        candidate.candidate_id: [
            {
                "seed_id": seed.seed_id,
                "seed_kind": seed.seed_kind,
                "inclusion_basis": seed.inclusion_basis,
                "observation_refs": list(seed.observation_refs),
                "hypothesis_refs": list(seed.hypothesis_refs),
                "coverage_required": seed.coverage_required,
            }
            for seed_ref in candidate.seed_refs
            if (seed := seeds_by_id.get(seed_ref)) is not None
        ]
        for candidate in candidate_output.candidates
    }
    return DeductionInputPublic(
        step_id=step_input.step_id,
        columns=step_input.columns,
        observation=observation,
        candidate_output=candidate_output,
        seed_lineage=seed_lineage,
        materialization_policy={
            "allow_coverage_with_excluded_rows": bool(step_input.coverage_requirements)
        },
    )
