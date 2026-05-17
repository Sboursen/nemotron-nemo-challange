"""Step-1 unary claim grouping.

Implements the frozen unary clustering key from companion_spec.md:
- (source_column_ids, target_column_id, movement_direction_family, offset_bucket, polarity_family)

Preserves shift/rotation ambiguity at the hypothesis layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ..contracts import ids
from ..contracts.schemas import (
    CandidateSeed,
    OperationHypothesis,
    ParameterHint,
    PatternClaim,
)
from ..core.step_rules import normalize_rotr

MovementFamily = Literal[
    "leftward", "rightward", "no_movement", "constant", "invert_only"
]
PolarityFamily = Literal["plain", "negated"]


@dataclass(frozen=True)
class UnaryEvidence:
    """Raw unary evidence record for grouping."""

    pattern_id: str
    source_column: str
    target_column: str
    transform_kind: str
    operation_hint: str
    source_start: int | None
    target_start: int | None
    width: int | None
    supported_rows: tuple[int, ...]
    excluded_rows: tuple[int, ...]
    movement_family: MovementFamily
    offset: int | None
    polarity: PolarityFamily


@dataclass(frozen=True)
class UnaryClusterKey:
    """Frozen unary clustering key."""

    source_column_ids: tuple[str, ...]
    target_column_id: str
    movement_family: MovementFamily
    offset_bucket: int | None  # None = ambiguity bucket
    polarity: PolarityFamily


def classify_unary_evidence(
    *,
    operation_hint: str,
    transform_kind: str,
) -> tuple[MovementFamily, int | None, PolarityFamily]:
    """Classify a raw unary pattern into movement/offset/polarity."""
    hint_lower = operation_hint.lower()
    is_negated = (
        "invert" in transform_kind.lower() or "inverted" in transform_kind.lower()
    )
    polarity: PolarityFamily = "negated" if is_negated else "plain"

    if "constant" in hint_lower:
        return "constant", None, polarity
    if (
        "invert" in hint_lower
        and "left" not in hint_lower
        and "right" not in hint_lower
    ):
        return "invert_only", None, polarity
    if "same-position" in hint_lower:
        return "no_movement", 0, polarity

    # Extract offset from hint like "left-by-2 slice movement"
    offset = None
    if "left-by-" in hint_lower:
        try:
            offset = int(hint_lower.split("left-by-")[1].split()[0])
        except (ValueError, IndexError):
            pass
        return "leftward", offset, polarity
    if "right-by-" in hint_lower:
        try:
            offset = int(hint_lower.split("right-by-")[1].split()[0])
        except (ValueError, IndexError):
            pass
        return "rightward", offset, polarity

    # Fallback
    return "no_movement", None, polarity


def build_unary_cluster_key(evidence: UnaryEvidence) -> UnaryClusterKey:
    """Build the frozen clustering key for a unary evidence record."""
    return UnaryClusterKey(
        source_column_ids=(evidence.source_column,),
        target_column_id=evidence.target_column,
        movement_family=evidence.movement_family,
        offset_bucket=evidence.offset,
        polarity=evidence.polarity,
    )


def group_unary_evidence(
    records: list[UnaryEvidence],
) -> dict[UnaryClusterKey, list[UnaryEvidence]]:
    """Group unary evidence records by the frozen clustering key.

    Applies merge gates:
    - Same source-target pair
    - Same movement direction family
    - Same polarity family
    - Compatible offset story
    """
    groups: dict[UnaryClusterKey, list[UnaryEvidence]] = {}
    for record in records:
        key = build_unary_cluster_key(record)
        groups.setdefault(key, []).append(record)
    return groups


def _infer_operator_and_family(
    key: UnaryClusterKey,
    offset: int | None,
) -> list[tuple[str, str, str | None]]:
    """Infer concrete (operator, primary_family, qualifier) tuples.

    Returns multiple when shift/rotation ambiguity exists.
    """
    results: list[tuple[str, str, str | None]] = []

    if key.movement_family == "invert_only":
        results.append(("NOT", "invert", None))
    elif key.movement_family == "constant":
        results.append(("NOT", "constant", None))
    elif key.movement_family == "leftward" and offset is not None:
        # Shift-vs-rotation ambiguity
        results.append((f"SHL_{offset}", "shift_left", None))
        results.append((f"ROTL_{offset}", "rotate_left", "wraparound"))
    elif key.movement_family == "rightward" and offset is not None:
        results.append((f"SHR_{offset}", "shift_right", None))
        # ROTR normalizes to ROTL
        norm_op, norm_amt = normalize_rotr("ROTR", offset)
        results.append((f"{norm_op}_{norm_amt}", "rotate_left", "wraparound"))
    elif key.movement_family == "no_movement":
        # Identity-like — could be ROTL_0 or similar
        results.append(("ROTL_0", "rotate_left", "wraparound"))

    return results


def build_unary_claims_and_hypotheses(
    groups: dict[UnaryClusterKey, list[UnaryEvidence]],
    *,
    example_count: int,
) -> tuple[list[PatternClaim], list[OperationHypothesis], list[CandidateSeed]]:
    """Build claims, hypotheses, and seeds from grouped unary evidence.

    Shift/rotation ambiguity → multiple hypotheses per claim.
    """
    claims: list[PatternClaim] = []
    hypotheses: list[OperationHypothesis] = []
    seeds: list[CandidateSeed] = []

    claim_counter = 1
    hyp_counter = 1
    seed_counter = 1

    for key, records in sorted(groups.items(), key=lambda kv: str(kv[0])):
        # Recompute grouped row sets
        all_supported = set()
        all_excluded = set()
        all_evidence_refs: list[str] = []
        for rec in records:
            all_supported.update(rec.supported_rows)
            all_excluded.update(rec.excluded_rows)
            all_evidence_refs.append(rec.pattern_id)

        # Remove rows from excluded if they appear in supported
        final_excluded = all_excluded - all_supported
        supported_row_ids = [f"Row_{r}" for r in sorted(all_supported)]
        excluded_row_ids = [f"Row_{r}" for r in sorted(final_excluded)]

        # Example selection deferred — populated by analyzer with real data

        # Build claim
        claim_id = ids.make_claim_id(claim_counter)
        claim_counter += 1

        direction_desc = key.movement_family.replace("_", " ")
        offset_desc = f" by {key.offset_bucket}" if key.offset_bucket else ""
        polarity_desc = " (negated)" if key.polarity == "negated" else ""

        claim = PatternClaim(
            claim_id=claim_id,
            claim_kind="unary_transform",
            evidence_refs=sorted(set(all_evidence_refs), key=ids.sort_ref_key),
            source_column_ids=list(key.source_column_ids),
            target_column_id=key.target_column_id,
            supported_rows=supported_row_ids,
            excluded_rows=excluded_row_ids,
            matched_examples=[],  # Populated by analyzer with real data
            excluded_examples=[],
            claim_summary=(
                f"OUT behaves like a {direction_desc}{offset_desc} "
                f"transform of {', '.join(key.source_column_ids)}{polarity_desc}"
            ),
            search_hint=f"prefer {direction_desc} unary transforms",
        )
        claims.append(claim)

        # Build hypotheses — one per operator family interpretation
        offset_val = key.offset_bucket if key.offset_bucket is not None else None
        interpretations = _infer_operator_and_family(key, offset_val)

        for operator, primary_family, qualifier in interpretations:
            hyp_id = ids.make_hypothesis_id(hyp_counter)
            hyp_counter += 1

            qualifiers = [qualifier] if qualifier else []
            if key.polarity == "negated":
                qualifiers.append("negated")

            param_hint = None
            if offset_val is not None and offset_val > 0:
                param_hint = ParameterHint(kind="exact", value=offset_val)

            hyp = OperationHypothesis(
                hypothesis_id=hyp_id,
                anchor_claim_id=claim_id,
                name=f"{primary_family.replace('_', '-')}-like",
                primary_family=primary_family,
                qualifiers=qualifiers,
                parameter_hint=param_hint,
                evidence_refs=claim.evidence_refs,
                supported_rows=supported_row_ids,
                excluded_rows=excluded_row_ids,
                matched_examples=[],
                excluded_examples=[],
                transformation_note=(
                    f"supported rows match a {primary_family.replace('_', ' ')} story"
                ),
                search_hint=f"instantiate {operator}({', '.join(key.source_column_ids)})",
            )
            hypotheses.append(hyp)

            # Build concrete seed from hypothesis
            seed_id = ids.make_seed_id(seed_counter)
            seed_counter += 1

            source_cols = list(key.source_column_ids)
            expression = f"{operator}({','.join(source_cols)})"

            seed = CandidateSeed(
                seed_id=seed_id,
                seed_kind="hypothesis_derived",
                inclusion_basis="mechanism",
                hypothesis_refs=[hyp_id],
                observation_refs=[claim_id, hyp_id] + claim.evidence_refs,
                operator=operator.split("_")[0] if "_" in operator else operator,
                arity=1,
                source_column_ids=source_cols,
                expression=expression,
                supported_rows=supported_row_ids,
                excluded_rows=excluded_row_ids,
            )
            seeds.append(seed)

    return claims, hypotheses, seeds
