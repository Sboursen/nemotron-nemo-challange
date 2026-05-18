"""Seed-first public attachment helpers."""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import ObservationOutput
from ..core.expressions import parse_expression


def _candidate_signature(expression: str) -> tuple[str | None, int | None, set[str]]:
    try:
        parsed = parse_expression(expression)
    except ValueError:
        return None, None, set()
    family_map = {
        "NOT": "invert",
        "SHL": "shift_left",
        "SHR": "shift_right",
        "ROTL": "rotate_left",
        "XOR": "xor",
        "AND": "and",
        "OR": "or",
        "MAJ": "maj",
        "CHOICE": "choice",
    }
    qualifiers: set[str] = set()
    if parsed.negated:
        qualifiers.add("negated")
    return family_map.get(parsed.base_operator), parsed.amount, qualifiers


def _has_row_overlap(
    supported_rows: list[str], excluded_rows: list[str], candidate_rows: set[str]
) -> bool:
    return bool((set(supported_rows) | set(excluded_rows)) & candidate_rows)


def _is_hypothesis_compatible(
    *,
    hypothesis,
    candidate_family: str | None,
    candidate_amount: int | None,
    candidate_qualifiers: set[str],
) -> bool:
    if candidate_family is None or hypothesis.primary_family != candidate_family:
        return False
    if (
        hypothesis.parameter_hint is not None
        and hypothesis.parameter_hint.value != candidate_amount
    ):
        return False
    hypothesis_qualifiers = set(hypothesis.qualifiers)
    if ("negated" in hypothesis_qualifiers) != ("negated" in candidate_qualifiers):
        return False
    return True


def build_observation_refs(
    *, seed_refs: list[str], observation: ObservationOutput
) -> list[str]:
    ref_set: set[str] = set()
    claim_map = {claim.claim_id: claim for claim in observation.pattern_claims}
    hypothesis_map = {
        hypothesis.hypothesis_id: hypothesis
        for hypothesis in observation.operation_hypotheses
    }
    seed_map = {seed.seed_id: seed for seed in observation.candidate_seeds}
    for seed_id in seed_refs:
        seed = seed_map.get(seed_id)
        if seed is None:
            continue
        ref_set.update(seed.observation_refs)
        for hypothesis_id in seed.hypothesis_refs:
            hypothesis = hypothesis_map.get(hypothesis_id)
            if hypothesis is None:
                continue
            ref_set.add(hypothesis_id)
            ref_set.add(hypothesis.anchor_claim_id)
            ref_set.update(hypothesis.evidence_refs)
            claim = claim_map.get(hypothesis.anchor_claim_id)
            if claim is not None:
                ref_set.update(claim.evidence_refs)
    valid = [ref for ref in ref_set if ids.is_valid_observation_ref(ref)]
    return sorted(valid, key=ids.sort_ref_key)


def augment_refs_from_shared_claims(
    *,
    current_refs: list[str],
    observation: ObservationOutput,
    source_column_ids: list[str],
    expression: str,
    matched_rows: list[str],
    excluded_rows: list[str],
    max_augmented: int = 8,
) -> list[str]:
    ref_set = set(current_refs)
    attached_claims = {ref for ref in current_refs if ids.get_ref_namespace(ref) == "C"}
    candidate_rows = set(matched_rows) | set(excluded_rows)
    candidate_family, candidate_amount, candidate_qualifiers = _candidate_signature(
        expression
    )
    source_columns = set(source_column_ids)
    hypotheses_by_claim: dict[str, list] = {}
    for hypothesis in observation.operation_hypotheses:
        hypotheses_by_claim.setdefault(hypothesis.anchor_claim_id, []).append(
            hypothesis
        )

    augmented_count = 0
    for claim in observation.pattern_claims:
        if claim.claim_id in attached_claims:
            continue
        if not set(claim.source_column_ids).issubset(source_columns):
            continue
        if not _has_row_overlap(
            claim.supported_rows, claim.excluded_rows, candidate_rows
        ):
            continue

        compatible_hypotheses = []
        for hypothesis in hypotheses_by_claim.get(claim.claim_id, []):
            if not _has_row_overlap(
                hypothesis.supported_rows, hypothesis.excluded_rows, candidate_rows
            ):
                continue
            if not _is_hypothesis_compatible(
                hypothesis=hypothesis,
                candidate_family=candidate_family,
                candidate_amount=candidate_amount,
                candidate_qualifiers=candidate_qualifiers,
            ):
                continue
            compatible_hypotheses.append(hypothesis)

        if not compatible_hypotheses:
            continue

        refs_to_add = [claim.claim_id, *claim.evidence_refs]
        for hypothesis in compatible_hypotheses:
            refs_to_add.extend([hypothesis.hypothesis_id, *hypothesis.evidence_refs])

        for ref in sorted(set(refs_to_add), key=ids.sort_ref_key):
            if ref in ref_set:
                continue
            ref_set.add(ref)
            augmented_count += 1
            if augmented_count >= max_augmented:
                break
        if augmented_count >= max_augmented:
            break
    valid = [ref for ref in ref_set if ids.is_valid_observation_ref(ref)]
    return sorted(valid, key=ids.sort_ref_key)
