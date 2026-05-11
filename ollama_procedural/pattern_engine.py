"""Explicit pattern extraction for visible bit-column relationships."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class PatternRecord:
    pattern_type: str
    short_pattern_name: str
    source_column: str
    target_column: str
    source_start: int | None
    target_start: int | None
    width: int | None
    transform_kind: str
    auxiliary_columns: tuple[str, ...]
    relationship_text: str
    bit_mapping: str
    operation_hint: str
    support_rows: tuple[int, ...]
    exception_rows: tuple[int, ...]
    support_example: str
    exception_example: str | None
    usefulness_score: int


def _bit_label(index: int) -> str:
    return f"b{7 - index}"


def _slice_label(start: int, end: int) -> str:
    return _bit_label(start) if start == end else f"{_bit_label(start)}..{_bit_label(end)}"


def _invert(bits: str) -> str:
    return "".join("1" if bit == "0" else "0" for bit in bits)


def _rows_for_relation(
    source_values: list[str],
    target_values: list[str],
    *,
    source_start: int,
    target_start: int,
    width: int,
    transform: str,
    example_count: int,
) -> tuple[tuple[int, ...], tuple[int, ...], str, str | None]:
    support: list[int] = []
    exceptions: list[int] = []
    support_example = ""
    exception_example: str | None = None
    for row_index in range(example_count):
        source = source_values[row_index]
        target = target_values[row_index]
        source_slice = source[source_start : source_start + width]
        target_slice = target[target_start : target_start + width]
        if transform == "same":
            expected = source_slice
        elif transform == "inverted":
            expected = _invert(source_slice)
        elif transform == "reversed":
            expected = source_slice[::-1]
        elif transform == "inverted_reversed":
            expected = _invert(source_slice[::-1])
        else:
            expected = source_slice

        if expected == target_slice:
            support.append(row_index)
            if not support_example:
                support_example = (
                    f"row {row_index}: {source_slice} from {source} maps to {target_slice} in {target}"
                )
        else:
            exceptions.append(row_index)
            if exception_example is None:
                exception_example = (
                    f"row {row_index}: expected {expected} from {source_slice}, found {target_slice}"
                )
    return tuple(support), tuple(exceptions), support_example, exception_example


def _emit_pattern(
    patterns: list[PatternRecord],
    *,
    pattern_type: str,
    short_pattern_name: str,
    source_column: str,
    target_column: str,
    source_start: int | None = None,
    target_start: int | None = None,
    width: int | None = None,
    transform_kind: str = "derived",
    auxiliary_columns: tuple[str, ...] = (),
    relationship_text: str,
    bit_mapping: str,
    operation_hint: str,
    support_rows: tuple[int, ...],
    exception_rows: tuple[int, ...],
    support_example: str,
    exception_example: str | None,
) -> None:
    if len(support_rows) < 2:
        return
    usefulness = len(support_rows) * max(1, bit_mapping.count("b"))
    if target_column == "OUT":
        usefulness += 10
    patterns.append(
        PatternRecord(
            pattern_type=pattern_type,
            short_pattern_name=short_pattern_name,
            source_column=source_column,
            target_column=target_column,
            source_start=source_start,
            target_start=target_start,
            width=width,
            transform_kind=transform_kind,
            auxiliary_columns=auxiliary_columns,
            relationship_text=relationship_text,
            bit_mapping=bit_mapping,
            operation_hint=operation_hint,
            support_rows=support_rows,
            exception_rows=exception_rows,
            support_example=support_example,
            exception_example=exception_example,
            usefulness_score=usefulness,
        )
    )


def _extract_pair_patterns(
    source_name: str,
    source_values: list[str],
    target_name: str,
    target_values: list[str],
    *,
    example_count: int,
) -> list[PatternRecord]:
    patterns: list[PatternRecord] = []
    if source_values[:example_count] == target_values[:example_count]:
        support_rows = tuple(range(example_count))
        _emit_pattern(
            patterns,
            pattern_type="duplicate_column",
            short_pattern_name="candidate duplicates existing column",
            source_column=source_name,
            target_column=target_name,
            transform_kind="duplicate",
            relationship_text=f"{source_name} duplicates {target_name} across all visible rows.",
            bit_mapping="all bits",
            operation_hint="duplicate",
            support_rows=support_rows,
            exception_rows=(),
            support_example=f"row 0: both columns equal {source_values[0]}",
            exception_example=None,
        )

    for width in range(5, 1, -1):
        for source_start in range(0, 9 - width):
            for target_start in range(0, 9 - width):
                shift = target_start - source_start
                for transform, pattern_type, name in (
                    ("same", "same_position_slice_equality", "same-position slice equality"),
                    ("inverted", "inverted_shifted_slice_equality", "inverted shifted slice equality"),
                    ("reversed", "reversed_slice_equality", "reversed slice equality"),
                    (
                        "inverted_reversed",
                        "inverted_reversed_slice_equality",
                        "inverted reversed slice equality",
                    ),
                ):
                    support_rows, exception_rows, support_example, exception_example = (
                        _rows_for_relation(
                            source_values,
                            target_values,
                            source_start=source_start,
                            target_start=target_start,
                            width=width,
                            transform=transform,
                            example_count=example_count,
                        )
                    )
                    if shift == 0 and transform != "same":
                        op_hint = "invert" if transform == "inverted" else "reverse"
                    elif shift == 0:
                        op_hint = "same-position"
                    elif shift < 0:
                        op_hint = f"left-by-{abs(shift)} slice movement"
                    else:
                        op_hint = f"right-by-{shift} slice movement"
                    relation = (
                        f"{source_name} {_slice_label(source_start, source_start + width - 1)} "
                        f"maps to {target_name} {_slice_label(target_start, target_start + width - 1)}"
                    )
                    if transform == "inverted":
                        relation = f"NOT({relation})"
                    elif transform == "reversed":
                        relation = f"reverse({relation})"
                    elif transform == "inverted_reversed":
                        relation = f"NOT(reverse({relation}))"
                    _emit_pattern(
                        patterns,
                        pattern_type=pattern_type,
                        short_pattern_name=name,
                        source_column=source_name,
                        target_column=target_name,
                        source_start=source_start,
                        target_start=target_start,
                        width=width,
                        transform_kind=transform,
                        relationship_text=relation,
                        bit_mapping=(
                            f"{source_name} {_slice_label(source_start, source_start + width - 1)} -> "
                            f"{target_name} {_slice_label(target_start, target_start + width - 1)}"
                        ),
                        operation_hint=op_hint,
                        support_rows=support_rows,
                        exception_rows=exception_rows,
                        support_example=support_example,
                        exception_example=exception_example,
                    )
    return patterns


def _extract_constant_patterns(
    column_name: str,
    values: list[str],
    *,
    example_count: int,
) -> list[PatternRecord]:
    patterns: list[PatternRecord] = []
    first = values[0][:8]
    for width in range(5, 1, -1):
        for start in range(0, 9 - width):
            constant = first[start : start + width]
            if any(value[start : start + width] != constant for value in values[:example_count]):
                continue
            _emit_pattern(
                patterns,
                pattern_type="constant_region",
                short_pattern_name="constant region patterns",
                source_column=column_name,
                target_column=column_name,
                source_start=start,
                target_start=start,
                width=width,
                transform_kind="constant",
                relationship_text=(
                    f"{column_name} {_slice_label(start, start + width - 1)} is constant {constant}."
                ),
                bit_mapping=f"{column_name} {_slice_label(start, start + width - 1)} = {constant}",
                operation_hint="constant",
                support_rows=tuple(range(example_count)),
                exception_rows=(),
                support_example=f"row 0: {column_name} = {values[0]}",
                exception_example=None,
            )
    return patterns


def extract_patterns(
    columns: dict[str, list[str]],
    *,
    example_count: int,
) -> list[PatternRecord]:
    clean_columns = {
        name: values
        for name, values in columns.items()
        if values and all(isinstance(value, str) and len(value) == 8 for value in values[:example_count])
    }
    patterns: list[PatternRecord] = []
    for name, values in clean_columns.items():
        patterns.extend(_extract_constant_patterns(name, values, example_count=example_count))
    for source_name, target_name in combinations(clean_columns.keys(), 2):
        source_values = clean_columns[source_name]
        target_values = clean_columns[target_name]
        patterns.extend(
            _extract_pair_patterns(
                source_name,
                source_values,
                target_name,
                target_values,
                example_count=example_count,
            )
        )
        patterns.extend(
            _extract_pair_patterns(
                target_name,
                target_values,
                source_name,
                source_values,
                example_count=example_count,
            )
        )

    patterns.sort(
        key=lambda pattern: (
            -pattern.usefulness_score,
            pattern.pattern_type,
            pattern.source_column,
            pattern.target_column,
            pattern.bit_mapping,
        )
    )
    seen: set[tuple[str, str, str, str]] = set()
    deduped: list[PatternRecord] = []
    for pattern in patterns:
        key = (
            pattern.pattern_type,
            pattern.source_column,
            pattern.target_column,
            pattern.bit_mapping,
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(pattern)
    return deduped


def _pattern_contains(container: PatternRecord, candidate: PatternRecord) -> bool:
    if container == candidate:
        return False
    if (
        container.pattern_type != candidate.pattern_type
        or container.source_column != candidate.source_column
        or container.target_column != candidate.target_column
        or container.transform_kind != candidate.transform_kind
        or container.support_rows != candidate.support_rows
        or container.exception_rows != candidate.exception_rows
        or container.source_start is None
        or container.target_start is None
        or container.width is None
        or candidate.source_start is None
        or candidate.target_start is None
        or candidate.width is None
    ):
        return False

    container_source_end = container.source_start + container.width
    container_target_end = container.target_start + container.width
    candidate_source_end = candidate.source_start + candidate.width
    candidate_target_end = candidate.target_start + candidate.width
    return (
        container.width > candidate.width
        and container.source_start <= candidate.source_start < candidate_source_end <= container_source_end
        and container.target_start <= candidate.target_start < candidate_target_end <= container_target_end
    )


def _pattern_priority(pattern: PatternRecord) -> tuple[int, int, int, str]:
    type_priority = {
        "same_position_slice_equality": 0,
        "duplicate_column": 1,
        "constant_region": 2,
        "reversed_slice_equality": 3,
        "inverted_shifted_slice_equality": 4,
        "inverted_reversed_slice_equality": 5,
    }
    return (
        type_priority.get(pattern.pattern_type, 99),
        len(pattern.exception_rows),
        -(pattern.width or 0),
        pattern.bit_mapping,
    )


def select_patterns(
    patterns: list[PatternRecord],
    *,
    required_columns: set[str] | None = None,
    target_column: str | None = None,
) -> list[PatternRecord]:
    selected = patterns
    if required_columns is not None:
        selected = [
            pattern
            for pattern in selected
            if pattern.source_column in required_columns
            or pattern.target_column in required_columns
            or any(column in required_columns for column in pattern.auxiliary_columns)
        ]
    if target_column is not None:
        targeted = [pattern for pattern in selected if pattern.target_column == target_column]
        if targeted:
            selected = targeted
    selected = sorted(selected, key=lambda pattern: (-pattern.usefulness_score, *_pattern_priority(pattern)))

    filtered: list[PatternRecord] = []
    for pattern in selected:
        if any(_pattern_contains(existing, pattern) for existing in filtered):
            continue
        filtered = [existing for existing in filtered if not _pattern_contains(pattern, existing)]
        filtered.append(pattern)
    return filtered


def render_pattern_summaries(patterns: list[PatternRecord], *, limit: int = 6) -> list[str]:
    rendered: list[str] = []
    for index, pattern in enumerate(patterns[:limit], start=1):
        support_rows = ", ".join(str(row) for row in pattern.support_rows)
        exception_rows = (
            ", ".join(str(row) for row in pattern.exception_rows)
            if pattern.exception_rows
            else "none"
        )
        rendered.append(
            "Pattern P{index}: {name}. {text} Mapping: {mapping}. Support rows: {support}. "
            "Exception rows: {exceptions}. Example: {example}.".format(
                index=index,
                name=pattern.short_pattern_name,
                text=pattern.relationship_text,
                mapping=pattern.bit_mapping,
                support=support_rows,
                exceptions=exception_rows,
                example=pattern.support_example,
            )
        )
    return rendered
