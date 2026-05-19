"""Public Step-1 unary slice recognizer.

The recognizer compares only visible `IN` and observed example `OUT` rows. It does
not consume private replay state, target-row answers, or materialized columns.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from ..contracts import ids
from ..contracts.schemas import DetectorRecord
from ..core.bit_labels import bit_range_label, slice_bits
from ..core.bit_ops import WIDTH, not_bits
from .example_selection import build_observation_examples
from .unary_grouping import UnaryEvidence, classify_unary_evidence

MIN_SUPPORT_ROWS = 2
MAX_SLICE_WIDTH = 5

Polarity = Literal["plain", "negated"]


@dataclass(frozen=True)
class _SliceCandidate:
    pattern_type: str
    source_start: int | None
    target_start: int
    width: int
    polarity: Polarity
    supported_rows: tuple[int, ...]
    excluded_rows: tuple[int, ...]
    relationship_text: str
    operation_hint: str
    transform_kind: str
    constant_value: str | None = None


def detect_step1_slice_patterns(
    *, columns: dict[str, list[str]], example_count: int
) -> tuple[list[DetectorRecord], list[UnaryEvidence]]:
    """Detect public unary IN-to-OUT slice evidence for Step 1."""

    if "IN" not in columns or "OUT" not in columns:
        return [], []
    in_values = columns["IN"]
    out_values = columns["OUT"]
    candidates = _plain_and_inverted_candidates(in_values, out_values, example_count)
    candidates.extend(_constant_candidates(out_values, example_count))
    selected = _annotate_rotate_like_hints(
        _suppress_contained_weaker_records(sorted(candidates, key=_rank_key))
    )

    detector_records: list[DetectorRecord] = []
    unary_records: list[UnaryEvidence] = []
    for index, candidate in enumerate(selected, start=1):
        pattern_id = ids.make_pattern_id(index)
        supported_rows = [f"Row_{row}" for row in candidate.supported_rows]
        excluded_rows = [f"Row_{row}" for row in candidate.excluded_rows]
        matched_examples, excluded_examples = build_observation_examples(
            source_column_ids=["IN"],
            target_column_id="OUT",
            supported_rows=supported_rows,
            excluded_rows=excluded_rows,
            columns=columns,
            note=candidate.relationship_text,
        )
        detector_records.append(
            DetectorRecord(
                pattern_id=pattern_id,
                pattern_type=candidate.pattern_type,  # type: ignore[arg-type]
                source_column_ids=["IN"],
                target_column_id="OUT",
                supported_rows=supported_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched_examples,
                excluded_examples=excluded_examples,
                relationship_text=candidate.relationship_text,
                mechanism_hint=candidate.operation_hint,
                source_range=(
                    _range_payload(candidate.source_start, candidate.width)
                    if candidate.source_start is not None
                    else None
                ),
                target_range=_range_payload(candidate.target_start, candidate.width),
            )
        )
        movement, offset, polarity = classify_unary_evidence(
            operation_hint=candidate.operation_hint,
            transform_kind=candidate.transform_kind,
        )
        unary_records.append(
            UnaryEvidence(
                pattern_id=pattern_id,
                source_column="IN",
                target_column="OUT",
                transform_kind=candidate.transform_kind,
                operation_hint=candidate.operation_hint,
                source_start=candidate.source_start,
                target_start=candidate.target_start,
                width=candidate.width,
                supported_rows=candidate.supported_rows,
                excluded_rows=candidate.excluded_rows,
                movement_family=movement,
                offset=offset,
                polarity=polarity,
                constant_value=candidate.constant_value,
            )
        )
    return detector_records, unary_records


def _plain_and_inverted_candidates(
    in_values: list[str], out_values: list[str], example_count: int
) -> list[_SliceCandidate]:
    candidates: list[_SliceCandidate] = []
    max_width = min(MAX_SLICE_WIDTH, WIDTH)
    for width in range(max_width, 0, -1):
        for source_start in range(0, WIDTH - width + 1):
            for target_start in range(0, WIDTH - width + 1):
                for polarity in ("plain", "negated"):
                    supported, excluded = _slice_support(
                        in_values=in_values,
                        out_values=out_values,
                        example_count=example_count,
                        source_start=source_start,
                        target_start=target_start,
                        width=width,
                        polarity=polarity,
                    )
                    if len(supported) < MIN_SUPPORT_ROWS:
                        continue
                    candidates.append(
                        _SliceCandidate(
                            pattern_type=_pattern_type(
                                source_start, target_start, polarity
                            ),
                            source_start=source_start,
                            target_start=target_start,
                            width=width,
                            polarity=polarity,
                            supported_rows=tuple(supported),
                            excluded_rows=tuple(excluded),
                            relationship_text=_relationship_text(
                                source_start, target_start, width, polarity
                            ),
                            operation_hint=_operation_hint(
                                source_start, target_start, polarity
                            ),
                            transform_kind=(
                                "inverted" if polarity == "negated" else "same"
                            ),
                        )
                    )
    return candidates


def _constant_candidates(
    out_values: list[str], example_count: int
) -> list[_SliceCandidate]:
    candidates: list[_SliceCandidate] = []
    max_width = min(MAX_SLICE_WIDTH, WIDTH)
    for width in range(max_width, 0, -1):
        for target_start in range(0, WIDTH - width + 1):
            slices = [
                slice_bits(out_values[row], target_start, width)
                for row in range(example_count)
            ]
            if not slices:
                continue
            constant_value = slices[0]
            if constant_value not in {"0" * width, "1" * width}:
                continue
            supported = [
                row for row, value in enumerate(slices) if value == constant_value
            ]
            excluded = [
                row for row, value in enumerate(slices) if value != constant_value
            ]
            if len(supported) < MIN_SUPPORT_ROWS:
                continue
            candidates.append(
                _SliceCandidate(
                    pattern_type="constant_region",
                    source_start=None,
                    target_start=target_start,
                    width=width,
                    polarity="plain",
                    supported_rows=tuple(supported),
                    excluded_rows=tuple(excluded),
                    relationship_text=(
                        f"OUT {_range_text(target_start, width)} is stably "
                        f"{constant_value} on supported rows"
                    ),
                    operation_hint=f"constant-{constant_value} target region",
                    transform_kind="constant",
                    constant_value=constant_value,
                )
            )
    return candidates


def _slice_support(
    *,
    in_values: list[str],
    out_values: list[str],
    example_count: int,
    source_start: int,
    target_start: int,
    width: int,
    polarity: Polarity,
) -> tuple[list[int], list[int]]:
    supported: list[int] = []
    excluded: list[int] = []
    for row in range(example_count):
        source_slice = slice_bits(in_values[row], source_start, width)
        target_slice = slice_bits(out_values[row], target_start, width)
        visible_source = (
            not_bits(source_slice) if polarity == "negated" else source_slice
        )
        if visible_source == target_slice:
            supported.append(row)
        else:
            excluded.append(row)
    return supported, excluded


def _pattern_type(source_start: int, target_start: int, polarity: Polarity) -> str:
    if polarity == "negated":
        return "inverted_shifted_slice_equality"
    if source_start == target_start:
        return "same_slice_equality"
    return "shifted_slice_equality"


def _operation_hint(source_start: int, target_start: int, polarity: Polarity) -> str:
    if source_start == target_start:
        movement = "same-position slice movement"
    elif source_start < target_start:
        movement = f"right-by-{target_start - source_start} slice movement"
    else:
        movement = f"left-by-{source_start - target_start} slice movement"
    if polarity == "negated":
        return f"inverted {movement}"
    return movement


def _relationship_text(
    source_start: int, target_start: int, width: int, polarity: Polarity
) -> str:
    source_text = (
        f"NOT(IN {_range_text(source_start, width)})"
        if polarity == "negated"
        else f"IN {_range_text(source_start, width)}"
    )
    return f"{source_text} matches OUT {_range_text(target_start, width)} on supported visible rows"


def _range_text(start: int, width: int) -> str:
    return f"{bit_range_label(start, width)} (value[{start}:{start + width}])"


def _range_payload(start: int, width: int) -> dict[str, object]:
    return {
        "start_index": start,
        "width": width,
        "end_index_exclusive": start + width,
        "machine_indices": list(range(start, start + width)),
        "machine_slice": f"value[{start}:{start + width}]",
        "bit_labels": bit_range_label(start, width),
    }


def _annotate_rotate_like_hints(
    candidates: list[_SliceCandidate],
) -> list[_SliceCandidate]:
    deltas_by_polarity = {
        (candidate.polarity, _movement_offset(candidate))
        for candidate in candidates
        if candidate.source_start is not None
        and _movement_offset(candidate) not in (None, 0)
    }
    annotated: list[_SliceCandidate] = []
    for candidate in candidates:
        delta = _movement_offset(candidate)
        if delta in (None, 0):
            annotated.append(candidate)
            continue
        complementary_delta = delta + WIDTH if delta < 0 else delta - WIDTH
        if (candidate.polarity, complementary_delta) not in deltas_by_polarity:
            annotated.append(candidate)
            continue
        annotated.append(
            replace(
                candidate,
                operation_hint=(
                    f"{candidate.operation_hint}; wraparound-compatible with "
                    "complementary public slice"
                ),
                relationship_text=(
                    f"{candidate.relationship_text}; complementary shifted evidence "
                    "suggests a rotate-like wraparound hypothesis"
                ),
            )
        )
    return annotated


def _rank_key(candidate: _SliceCandidate) -> tuple[int, int, int, int, int, int, int]:
    operation_rank = {
        "shifted_slice_equality": 0,
        "inverted_shifted_slice_equality": 1,
        "same_slice_equality": 2,
        "constant_region": 3,
    }.get(candidate.pattern_type, 9)
    return (
        -(len(candidate.supported_rows) * candidate.width),
        len(candidate.excluded_rows),
        -candidate.width,
        operation_rank,
        candidate.source_start if candidate.source_start is not None else WIDTH,
        candidate.target_start,
        0 if candidate.polarity == "plain" else 1,
    )


def _suppress_contained_weaker_records(
    candidates: list[_SliceCandidate],
) -> list[_SliceCandidate]:
    selected: list[_SliceCandidate] = []
    for candidate in candidates:
        if any(_is_weaker_contained(candidate, previous) for previous in selected):
            continue
        selected.append(candidate)
    return selected


def _is_weaker_contained(candidate: _SliceCandidate, selected: _SliceCandidate) -> bool:
    if candidate.pattern_type != selected.pattern_type:
        return False
    if candidate.polarity != selected.polarity:
        return False
    if candidate.pattern_type == "constant_region":
        if candidate.constant_value != selected.constant_value:
            return False
        if not set(candidate.supported_rows).issubset(selected.supported_rows):
            return False
        return (
            selected.target_start <= candidate.target_start
            and candidate.target_start + candidate.width
            <= selected.target_start + selected.width
        )
    if candidate.source_start is None or selected.source_start is None:
        return False
    if _movement_offset(candidate) != _movement_offset(selected):
        return False
    if not set(candidate.supported_rows).issubset(selected.supported_rows):
        return False
    source_contained = (
        selected.source_start <= candidate.source_start
        and candidate.source_start + candidate.width
        <= selected.source_start + selected.width
    )
    target_contained = (
        selected.target_start <= candidate.target_start
        and candidate.target_start + candidate.width
        <= selected.target_start + selected.width
    )
    return source_contained and target_contained


def _movement_offset(candidate: _SliceCandidate) -> int | None:
    if candidate.source_start is None:
        return None
    return candidate.target_start - candidate.source_start
