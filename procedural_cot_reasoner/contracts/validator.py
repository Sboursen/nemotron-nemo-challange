"""Validation for public observation, candidate, and deduction outputs."""

from __future__ import annotations

from ..core.expressions import parse_expression
from ..core.step_rules import (
    parse_step_id,
    validate_expression_for_step,
    validate_expression_sources_for_step,
)
from . import ids
from .schemas import CandidateOutput, DeductionOutput, ObservationOutput


def _check_unique(values: list[str], label: str) -> list[str]:
    seen: set[str] = set()
    errors: list[str] = []
    for value in values:
        if value in seen:
            errors.append(f"Duplicate {label}: {value}")
        seen.add(value)
    return errors


def _validate_expression_operator_match(operator: str, expression: str) -> str | None:
    try:
        parsed = parse_expression(expression)
    except ValueError:
        return None
    if operator != parsed.operator:
        return f"operator/expression mismatch '{operator}' vs '{expression}'"
    return None


def validate_observation(
    output: ObservationOutput,
    *,
    columns: dict[str, list[str]] | None = None,
) -> list[str]:
    errors: list[str] = []
    if not ids.is_valid_step_id(output.step_id):
        return [f"Invalid step_id: {output.step_id}"]
    step = parse_step_id(output.step_id)
    if output.step_kind != step.step_kind:
        errors.append(
            f"step_kind '{output.step_kind}' does not match step_id '{output.step_id}'"
        )

    detector_ids = [record.pattern_id for record in output.detector_records]
    relation_ids = [record.relation_id for record in output.relation_records]
    claim_ids = [claim.claim_id for claim in output.pattern_claims]
    hypothesis_ids = [hyp.hypothesis_id for hyp in output.operation_hypotheses]
    seed_ids = [seed.seed_id for seed in output.candidate_seeds]
    errors.extend(_check_unique(detector_ids, "pattern_id"))
    errors.extend(_check_unique(relation_ids, "relation_id"))
    errors.extend(_check_unique(claim_ids, "claim_id"))
    errors.extend(_check_unique(hypothesis_ids, "hypothesis_id"))
    errors.extend(_check_unique(seed_ids, "seed_id"))

    public_evidence_ids = set(detector_ids) | set(relation_ids)
    claim_set = set(claim_ids)
    hyp_set = set(hypothesis_ids)

    for claim in output.pattern_claims:
        if claim.target_column_id != "OUT":
            errors.append(f"Claim {claim.claim_id}: target_column_id must be 'OUT'")
        for ref in claim.evidence_refs:
            if ref not in public_evidence_ids:
                errors.append(
                    f"Claim {claim.claim_id}: unknown same-step evidence_ref '{ref}'"
                )

    for hyp in output.operation_hypotheses:
        if hyp.anchor_claim_id not in claim_set:
            errors.append(
                f"Hypothesis {hyp.hypothesis_id}: anchor_claim_id '{hyp.anchor_claim_id}' not found"
            )
        for ref in hyp.evidence_refs:
            if ref not in public_evidence_ids:
                errors.append(
                    f"Hypothesis {hyp.hypothesis_id}: unknown same-step evidence_ref '{ref}'"
                )

    for seed in output.candidate_seeds:
        if seed.seed_kind == "hypothesis_derived" and not seed.hypothesis_refs:
            errors.append(
                f"Seed {seed.seed_id}: hypothesis_derived seed must have hypothesis_refs"
            )
        for ref in seed.hypothesis_refs:
            if ref not in hyp_set:
                errors.append(f"Seed {seed.seed_id}: hypothesis_ref '{ref}' not found")
        for ref in seed.observation_refs:
            if (
                ref not in public_evidence_ids
                and ref not in claim_set
                and ref not in hyp_set
            ):
                errors.append(
                    f"Seed {seed.seed_id}: unknown same-step observation_ref '{ref}'"
                )
        operator_error = _validate_expression_operator_match(
            seed.operator, seed.expression
        )
        if operator_error is not None:
            errors.append(f"Seed {seed.seed_id}: {operator_error}")
        errors.extend(
            f"Seed {seed.seed_id}: {message}"
            for message in validate_expression_for_step(seed.expression, step)
        )
        if columns is not None:
            errors.extend(
                f"Seed {seed.seed_id}: {message}"
                for message in validate_expression_sources_for_step(
                    seed.expression,
                    step,
                    columns,
                )
            )
    return errors


def validate_candidates(
    output: CandidateOutput,
    observation: ObservationOutput,
    *,
    columns: dict[str, list[str]] | None = None,
) -> list[str]:
    errors: list[str] = []
    if output.step_id != observation.step_id:
        errors.append(
            f"CandidateOutput step_id '{output.step_id}' != ObservationOutput step_id '{observation.step_id}'"
        )
    step = parse_step_id(observation.step_id)
    valid_seed_ids = {seed.seed_id for seed in observation.candidate_seeds}
    valid_observation_refs = {
        *[claim.claim_id for claim in observation.pattern_claims],
        *[hyp.hypothesis_id for hyp in observation.operation_hypotheses],
        *[record.pattern_id for record in observation.detector_records],
        *[record.relation_id for record in observation.relation_records],
    }
    valid_candidate_refs = {
        *[record.pattern_id for record in output.candidate_pattern_records],
        *[record.relation_id for record in output.candidate_relation_records],
    }
    candidate_ref_owners = {
        **{
            record.pattern_id: record.candidate_id
            for record in output.candidate_pattern_records
        },
        **{
            record.relation_id: record.candidate_id
            for record in output.candidate_relation_records
        },
    }

    errors.extend(
        _check_unique(
            [record.pattern_id for record in output.candidate_pattern_records],
            "candidate_pattern_id",
        )
    )
    errors.extend(
        _check_unique(
            [record.relation_id for record in output.candidate_relation_records],
            "candidate_relation_id",
        )
    )

    seen_ids: set[str] = set()
    for candidate in output.candidates:
        if candidate.candidate_id in seen_ids:
            errors.append(f"Duplicate candidate_id: {candidate.candidate_id}")
        seen_ids.add(candidate.candidate_id)
        if not candidate.seed_refs:
            errors.append(
                f"Candidate {candidate.candidate_id}: seed_refs must be non-empty"
            )
        for ref in candidate.seed_refs:
            if ref not in valid_seed_ids:
                errors.append(
                    f"Candidate {candidate.candidate_id}: seed_ref '{ref}' not found in observation seeds"
                )
        for ref in candidate.observation_refs:
            if ref not in valid_observation_refs:
                errors.append(
                    f"Candidate {candidate.candidate_id}: unknown same-step observation_ref '{ref}'"
                )
        for ref in candidate.candidate_refs:
            if ref not in valid_candidate_refs:
                errors.append(
                    f"Candidate {candidate.candidate_id}: unknown same-step candidate_ref '{ref}'"
                )
            elif candidate_ref_owners[ref] != candidate.candidate_id:
                errors.append(
                    f"Candidate {candidate.candidate_id}: candidate_ref '{ref}' belongs to '{candidate_ref_owners[ref]}'"
                )
        errors.extend(
            f"Candidate {candidate.candidate_id}: {message}"
            for message in validate_expression_for_step(candidate.expression, step)
        )
        if columns is not None:
            errors.extend(
                f"Candidate {candidate.candidate_id}: {message}"
                for message in validate_expression_sources_for_step(
                    candidate.expression,
                    step,
                    columns,
                )
            )

    valid_candidate_ids = {candidate.candidate_id for candidate in output.candidates}
    for record in output.candidate_pattern_records:
        if record.candidate_id not in valid_candidate_ids:
            errors.append(
                f"Candidate pattern {record.pattern_id}: candidate_id '{record.candidate_id}' not found"
            )
    for record in output.candidate_relation_records:
        if record.candidate_id not in valid_candidate_ids:
            errors.append(
                f"Candidate relation {record.relation_id}: candidate_id '{record.candidate_id}' not found"
            )
    return errors


def validate_deduction(
    output: DeductionOutput,
    candidate_output: CandidateOutput,
    observation: ObservationOutput,
) -> list[str]:
    errors: list[str] = []
    if output.step_id != candidate_output.step_id:
        errors.append(
            f"DeductionOutput step_id '{output.step_id}' != CandidateOutput step_id '{candidate_output.step_id}'"
        )
    shown_ids = [candidate.candidate_id for candidate in candidate_output.candidates]
    shown_set = set(shown_ids)
    valid_observation_refs = {
        *[claim.claim_id for claim in observation.pattern_claims],
        *[hyp.hypothesis_id for hyp in observation.operation_hypotheses],
        *[record.pattern_id for record in observation.detector_records],
        *[record.relation_id for record in observation.relation_records],
    }
    valid_candidate_refs = {
        *[record.pattern_id for record in candidate_output.candidate_pattern_records],
        *[record.relation_id for record in candidate_output.candidate_relation_records],
    }
    materialized = set(output.materialized_candidate_ids)
    rejected = set(output.rejected_candidate_ids)
    if materialized & rejected:
        errors.append(
            f"Candidates in both materialized and rejected: {materialized & rejected}"
        )
    if materialized | rejected != shown_set:
        missing = shown_set - (materialized | rejected)
        extra = (materialized | rejected) - shown_set
        if missing:
            errors.append(f"Shown candidates missing decisions: {sorted(missing)}")
        if extra:
            errors.append(f"Unknown decided candidates: {sorted(extra)}")
    if [decision.candidate_id for decision in output.candidate_decisions] != shown_ids:
        errors.append("candidate_decisions must preserve shown candidate order")
    if (
        not output.symbolic_justification.observation_refs
        and not output.symbolic_justification.candidate_refs
    ):
        errors.append("symbolic_justification must carry real lineage refs")
    errors.extend(
        _check_unique(
            [decision.decision_id for decision in output.candidate_decisions],
            "decision_id",
        )
    )
    errors.extend(
        _check_unique(
            [group.group_id for group in output.materialization_groups],
            "group_id",
        )
    )
    for decision in output.candidate_decisions:
        for ref in decision.observation_refs:
            if ref not in valid_observation_refs:
                errors.append(
                    f"Decision {decision.decision_id}: unknown same-step observation_ref '{ref}'"
                )
        for ref in decision.candidate_refs:
            if ref not in valid_candidate_refs:
                errors.append(
                    f"Decision {decision.decision_id}: unknown same-step candidate_ref '{ref}'"
                )
    for group in output.materialization_groups:
        for candidate_id in group.candidate_ids:
            if candidate_id not in materialized:
                errors.append(
                    f"Materialization group {group.group_id} references non-materialized candidate '{candidate_id}'"
                )
        for ref in group.observation_refs:
            if ref not in valid_observation_refs:
                errors.append(
                    f"Materialization group {group.group_id}: unknown same-step observation_ref '{ref}'"
                )
        for ref in group.candidate_refs:
            if ref not in valid_candidate_refs:
                errors.append(
                    f"Materialization group {group.group_id}: unknown same-step candidate_ref '{ref}'"
                )
    for ref in output.symbolic_justification.observation_refs:
        if ref not in valid_observation_refs:
            errors.append(
                f"symbolic_justification: unknown same-step observation_ref '{ref}'"
            )
    for ref in output.symbolic_justification.candidate_refs:
        if ref not in valid_candidate_refs:
            errors.append(
                f"symbolic_justification: unknown same-step candidate_ref '{ref}'"
            )
    return errors
