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
    OperationHypothesis,
    ParameterHint,
    PatternClaim,
)
from ..core.bit_ops import WIDTH
from ..core.step_rules import normalize_rotr
from .analysis import SeedDraft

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
    constant_value: str | None = None


@dataclass(frozen=True)
class UnaryClusterKey:
    """Frozen unary clustering key."""

    source_column_ids: tuple[str, ...]
    target_column_id: str
    movement_family: MovementFamily
    offset_bucket: int | None  # None = ambiguity bucket
    polarity: PolarityFamily


@dataclass(frozen=True)
class _UnaryInterpretation:
    operator: str | None
    primary_family: str
    qualifier: str | None
    parameter_value: int | None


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
    records: list[UnaryEvidence],
    groups: dict[UnaryClusterKey, list[UnaryEvidence]],
) -> list[_UnaryInterpretation]:
    """Infer concrete (operator, primary_family, qualifier) tuples.

    Returns multiple when shift/rotation ambiguity exists.
    """
    results: list[_UnaryInterpretation] = []

    if key.movement_family == "invert_only":
        results.append(_UnaryInterpretation("NOT", "invert", None, None))
    elif key.movement_family == "constant":
        results.extend(_constant_interpretations(records))
    elif key.movement_family == "leftward" and offset is not None:
        results.append(
            _UnaryInterpretation(f"SHL_{offset}", "shift_left", None, offset)
        )
        if _has_complementary_wraparound_evidence(key, groups):
            results.append(
                _UnaryInterpretation(
                    f"ROTL_{offset}", "rotate_left", "wraparound", offset
                )
            )
    elif key.movement_family == "rightward" and offset is not None:
        results.append(
            _UnaryInterpretation(f"SHR_{offset}", "shift_right", None, offset)
        )
        if _has_complementary_wraparound_evidence(key, groups):
            norm_op, norm_amt = normalize_rotr("ROTR", offset)
            results.append(
                _UnaryInterpretation(
                    f"{norm_op}_{norm_amt}", "rotate_left", "wraparound", offset
                )
            )
    elif key.movement_family == "no_movement":
        # Identity-like — could be ROTL_0 or similar
        results.append(_UnaryInterpretation("ROTL_0", "rotate_left", "wraparound", 0))

    return results


def _constant_interpretations(
    records: list[UnaryEvidence],
) -> list[_UnaryInterpretation]:
    """Convert stable target constants into public support hypotheses."""

    results: list[_UnaryInterpretation] = []
    seen: set[tuple[str | None, str, str | None, int | None]] = set()
    for record in records:
        if record.target_start is None or record.width is None or record.width <= 0:
            continue
        constant_value = record.constant_value
        if constant_value is None or set(constant_value) not in ({"0"}, {"1"}):
            continue
        interpretation: _UnaryInterpretation
        if record.target_start == 0:
            interpretation = _constant_edge_interpretation(
                direction="right", width=record.width, bit_value=constant_value[0]
            )
        elif record.target_start + record.width == WIDTH:
            interpretation = _constant_edge_interpretation(
                direction="left", width=record.width, bit_value=constant_value[0]
            )
        else:
            interpretation = _UnaryInterpretation(None, "constant", None, None)
        dedupe_key = (
            interpretation.operator,
            interpretation.primary_family,
            interpretation.qualifier,
            interpretation.parameter_value,
        )
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        results.append(interpretation)
    if not results:
        results.append(_UnaryInterpretation(None, "constant", None, None))
    return results


def _constant_edge_interpretation(
    *, direction: Literal["left", "right"], width: int, bit_value: str
) -> _UnaryInterpretation:
    if direction == "left":
        operator = f"SHL_{width}" if bit_value == "0" else f"NOT_SHL_{width}"
        primary_family = "shift_left"
    else:
        operator = f"SHR_{width}" if bit_value == "0" else f"NOT_SHR_{width}"
        primary_family = "shift_right"
    qualifier = "negated" if bit_value == "1" else None
    return _UnaryInterpretation(operator, primary_family, qualifier, width)


def _has_complementary_wraparound_evidence(
    key: UnaryClusterKey,
    groups: dict[UnaryClusterKey, list[UnaryEvidence]],
) -> bool:
    """Return true when another public slice supports the wraparound side."""

    if key.offset_bucket is None or key.offset_bucket <= 0:
        return False
    if key.movement_family == "leftward":
        complementary_family: MovementFamily = "rightward"
    elif key.movement_family == "rightward":
        complementary_family = "leftward"
    else:
        return False
    complementary_offset = WIDTH - key.offset_bucket
    if complementary_offset <= 0 or complementary_offset >= WIDTH:
        return False
    complementary_key = UnaryClusterKey(
        source_column_ids=key.source_column_ids,
        target_column_id=key.target_column_id,
        movement_family=complementary_family,
        offset_bucket=complementary_offset,
        polarity=key.polarity,
    )
    return bool(groups.get(complementary_key))


def build_unary_claims_and_hypotheses(
    groups: dict[UnaryClusterKey, list[UnaryEvidence]],
    *,
    example_count: int,
) -> tuple[list[PatternClaim], list[OperationHypothesis], list[SeedDraft]]:
    """Build claims, hypotheses, and seeds from grouped unary evidence.

    Shift/rotation ambiguity → multiple hypotheses per claim.
    """
    claims: list[PatternClaim] = []
    hypotheses: list[OperationHypothesis] = []
    seeds: list[SeedDraft] = []

    claim_counter = 1
    hyp_counter = 1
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
        interpretations = _infer_operator_and_family(key, offset_val, records, groups)

        for interpretation in interpretations:
            hyp_id = ids.make_hypothesis_id(hyp_counter)
            hyp_counter += 1
            public_operator = interpretation.operator
            if (
                public_operator is not None
                and key.polarity == "negated"
                and not public_operator.startswith("NOT_")
                and interpretation.primary_family
                in {
                    "shift_left",
                    "shift_right",
                    "rotate_left",
                }
            ):
                public_operator = f"NOT_{public_operator}"

            qualifiers = [interpretation.qualifier] if interpretation.qualifier else []
            if key.polarity == "negated":
                qualifiers.append("negated")

            param_hint = None
            if (
                interpretation.parameter_value is not None
                and interpretation.parameter_value > 0
            ):
                param_hint = ParameterHint(
                    kind="exact", value=interpretation.parameter_value
                )

            hyp = OperationHypothesis(
                hypothesis_id=hyp_id,
                anchor_claim_id=claim_id,
                name=f"{interpretation.primary_family.replace('_', '-')}-like",
                primary_family=interpretation.primary_family,  # type: ignore[arg-type]
                qualifiers=qualifiers,
                parameter_hint=param_hint,
                evidence_refs=claim.evidence_refs,
                supported_rows=supported_row_ids,
                excluded_rows=excluded_row_ids,
                matched_examples=[],
                excluded_examples=[],
                transformation_note=(
                    "supported rows match a "
                    f"{interpretation.primary_family.replace('_', ' ')} story"
                ),
                search_hint=(
                    f"instantiate {public_operator}({', '.join(key.source_column_ids)})"
                    if public_operator is not None
                    else "preserve stable constant target-region evidence"
                ),
            )
            hypotheses.append(hyp)

            # Defer final public seed emission to the seed planner.
            if public_operator is None:
                continue
            source_cols = list(key.source_column_ids)
            expression = f"{public_operator}({','.join(source_cols)})"

            seed = SeedDraft(
                seed_kind="hypothesis_derived",
                inclusion_basis="mechanism",
                hypothesis_refs=[hyp_id],
                observation_refs=[claim_id, hyp_id] + claim.evidence_refs,
                operator=public_operator,
                arity=1,
                source_column_ids=source_cols,
                expression=expression,
                supported_rows=supported_row_ids,
                excluded_rows=excluded_row_ids,
            )
            seeds.append(seed)

    return claims, hypotheses, seeds
