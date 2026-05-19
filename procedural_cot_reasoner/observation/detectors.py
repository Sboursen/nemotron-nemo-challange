"""Step-2+ mechanism-first P* detector families.

Implements the six frozen detector families from companion_spec.md:
1. conditional_follow_pattern
2. conditional_invert_pattern
3. conditional_force_zero_pattern
4. conditional_force_one_pattern
5. selector_split_pattern
6. consensus_pattern

Each detector analyzes visible truth-table behavior at the bit level.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, permutations

from ..contracts import ids
from ..contracts.schemas import DetectorRecord
from ..core.bit_ops import WIDTH

# Frozen thresholds from architecture.md
MIN_APPLICABLE_BITS = 12
MIN_APPLICABLE_ROWS = 3
MIN_EXACT_ROWS = 1
MAX_EXCLUDED_ROWS = 1


@dataclass(frozen=True)
class DetectorStats:
    """Internal compact analysis for a detector check."""

    applicable_bit_count: int
    applicable_rows: list[int]
    exact_rows: list[int]
    supported_rows: list[int]
    excluded_rows: list[int]
    supported_bit_count: int


def _bit_matches_condition(value: str, bit_pos: int, cond_value: int) -> bool:
    """Check if a bit at position matches condition value (0 or 1)."""
    return (value[bit_pos] == "1") == (cond_value == 1)


def _detect_conditional_follow(
    *,
    condition_col: list[str],
    reference_col: list[str],
    target_col: list[str],
    condition_value: int,
    example_count: int,
) -> DetectorStats | None:
    """Detect: when condition = cond_value, target follows reference."""
    applicable_bits = 0
    supported_bits = 0
    exact_support = [0] * example_count
    row_applicable = [0] * example_count
    row_supported = [0] * example_count
    row_mismatches = [0] * example_count

    for row in range(example_count):
        for bit in range(WIDTH):
            if _bit_matches_condition(condition_col[row], bit, condition_value):
                applicable_bits += 1
                row_applicable[row] += 1
                if target_col[row][bit] == reference_col[row][bit]:
                    supported_bits += 1
                    row_supported[row] += 1
                    exact_support[row] += 1
                else:
                    row_mismatches[row] += 1

    applicable_rows = [r for r in range(example_count) if row_applicable[r] >= 2]
    exact_rows = [r for r in applicable_rows if row_mismatches[r] == 0]

    supported_rows = [r for r in applicable_rows if row_mismatches[r] <= 1]
    excluded_rows = [r for r in applicable_rows if row_mismatches[r] >= 2]

    return DetectorStats(
        applicable_bit_count=applicable_bits,
        applicable_rows=applicable_rows,
        exact_rows=exact_rows,
        supported_rows=supported_rows,
        excluded_rows=excluded_rows,
        supported_bit_count=supported_bits,
    )


def _detect_conditional_invert(
    *,
    condition_col: list[str],
    reference_col: list[str],
    target_col: list[str],
    condition_value: int,
    example_count: int,
) -> DetectorStats | None:
    """Detect: when condition = cond_value, target inverts relative to reference."""
    applicable_bits = 0
    supported_bits = 0
    row_applicable = [0] * example_count
    row_mismatches = [0] * example_count

    for row in range(example_count):
        for bit in range(WIDTH):
            if _bit_matches_condition(condition_col[row], bit, condition_value):
                applicable_bits += 1
                row_applicable[row] += 1
                if target_col[row][bit] != reference_col[row][bit]:
                    supported_bits += 1
                else:
                    row_mismatches[row] += 1

    applicable_rows = [r for r in range(example_count) if row_applicable[r] >= 2]
    exact_rows = [r for r in applicable_rows if row_mismatches[r] == 0]
    supported_rows = [r for r in applicable_rows if row_mismatches[r] <= 1]
    excluded_rows = [r for r in applicable_rows if row_mismatches[r] >= 2]

    return DetectorStats(
        applicable_bit_count=applicable_bits,
        applicable_rows=applicable_rows,
        exact_rows=exact_rows,
        supported_rows=supported_rows,
        excluded_rows=excluded_rows,
        supported_bit_count=supported_bits,
    )


def _detect_conditional_force(
    *,
    condition_col: list[str],
    target_col: list[str],
    condition_value: int,
    force_value: int,
    example_count: int,
) -> DetectorStats | None:
    """Detect: when condition = cond_value, target is forced to force_value."""
    applicable_bits = 0
    supported_bits = 0
    row_applicable = [0] * example_count
    row_mismatches = [0] * example_count
    force_char = str(force_value)

    for row in range(example_count):
        for bit in range(WIDTH):
            if _bit_matches_condition(condition_col[row], bit, condition_value):
                applicable_bits += 1
                row_applicable[row] += 1
                if target_col[row][bit] == force_char:
                    supported_bits += 1
                else:
                    row_mismatches[row] += 1

    applicable_rows = [r for r in range(example_count) if row_applicable[r] >= 2]
    exact_rows = [r for r in applicable_rows if row_mismatches[r] == 0]
    supported_rows = [r for r in applicable_rows if row_mismatches[r] <= 1]
    excluded_rows = [r for r in applicable_rows if row_mismatches[r] >= 2]

    return DetectorStats(
        applicable_bit_count=applicable_bits,
        applicable_rows=applicable_rows,
        exact_rows=exact_rows,
        supported_rows=supported_rows,
        excluded_rows=excluded_rows,
        supported_bit_count=supported_bits,
    )


def _detect_selector_split(
    *,
    selector_col: list[str],
    true_source_col: list[str],
    false_source_col: list[str],
    target_col: list[str],
    example_count: int,
) -> DetectorStats | None:
    """Detect: selector routes target to true_source when 1, false_source when 0."""
    applicable_bits = 0
    supported_bits = 0
    row_applicable = [0] * example_count
    row_mismatches = [0] * example_count

    for row in range(example_count):
        for bit in range(WIDTH):
            applicable_bits += 1
            row_applicable[row] += 1
            if selector_col[row][bit] == "1":
                if target_col[row][bit] == true_source_col[row][bit]:
                    supported_bits += 1
                else:
                    row_mismatches[row] += 1
            else:
                if target_col[row][bit] == false_source_col[row][bit]:
                    supported_bits += 1
                else:
                    row_mismatches[row] += 1

    applicable_rows = [r for r in range(example_count) if row_applicable[r] >= 2]
    exact_rows = [r for r in applicable_rows if row_mismatches[r] == 0]
    supported_rows = [r for r in applicable_rows if row_mismatches[r] <= 1]
    excluded_rows = [r for r in applicable_rows if row_mismatches[r] >= 2]

    return DetectorStats(
        applicable_bit_count=applicable_bits,
        applicable_rows=applicable_rows,
        exact_rows=exact_rows,
        supported_rows=supported_rows,
        excluded_rows=excluded_rows,
        supported_bit_count=supported_bits,
    )


def _detect_consensus(
    *,
    col_a: list[str],
    col_b: list[str],
    col_c: list[str],
    target_col: list[str],
    example_count: int,
) -> DetectorStats | None:
    """Detect: when two of three agree, target follows that consensus."""
    applicable_bits = 0
    supported_bits = 0
    row_applicable = [0] * example_count
    row_mismatches = [0] * example_count

    for row in range(example_count):
        for bit in range(WIDTH):
            a = col_a[row][bit]
            b = col_b[row][bit]
            c = col_c[row][bit]
            # Majority
            majority = "1" if (int(a) + int(b) + int(c)) >= 2 else "0"
            applicable_bits += 1
            row_applicable[row] += 1
            if target_col[row][bit] == majority:
                supported_bits += 1
            else:
                row_mismatches[row] += 1

    applicable_rows = [r for r in range(example_count) if row_applicable[r] >= 2]
    exact_rows = [r for r in applicable_rows if row_mismatches[r] == 0]
    supported_rows = [r for r in applicable_rows if row_mismatches[r] <= 1]
    excluded_rows = [r for r in applicable_rows if row_mismatches[r] >= 2]

    return DetectorStats(
        applicable_bit_count=applicable_bits,
        applicable_rows=applicable_rows,
        exact_rows=exact_rows,
        supported_rows=supported_rows,
        excluded_rows=excluded_rows,
        supported_bit_count=supported_bits,
    )


def _passes_threshold(stats: DetectorStats) -> bool:
    """Check if a detector passes the frozen v1 thresholds."""
    if stats.applicable_bit_count < MIN_APPLICABLE_BITS:
        return False
    if len(stats.applicable_rows) < MIN_APPLICABLE_ROWS:
        return False
    if len(stats.exact_rows) < MIN_EXACT_ROWS:
        return False
    min_supported = max(MIN_APPLICABLE_ROWS, len(stats.applicable_rows) - 1)
    if len(stats.supported_rows) < min_supported:
        return False
    if len(stats.excluded_rows) > MAX_EXCLUDED_ROWS:
        return False
    return True


def run_detectors(
    *,
    columns: dict[str, list[str]],
    target_column: str,
    source_column_ids: list[str],
    example_count: int,
) -> list[DetectorRecord]:
    """Run all six frozen Step-2+ detectors over visible columns.

    Returns a list of passing DetectorRecords.
    """
    target_col = columns[target_column]
    records: list[DetectorRecord] = []
    pattern_counter = 1

    # Get source columns (excluding IN and OUT)
    src_cols = [c for c in source_column_ids if c != target_column]
    if not src_cols:
        return records

    # --- Pairwise detectors (follow, invert, force) ---
    for cond_name in src_cols:
        cond_col = columns[cond_name]
        for ref_name in src_cols:
            if ref_name == cond_name:
                continue
            ref_col = columns[ref_name]

            for cond_val in (0, 1):
                # Follow
                stats = _detect_conditional_follow(
                    condition_col=cond_col,
                    reference_col=ref_col,
                    target_col=target_col,
                    condition_value=cond_val,
                    example_count=example_count,
                )
                if stats and _passes_threshold(stats):
                    pid = ids.make_pattern_id(pattern_counter)
                    pattern_counter += 1
                    records.append(
                        DetectorRecord(
                            pattern_id=pid,
                            pattern_type="conditional_follow_pattern",
                            source_column_ids=[ref_name, cond_name],
                            target_column_id=target_column,
                            supported_rows=[f"Row_{r}" for r in stats.supported_rows],
                            excluded_rows=[f"Row_{r}" for r in stats.excluded_rows],
                            matched_examples=[],
                            excluded_examples=[],
                            relationship_text=(
                                f"when {cond_name} = {cond_val}, "
                                f"{target_column} tends to follow {ref_name}"
                            ),
                            mechanism_hint="follow under a fixed control bit",
                            condition_column_id=cond_name,
                            condition_value=cond_val,
                            reference_column_id=ref_name,
                        )
                    )

                # Invert
                stats = _detect_conditional_invert(
                    condition_col=cond_col,
                    reference_col=ref_col,
                    target_col=target_col,
                    condition_value=cond_val,
                    example_count=example_count,
                )
                if stats and _passes_threshold(stats):
                    pid = ids.make_pattern_id(pattern_counter)
                    pattern_counter += 1
                    records.append(
                        DetectorRecord(
                            pattern_id=pid,
                            pattern_type="conditional_invert_pattern",
                            source_column_ids=[ref_name, cond_name],
                            target_column_id=target_column,
                            supported_rows=[f"Row_{r}" for r in stats.supported_rows],
                            excluded_rows=[f"Row_{r}" for r in stats.excluded_rows],
                            matched_examples=[],
                            excluded_examples=[],
                            relationship_text=(
                                f"when {cond_name} = {cond_val}, "
                                f"{target_column} tends to invert relative to {ref_name}"
                            ),
                            mechanism_hint="invert under a fixed control bit",
                            condition_column_id=cond_name,
                            condition_value=cond_val,
                            reference_column_id=ref_name,
                        )
                    )

        # Force zero / force one
        for cond_val in (0, 1):
            for force_val, pattern_type, hint in [
                (0, "conditional_force_zero_pattern", "zero-mask behavior"),
                (1, "conditional_force_one_pattern", "one-mask behavior"),
            ]:
                stats = _detect_conditional_force(
                    condition_col=columns[cond_name],
                    target_col=target_col,
                    condition_value=cond_val,
                    force_value=force_val,
                    example_count=example_count,
                )
                if stats and _passes_threshold(stats):
                    pid = ids.make_pattern_id(pattern_counter)
                    pattern_counter += 1
                    records.append(
                        DetectorRecord(
                            pattern_id=pid,
                            pattern_type=pattern_type,
                            source_column_ids=[cond_name],
                            target_column_id=target_column,
                            supported_rows=[f"Row_{r}" for r in stats.supported_rows],
                            excluded_rows=[f"Row_{r}" for r in stats.excluded_rows],
                            matched_examples=[],
                            excluded_examples=[],
                            relationship_text=(
                                f"when {cond_name} = {cond_val}, "
                                f"{target_column} tends to be forced to {force_val}"
                            ),
                            mechanism_hint=hint,
                            condition_column_id=cond_name,
                            condition_value=cond_val,
                        )
                    )

    # --- Selector split (ternary) ---
    if len(src_cols) >= 3:
        for sel_name in src_cols:
            remaining = [c for c in src_cols if c != sel_name]
            for true_name, false_name in permutations(remaining, 2):
                stats = _detect_selector_split(
                    selector_col=columns[sel_name],
                    true_source_col=columns[true_name],
                    false_source_col=columns[false_name],
                    target_col=target_col,
                    example_count=example_count,
                )
                if stats and _passes_threshold(stats):
                    pid = ids.make_pattern_id(pattern_counter)
                    pattern_counter += 1
                    records.append(
                        DetectorRecord(
                            pattern_id=pid,
                            pattern_type="selector_split_pattern",
                            source_column_ids=[sel_name, true_name, false_name],
                            target_column_id=target_column,
                            supported_rows=[f"Row_{r}" for r in stats.supported_rows],
                            excluded_rows=[f"Row_{r}" for r in stats.excluded_rows],
                            matched_examples=[],
                            excluded_examples=[],
                            relationship_text=(
                                f"when {sel_name} = 1, {target_column} tends to follow "
                                f"{true_name}; otherwise it tends to follow {false_name}"
                            ),
                            mechanism_hint="selector-controlled branch split",
                            selector_column_id=sel_name,
                            true_source_column_id=true_name,
                            false_source_column_id=false_name,
                        )
                    )

    # --- Consensus (ternary) ---
    if len(src_cols) >= 3:
        for triple in combinations(src_cols, 3):
            col_a, col_b, col_c = triple
            stats = _detect_consensus(
                col_a=columns[col_a],
                col_b=columns[col_b],
                col_c=columns[col_c],
                target_col=target_col,
                example_count=example_count,
            )
            if stats and _passes_threshold(stats):
                pid = ids.make_pattern_id(pattern_counter)
                pattern_counter += 1
                records.append(
                    DetectorRecord(
                        pattern_id=pid,
                        pattern_type="consensus_pattern",
                        source_column_ids=sorted(triple),
                        target_column_id=target_column,
                        supported_rows=[f"Row_{r}" for r in stats.supported_rows],
                        excluded_rows=[f"Row_{r}" for r in stats.excluded_rows],
                        matched_examples=[],
                        excluded_examples=[],
                        relationship_text=(
                            f"when two of {col_a}, {col_b}, and {col_c} agree, "
                            f"{target_column} tends to follow that consensus"
                        ),
                        mechanism_hint="agreement-driven output",
                        consensus_column_ids=sorted(triple),
                    )
                )

    return records
