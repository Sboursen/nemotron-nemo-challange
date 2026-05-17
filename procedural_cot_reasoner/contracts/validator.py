"""Validates ObservationOutput, CandidateOutput, and DeductionOutput.

Checks frozen invariants from companion_spec.md:
- ID namespace rules
- Step legality via core.step_rules
- Cross-schema invariants
- Ref namespace restrictions
- Shown-order preservation
"""

from __future__ import annotations

from ..core.step_rules import parse_step_id, is_legal_operator_for_step
from . import ids
from .schemas import (
    CandidateOutput,
    CandidateSeed,
    DeductionOutput,
    ObservationOutput,
)


def validate_observation(output: ObservationOutput) -> list[str]:
    """Validate an ObservationOutput against companion_spec invariants.

    Returns a list of error strings (empty if valid).
    """
    errors: list[str] = []

    # step_id format
    if not ids.is_valid_step_id(output.step_id):
        errors.append(f"Invalid step_id: {output.step_id}")
        return errors

    step = parse_step_id(output.step_id)

    # step_kind must match step_id
    expected_kind = step.step_kind
    if output.step_kind != expected_kind:
        errors.append(
            f"step_kind '{output.step_kind}' does not match "
            f"step_id '{output.step_id}' (expected '{expected_kind}')"
        )

    # Required sections
    if output.pattern_claims is None:
        errors.append("pattern_claims is required")
    if output.operation_hypotheses is None:
        errors.append("operation_hypotheses is required")
    if output.candidate_seeds is None:
        errors.append("candidate_seeds is required")

    # Unique claim IDs
    claim_ids = set()
    for claim in output.pattern_claims:
        if not ids.is_valid_claim_id(claim.claim_id):
            errors.append(f"Invalid claim_id: {claim.claim_id}")
        if claim.claim_id in claim_ids:
            errors.append(f"Duplicate claim_id: {claim.claim_id}")
        claim_ids.add(claim.claim_id)

        # claim_kind validation
        if claim.claim_kind not in ("unary_transform", "interaction_pattern"):
            errors.append(f"Invalid claim_kind: {claim.claim_kind}")

        # target_column_id must be OUT
        if claim.target_column_id != "OUT":
            errors.append(
                f"Claim {claim.claim_id}: target_column_id must be 'OUT', "
                f"got '{claim.target_column_id}'"
            )

        # evidence_refs must be P* or R*
        for ref in claim.evidence_refs:
            if not (ids.is_valid_pattern_id(ref) or ids.is_valid_relation_id(ref)):
                errors.append(
                    f"Claim {claim.claim_id}: invalid evidence_ref '{ref}' "
                    f"(must be P* or R*)"
                )

    # Unique hypothesis IDs
    hyp_ids = set()
    for hyp in output.operation_hypotheses:
        if not ids.is_valid_hypothesis_id(hyp.hypothesis_id):
            errors.append(f"Invalid hypothesis_id: {hyp.hypothesis_id}")
        if hyp.hypothesis_id in hyp_ids:
            errors.append(f"Duplicate hypothesis_id: {hyp.hypothesis_id}")
        hyp_ids.add(hyp.hypothesis_id)

        # anchor_claim_id must exist
        if hyp.anchor_claim_id not in claim_ids:
            errors.append(
                f"Hypothesis {hyp.hypothesis_id}: anchor_claim_id "
                f"'{hyp.anchor_claim_id}' not found in claims"
            )

        # evidence_refs must be P* or R*
        for ref in hyp.evidence_refs:
            if not (ids.is_valid_pattern_id(ref) or ids.is_valid_relation_id(ref)):
                errors.append(
                    f"Hypothesis {hyp.hypothesis_id}: invalid evidence_ref "
                    f"'{ref}' (must be P* or R*)"
                )

    # Seed validation
    seed_ids = set()
    for seed in output.candidate_seeds:
        if not ids.is_valid_seed_id(seed.seed_id):
            errors.append(f"Invalid seed_id: {seed.seed_id}")
        if seed.seed_id in seed_ids:
            errors.append(f"Duplicate seed_id: {seed.seed_id}")
        seed_ids.add(seed.seed_id)

        # seed_kind
        if seed.seed_kind not in ("hypothesis_derived", "coverage"):
            errors.append(f"Seed {seed.seed_id}: invalid seed_kind '{seed.seed_kind}'")

        # hypothesis_derived must have hypothesis_refs
        if seed.seed_kind == "hypothesis_derived" and not seed.hypothesis_refs:
            errors.append(
                f"Seed {seed.seed_id}: hypothesis_derived seed must have "
                f"at least one hypothesis_ref"
            )

        # hypothesis_refs must reference valid hypotheses
        for ref in seed.hypothesis_refs:
            if ref not in hyp_ids:
                errors.append(f"Seed {seed.seed_id}: hypothesis_ref '{ref}' not found")

        # Step legality for expression operator
        expr_errors = _validate_seed_expression(seed, step)
        errors.extend(expr_errors)

    return errors


def _validate_seed_expression(seed: CandidateSeed, step) -> list[str]:
    """Validate seed expression operator against step rules."""
    errors = []
    if not is_legal_operator_for_step(seed.operator, step):
        errors.append(
            f"Seed {seed.seed_id}: operator '{seed.operator}' is not legal "
            f"for {step.step_id}"
        )
    return errors


def validate_candidates(
    output: CandidateOutput,
    observation: ObservationOutput,
) -> list[str]:
    """Validate a CandidateOutput against companion_spec invariants."""
    errors: list[str] = []

    # step_id must match
    if output.step_id != observation.step_id:
        errors.append(
            f"CandidateOutput step_id '{output.step_id}' != "
            f"ObservationOutput step_id '{observation.step_id}'"
        )

    # Collect valid seed and observation IDs
    valid_seed_ids = {s.seed_id for s in observation.candidate_seeds}
    valid_obs_ids = set()
    for c in observation.pattern_claims:
        valid_obs_ids.add(c.claim_id)
    for h in observation.operation_hypotheses:
        valid_obs_ids.add(h.hypothesis_id)
    for c in observation.pattern_claims:
        valid_obs_ids.update(c.evidence_refs)
    for h in observation.operation_hypotheses:
        valid_obs_ids.update(h.evidence_refs)

    # Validate each candidate
    seen_ids = set()
    for cand in output.candidates:
        if not ids.is_valid_candidate_id(cand.candidate_id):
            errors.append(f"Invalid candidate_id: {cand.candidate_id}")
        if cand.candidate_id in seen_ids:
            errors.append(f"Duplicate candidate_id: {cand.candidate_id}")
        seen_ids.add(cand.candidate_id)

        # seed_refs must be non-empty and valid
        if not cand.seed_refs:
            errors.append(f"Candidate {cand.candidate_id}: seed_refs must be non-empty")
        for ref in cand.seed_refs:
            if ref not in valid_seed_ids:
                errors.append(
                    f"Candidate {cand.candidate_id}: seed_ref '{ref}' "
                    f"not found in observation seeds"
                )

        # observation_refs must be valid observation IDs
        for ref in cand.observation_refs:
            if not ids.is_valid_observation_ref(ref):
                errors.append(
                    f"Candidate {cand.candidate_id}: invalid observation_ref "
                    f"'{ref}' (must be C*, H*, P*, or R*)"
                )

        # candidate_refs must be CP* or CR*
        for ref in cand.candidate_refs:
            if not ids.is_valid_candidate_ref(ref):
                errors.append(
                    f"Candidate {cand.candidate_id}: invalid candidate_ref "
                    f"'{ref}' (must be CP* or CR*)"
                )

    return errors


def validate_deduction(
    output: DeductionOutput,
    candidate_output: CandidateOutput,
) -> list[str]:
    """Validate a DeductionOutput against companion_spec invariants."""
    errors: list[str] = []

    # step_id must match
    if output.step_id != candidate_output.step_id:
        errors.append(
            f"DeductionOutput step_id '{output.step_id}' != "
            f"CandidateOutput step_id '{candidate_output.step_id}'"
        )

    # Collect shown candidate IDs in order
    shown_ids = [c.candidate_id for c in candidate_output.candidates]
    shown_set = set(shown_ids)

    # Every shown candidate must appear in exactly one of materialized or rejected
    mat_set = set(output.materialized_candidate_ids)
    rej_set = set(output.rejected_candidate_ids)
    all_decided = mat_set | rej_set

    if mat_set & rej_set:
        errors.append(
            f"Candidates in both materialized and rejected: {mat_set & rej_set}"
        )

    for cid in shown_ids:
        if cid not in all_decided:
            errors.append(f"Shown candidate '{cid}' not in any decision list")

    for cid in all_decided:
        if cid not in shown_set:
            errors.append(f"Decided candidate '{cid}' not in shown candidates")

    # candidate_decisions must be in shown order
    if len(output.candidate_decisions) != len(shown_ids):
        errors.append(
            f"candidate_decisions length {len(output.candidate_decisions)} "
            f"!= shown candidates {len(shown_ids)}"
        )
    else:
        for i, dec in enumerate(output.candidate_decisions):
            if dec.candidate_id != shown_ids[i]:
                errors.append(
                    f"candidate_decisions[{i}].candidate_id = "
                    f"'{dec.candidate_id}' but expected '{shown_ids[i]}' "
                    f"(shown order)"
                )

    # Decision IDs must be unique
    dec_ids = set()
    for dec in output.candidate_decisions:
        if not ids.is_valid_decision_id(dec.decision_id):
            errors.append(f"Invalid decision_id: {dec.decision_id}")
        if dec.decision_id in dec_ids:
            errors.append(f"Duplicate decision_id: {dec.decision_id}")
        dec_ids.add(dec.decision_id)

        # decision enum
        if dec.decision not in ("materialize", "reject"):
            errors.append(f"Invalid decision: {dec.decision}")

    # Group IDs must be unique
    group_ids = set()
    for group in output.materialization_groups:
        if not ids.is_valid_group_id(group.group_id):
            errors.append(f"Invalid group_id: {group.group_id}")
        if group.group_id in group_ids:
            errors.append(f"Duplicate group_id: {group.group_id}")
        group_ids.add(group.group_id)

    # symbolic_justification required
    if output.symbolic_justification is None:
        errors.append("symbolic_justification is required")

    return errors
