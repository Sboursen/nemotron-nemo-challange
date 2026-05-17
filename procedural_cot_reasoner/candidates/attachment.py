"""Seed-first attachment policy.

Implements the seed-first attachment ladder from companion_spec.md:
1. Start from seed_refs
2. Build seed-closure observation_refs
3. Compute candidate-local CP*/CR*
4. Bounded augmentation against same-step public claims/hypotheses
"""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import ObservationOutput


def build_observation_refs(
    *,
    seed_refs: list[str],
    observation: ObservationOutput,
) -> list[str]:
    """Build the seed-closure observation_refs from seed_refs.

    Walks through seeds → hypotheses → claims → evidence_refs to build
    the full set of valid observation references.
    """
    obs_refs: set[str] = set()

    # Index observation data
    claim_map = {c.claim_id: c for c in observation.pattern_claims}
    hyp_map = {h.hypothesis_id: h for h in observation.operation_hypotheses}
    seed_map = {s.seed_id: s for s in observation.candidate_seeds}

    # Start from seeds
    for seed_id in seed_refs:
        seed = seed_map.get(seed_id)
        if seed is None:
            continue

        # Add all observation_refs from the seed itself
        obs_refs.update(seed.observation_refs)

        # Walk hypothesis chain
        for hyp_ref in seed.hypothesis_refs:
            obs_refs.add(hyp_ref)
            hyp = hyp_map.get(hyp_ref)
            if hyp:
                obs_refs.add(hyp.anchor_claim_id)
                obs_refs.update(hyp.evidence_refs)
                claim = claim_map.get(hyp.anchor_claim_id)
                if claim:
                    obs_refs.update(claim.evidence_refs)

    # Filter to valid observation ref namespaces only
    valid_refs = [r for r in obs_refs if ids.is_valid_observation_ref(r)]
    return sorted(valid_refs, key=ids.sort_ref_key)


def augment_refs_from_shared_claims(
    *,
    current_refs: list[str],
    observation: ObservationOutput,
    max_augmented: int = 6,
) -> list[str]:
    """Bounded augmentation: add refs from claims that share supported rows.

    Stays bounded to prevent explosion.
    """
    if len(current_refs) >= max_augmented:
        return current_refs

    ref_set = set(current_refs)

    # Find rows supported by current refs
    supported_rows: set[str] = set()
    for claim in observation.pattern_claims:
        if claim.claim_id in ref_set:
            supported_rows.update(claim.supported_rows)

    # Find additional claims with overlapping rows
    for claim in observation.pattern_claims:
        if claim.claim_id in ref_set:
            continue
        claim_rows = set(claim.supported_rows)
        if claim_rows & supported_rows:
            ref_set.add(claim.claim_id)
            ref_set.update(claim.evidence_refs)
            if len(ref_set) >= max_augmented:
                break

    valid_refs = [r for r in ref_set if ids.is_valid_observation_ref(r)]
    return sorted(valid_refs, key=ids.sort_ref_key)[:max_augmented]
