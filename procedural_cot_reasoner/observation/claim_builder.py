"""Step-2+ claim grouping from detector records.

Implements frozen merge templates from companion_spec.md:
- XOR-like: follow + invert
- AND-like: force_zero + follow
- OR-like: follow + force_one
- CHOICE-like: selector_split standalone
- MAJ-like: consensus standalone
"""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import (
    DetectorRecord,
    OperationHypothesis,
    PatternClaim,
    RelationRecord,
)
from .analysis import SeedDraft


def _detector_signature(det: DetectorRecord) -> tuple:
    """Normalized detector signature for grouping."""
    if det.pattern_type == "conditional_follow_pattern":
        return (
            "follow",
            det.condition_column_id,
            det.condition_value,
            det.reference_column_id,
        )
    if det.pattern_type == "conditional_invert_pattern":
        return (
            "invert",
            det.condition_column_id,
            det.condition_value,
            det.reference_column_id,
        )
    if det.pattern_type == "conditional_force_zero_pattern":
        return ("force_zero", det.condition_column_id, det.condition_value)
    if det.pattern_type == "conditional_force_one_pattern":
        return ("force_one", det.condition_column_id, det.condition_value)
    if det.pattern_type == "selector_split_pattern":
        return (
            "selector",
            det.selector_column_id,
            det.true_source_column_id,
            det.false_source_column_id,
        )
    if det.pattern_type == "consensus_pattern":
        return ("consensus", tuple(sorted(det.consensus_column_ids or [])))
    return ("unknown",)


def _find_complementary_pair(
    detectors: list[DetectorRecord],
) -> list[tuple[DetectorRecord, DetectorRecord, str]]:
    """Find complementary detector pairs for merge templates.

    Returns list of (det_a, det_b, family) tuples.
    """
    pairs: list[tuple[DetectorRecord, DetectorRecord, str]] = []
    used = set()

    # Index by (condition_column, reference_column)
    follows: dict[tuple, list[DetectorRecord]] = {}
    inverts: dict[tuple, list[DetectorRecord]] = {}
    force_zeros: dict[tuple, list[DetectorRecord]] = {}
    force_ones: dict[tuple, list[DetectorRecord]] = {}

    for det in detectors:
        if det.pattern_type == "conditional_follow_pattern":
            key = (det.condition_column_id, det.reference_column_id)
            follows.setdefault(key, []).append(det)
        elif det.pattern_type == "conditional_invert_pattern":
            key = (det.condition_column_id, det.reference_column_id)
            inverts.setdefault(key, []).append(det)
        elif det.pattern_type == "conditional_force_zero_pattern":
            key = (det.condition_column_id,)
            force_zeros.setdefault(key, []).append(det)
        elif det.pattern_type == "conditional_force_one_pattern":
            key = (det.condition_column_id,)
            force_ones.setdefault(key, []).append(det)

    # XOR-like: follow(cond=X) + invert(cond=1-X) on same condition/reference
    for key, follow_list in follows.items():
        if key in inverts:
            for f in follow_list:
                for inv in inverts[key]:
                    if (
                        f.condition_value != inv.condition_value
                        and f.pattern_id not in used
                        and inv.pattern_id not in used
                    ):
                        pairs.append((f, inv, "xor"))
                        used.add(f.pattern_id)
                        used.add(inv.pattern_id)

    # AND-like: force_zero(cond=X) + follow(cond=1-X)
    for (cond_col,), fz_list in force_zeros.items():
        for key, follow_list in follows.items():
            if key[0] == cond_col:
                for fz in fz_list:
                    for f in follow_list:
                        if (
                            fz.condition_value != f.condition_value
                            and fz.pattern_id not in used
                            and f.pattern_id not in used
                        ):
                            pairs.append((fz, f, "and"))
                            used.add(fz.pattern_id)
                            used.add(f.pattern_id)

    # OR-like: follow(cond=X) + force_one(cond=1-X)
    for (cond_col,), fo_list in force_ones.items():
        for key, follow_list in follows.items():
            if key[0] == cond_col:
                for fo in fo_list:
                    for f in follow_list:
                        if (
                            fo.condition_value != f.condition_value
                            and fo.pattern_id not in used
                            and f.pattern_id not in used
                        ):
                            pairs.append((f, fo, "or"))
                            used.add(fo.pattern_id)
                            used.add(f.pattern_id)

    return pairs


def _recompute_grouped_rows(
    detectors: list[DetectorRecord],
) -> tuple[list[str], list[str]]:
    """Recompute grouped claim rows from branch applicability."""

    all_rows = sorted(
        {
            *(row_id for detector in detectors for row_id in detector.supported_rows),
            *(row_id for detector in detectors for row_id in detector.excluded_rows),
        },
        key=lambda row_id: int(row_id.split("_")[-1]),
    )
    supported_rows: list[str] = []
    excluded_rows: list[str] = []
    for row_id in all_rows:
        support_votes = 0
        exclusion_votes = 0
        for detector in detectors:
            if row_id in detector.supported_rows:
                support_votes += 1
            elif row_id in detector.excluded_rows:
                exclusion_votes += 1

        if support_votes and not exclusion_votes:
            supported_rows.append(row_id)
        elif exclusion_votes and not support_votes:
            excluded_rows.append(row_id)

    return supported_rows, excluded_rows


def _direct_binary_seed_columns(
    family: str,
    det_a: DetectorRecord,
    det_b: DetectorRecord,
) -> list[str] | None:
    """Return direct public binary seed columns when detector direction permits it.

    V1 does not synthesize unary wrappers such as NOT(condition) to force Boolean
    duals into direct AND/OR/XOR seeds. Non-direct bundles still produce public
    claims and hypotheses, but coverage fallback must carry any exact private
    candidate that cannot be represented honestly by a direct public expression.
    """

    detectors = (det_a, det_b)
    condition_columns = {det.condition_column_id for det in detectors}
    if len(condition_columns) != 1:
        return None
    condition_column = next(iter(condition_columns))
    if condition_column is None:
        return None

    reference_columns = {
        det.reference_column_id for det in detectors if det.reference_column_id
    }
    if len(reference_columns) != 1:
        return None
    reference_column = next(iter(reference_columns))

    by_type = {det.pattern_type: det for det in detectors}
    if family == "xor":
        follow = by_type.get("conditional_follow_pattern")
        invert = by_type.get("conditional_invert_pattern")
        if (
            follow
            and invert
            and follow.condition_value == 0
            and invert.condition_value == 1
        ):
            return [reference_column, condition_column]
        return None
    if family == "and":
        force_zero = by_type.get("conditional_force_zero_pattern")
        follow = by_type.get("conditional_follow_pattern")
        if (
            force_zero
            and follow
            and force_zero.condition_value == 0
            and follow.condition_value == 1
        ):
            return [reference_column, condition_column]
        return None
    if family == "or":
        follow = by_type.get("conditional_follow_pattern")
        force_one = by_type.get("conditional_force_one_pattern")
        if (
            follow
            and force_one
            and follow.condition_value == 0
            and force_one.condition_value == 1
        ):
            return [reference_column, condition_column]
        return None
    return None


def build_step2_claims(
    detectors: list[DetectorRecord],
    *,
    relation_records: list[RelationRecord] | None = None,
    claim_start: int = 1,
    hyp_start: int = 1,
) -> tuple[list[PatternClaim], list[OperationHypothesis], list[SeedDraft]]:
    """Build Step-2+ claims, hypotheses, and seeds from detector records.

    Construction priority per companion_spec:
    1. selector_split claims
    2. consensus claims
    3. two-branch conditional bundles
    4. leftover singleton detectors
    """
    claims: list[PatternClaim] = []
    hypotheses: list[OperationHypothesis] = []
    seeds: list[SeedDraft] = []
    relation_records = relation_records or []

    claim_counter = claim_start
    hyp_counter = hyp_start
    used_detector_ids: set[str] = set()

    def related_relation_ids(source_column_ids: list[str]) -> list[str]:
        source_set = set(source_column_ids)
        return [
            relation.relation_id
            for relation in relation_records
            if set(relation.source_column_ids).issubset(source_set)
        ]

    # 1. Selector-split claims (CHOICE-like)
    for det in detectors:
        if (
            det.pattern_type == "selector_split_pattern"
            and det.pattern_id not in used_detector_ids
        ):
            claim_id = ids.make_claim_id(claim_counter)
            claim_counter += 1
            used_detector_ids.add(det.pattern_id)

            claim = PatternClaim(
                claim_id=claim_id,
                claim_kind="interaction_pattern",
                evidence_refs=[
                    det.pattern_id,
                    *related_relation_ids(det.source_column_ids),
                ],
                source_column_ids=det.source_column_ids,
                target_column_id="OUT",
                supported_rows=det.supported_rows,
                excluded_rows=det.excluded_rows,
                matched_examples=[],
                excluded_examples=[],
                claim_summary=(
                    f"{det.selector_column_id} behaves like a selector routing "
                    f"OUT toward {det.true_source_column_id} or "
                    f"{det.false_source_column_id}"
                ),
                search_hint="prefer selector-controlled composition families",
            )
            claims.append(claim)

            hyp_id = ids.make_hypothesis_id(hyp_counter)
            hyp_counter += 1
            hyp = OperationHypothesis(
                hypothesis_id=hyp_id,
                anchor_claim_id=claim_id,
                name="choice-like",
                primary_family="choice",
                qualifiers=["selector_controlled"],
                parameter_hint=None,
                evidence_refs=claim.evidence_refs,
                supported_rows=det.supported_rows,
                excluded_rows=det.excluded_rows,
                matched_examples=[],
                excluded_examples=[],
                transformation_note="selector-controlled branch split points to CHOICE",
                search_hint=(
                    f"instantiate CHOICE over {det.selector_column_id}, "
                    f"{det.true_source_column_id}, {det.false_source_column_id}"
                ),
            )
            hypotheses.append(hyp)

            src_cols = [
                det.selector_column_id,
                det.true_source_column_id,
                det.false_source_column_id,
            ]
            seeds.append(
                SeedDraft(
                    seed_kind="hypothesis_derived",
                    inclusion_basis="mechanism",
                    hypothesis_refs=[hyp_id],
                    observation_refs=[claim_id, hyp_id, *claim.evidence_refs],
                    operator="CHOICE",
                    arity=3,
                    source_column_ids=src_cols,
                    expression=f"CHOICE({','.join(src_cols)})",
                    supported_rows=det.supported_rows,
                    excluded_rows=det.excluded_rows,
                )
            )

    # 2. Consensus claims (MAJ-like)
    for det in detectors:
        if (
            det.pattern_type == "consensus_pattern"
            and det.pattern_id not in used_detector_ids
        ):
            claim_id = ids.make_claim_id(claim_counter)
            claim_counter += 1
            used_detector_ids.add(det.pattern_id)

            consensus_cols = det.consensus_column_ids or det.source_column_ids
            claim = PatternClaim(
                claim_id=claim_id,
                claim_kind="interaction_pattern",
                evidence_refs=[
                    det.pattern_id,
                    *related_relation_ids(det.source_column_ids),
                ],
                source_column_ids=det.source_column_ids,
                target_column_id="OUT",
                supported_rows=det.supported_rows,
                excluded_rows=det.excluded_rows,
                matched_examples=[],
                excluded_examples=[],
                claim_summary=(
                    f"when two of {', '.join(consensus_cols)} agree, "
                    f"OUT tends to follow that consensus"
                ),
                search_hint="prefer consensus-driven composition families",
            )
            claims.append(claim)

            hyp_id = ids.make_hypothesis_id(hyp_counter)
            hyp_counter += 1
            hyp = OperationHypothesis(
                hypothesis_id=hyp_id,
                anchor_claim_id=claim_id,
                name="maj-like",
                primary_family="maj",
                qualifiers=["consensus_driven"],
                parameter_hint=None,
                evidence_refs=claim.evidence_refs,
                supported_rows=det.supported_rows,
                excluded_rows=det.excluded_rows,
                matched_examples=[],
                excluded_examples=[],
                transformation_note="agreement-driven output points to MAJ",
                search_hint=f"instantiate MAJ over {', '.join(consensus_cols)}",
            )
            hypotheses.append(hyp)

            seeds.append(
                SeedDraft(
                    seed_kind="hypothesis_derived",
                    inclusion_basis="mechanism",
                    hypothesis_refs=[hyp_id],
                    observation_refs=[claim_id, hyp_id, *claim.evidence_refs],
                    operator="MAJ",
                    arity=3,
                    source_column_ids=list(consensus_cols),
                    expression=f"MAJ({','.join(consensus_cols)})",
                    supported_rows=det.supported_rows,
                    excluded_rows=det.excluded_rows,
                )
            )

    # 3. Two-branch conditional bundles
    remaining_dets = [d for d in detectors if d.pattern_id not in used_detector_ids]
    comp_pairs = _find_complementary_pair(remaining_dets)

    for det_a, det_b, family in comp_pairs:
        used_detector_ids.add(det_a.pattern_id)
        used_detector_ids.add(det_b.pattern_id)

        claim_id = ids.make_claim_id(claim_counter)
        claim_counter += 1

        supported_rows, excluded_rows = _recompute_grouped_rows([det_a, det_b])

        # Determine source columns
        src_cols_set = set(det_a.source_column_ids) | set(det_b.source_column_ids)
        src_cols = sorted(src_cols_set)
        cond_col = det_a.condition_column_id

        # Reference column for follow/invert
        ref_col = None
        for d in (det_a, det_b):
            if d.reference_column_id:
                ref_col = d.reference_column_id
                break

        family_desc = {
            "xor": "controlled-flip",
            "and": "gating",
            "or": "gating",
        }.get(family, family)

        claim = PatternClaim(
            claim_id=claim_id,
            claim_kind="interaction_pattern",
            evidence_refs=sorted(
                {
                    det_a.pattern_id,
                    det_b.pattern_id,
                    *related_relation_ids(list(src_cols_set)),
                },
                key=ids.sort_ref_key,
            ),
            source_column_ids=src_cols,
            target_column_id="OUT",
            supported_rows=supported_rows,
            excluded_rows=excluded_rows,
            matched_examples=[],
            excluded_examples=[],
            claim_summary=(
                f"{cond_col} behaves like {family_desc} control over "
                f"{ref_col or 'source columns'} across the visible rows"
            ),
            search_hint=f"prefer {family_desc} composition families",
        )
        claims.append(claim)

        hyp_id = ids.make_hypothesis_id(hyp_counter)
        hyp_counter += 1

        qualifier_map = {
            "xor": "controlled_flip",
            "and": "zero_masking",
            "or": "one_masking",
        }

        hyp = OperationHypothesis(
            hypothesis_id=hyp_id,
            anchor_claim_id=claim_id,
            name=f"{family}-like",
            primary_family=family,
            qualifiers=[qualifier_map.get(family, family)],
            parameter_hint=None,
            evidence_refs=claim.evidence_refs,
            supported_rows=claim.supported_rows,
            excluded_rows=claim.excluded_rows,
            matched_examples=[],
            excluded_examples=[],
            transformation_note=(
                f"complementary branches point to {family_desc} "
                f"rather than masking or selection"
            ),
            search_hint=f"instantiate {family.upper()} over the two visible source columns",
        )
        hypotheses.append(hyp)

        op_cols = _direct_binary_seed_columns(family, det_a, det_b)
        if op_cols is not None:
            seeds.append(
                SeedDraft(
                    seed_kind="hypothesis_derived",
                    inclusion_basis="mechanism",
                    hypothesis_refs=[hyp_id],
                    observation_refs=[claim_id, hyp_id] + claim.evidence_refs,
                    operator=family.upper(),
                    arity=len(op_cols),
                    source_column_ids=op_cols,
                    expression=f"{family.upper()}({','.join(op_cols)})",
                    supported_rows=claim.supported_rows,
                    excluded_rows=claim.excluded_rows,
                )
            )

    # 4. Leftover singleton detectors
    for det in detectors:
        if det.pattern_id in used_detector_ids:
            continue
        used_detector_ids.add(det.pattern_id)

        claim_id = ids.make_claim_id(claim_counter)
        claim_counter += 1

        claim = PatternClaim(
            claim_id=claim_id,
            claim_kind="interaction_pattern",
            evidence_refs=[
                det.pattern_id,
                *related_relation_ids(det.source_column_ids),
            ],
            source_column_ids=det.source_column_ids,
            target_column_id="OUT",
            supported_rows=det.supported_rows,
            excluded_rows=det.excluded_rows,
            matched_examples=[],
            excluded_examples=[],
            claim_summary=det.relationship_text,
            search_hint=det.mechanism_hint,
        )
        claims.append(claim)
        # Singleton detectors don't produce seeds directly in v1

    return claims, hypotheses, seeds
