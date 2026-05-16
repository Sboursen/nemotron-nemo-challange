"""Candidate selection and visible-frontier helpers."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import comb
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .step_state import VisibleColumnRecord

from .dag import DagNode

from .bit_ops import (
    not_bits,
    rotl,
    shl,
    shr,
)
from .residuals import ResidualMask

_SINGLE_OP_VOCAB: list[tuple[str, int | None]] = [
    ("NOT", None),
    *[("SHL", k) for k in range(1, 8)],
    *[("SHR", k) for k in range(1, 8)],
    *[("ROTL", k) for k in range(1, 8)],
    *[("ROTR", k) for k in range(1, 8)],
]
_FUSED_UNARY_NOT_OPERATORS = {"SHL", "SHR", "ROTL", "ROTR"}


@dataclass(frozen=True)
class VisibleCandidate:
    """A scheduler-facing visible candidate above the execution DAG."""

    label: str
    expression: str
    rows: list[str]
    operator: str
    amount: int | None
    is_on_formula: bool
    consumed_node_ids: tuple[int, ...]
    source_node_ids: tuple[int, ...]
    raw_expression: str = ""


@dataclass(frozen=True)
class ZeroDiffBlock:
    """A maximal zero-diff block inside one visible diff column."""

    row_indices: tuple[int, ...]
    bit_labels: tuple[str, ...]

    @property
    def area(self) -> int:
        return len(self.row_indices) * len(self.bit_labels)


@dataclass(frozen=True)
class DiffColumnAnalysis:
    """Deterministic visible-evidence analysis for one diff column."""

    example_count: int
    zero_counts: tuple[int, ...]
    row_hamming_weights: tuple[int, ...]
    full_bit_labels: tuple[str, ...]
    maximal_zero_diff_blocks: tuple[ZeroDiffBlock, ...]
    exact_row_indices: tuple[int, ...]
    near_row_indices_1: tuple[int, ...]
    near_row_indices_2: tuple[int, ...]
    largest_partial_block_area: int
    largest_partial_block_rows: int
    largest_partial_block_bits: int
    sum_partial_block_areas: int
    exact_rows: int
    near_rows_1: int
    near_rows_2: int


@dataclass(frozen=True)
class VisibleCandidateFeatures:
    """Scheduler-facing raw visible feature vector plus diagnostics."""

    primary: DiffColumnAnalysis
    secondary: tuple[tuple[str, DiffColumnAnalysis], ...]
    primary_full_bits: int
    largest_primary_partial_block_area: int
    largest_primary_partial_block_rows: int
    largest_primary_partial_block_bits: int
    sum_primary_partial_block_areas: int
    secondary_full_bits_total: int
    secondary_partial_block_area_total: int
    primary_exact_rows: int
    primary_near_rows_1: int
    primary_near_rows_2: int


@dataclass(frozen=True)
class RankedVisibleCandidate:
    """A visible candidate plus its deterministic reranking diagnostics."""

    candidate: VisibleCandidate
    packed_score: int
    support: ResidualMask
    example_mask: int
    out_mask: int


@dataclass(frozen=True)
class Phase06ShownCandidates:
    """The set of candidates shown to the LLM in Phase 06."""

    eligible: tuple[RankedVisibleCandidate, ...]
    contrast: RankedVisibleCandidate | None


@dataclass
class Candidate:
    """A candidate operation for the current step."""

    node_id: int
    operator: str
    amount: int | None
    label: str
    rows: list[str]
    support: ResidualMask
    is_on_formula: bool


@dataclass
class CandidateSet:
    """Winner, alternative positives, and negatives for a step."""

    winner: Candidate
    positives: list[Candidate]
    negatives: list[Candidate]


def build_visible_source_values(
    *,
    in_values: list[str],
    materialized_columns: list["VisibleColumnRecord"],
) -> dict[str, list[str]]:
    """Return the currently visible trace sources used for candidate synthesis."""
    visible_source_values = {"IN": in_values}
    visible_source_values.update(
        {col.column_id: list(col.rows) for col in materialized_columns}
    )
    return visible_source_values


def _bit_label(bit_index: int) -> str:
    return f"b{7 - bit_index}"


def _is_valid_diff(diff: str) -> bool:
    return len(diff) == 8 and set(diff) <= {"0", "1"}


def _xor_bits(a: str, b: str) -> str:
    if len(a) != 8 or len(b) != 8:
        return "?"
    return "".join("0" if a[i] == b[i] else "1" for i in range(8))


def _find_maximal_zero_diff_blocks(
    diffs_per_row: list[str],
    *,
    min_rows: int = 2,
    min_bits: int = 3,
) -> tuple[ZeroDiffBlock, ...]:
    raw_blocks: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
    example_count = len(diffs_per_row)
    for row_count in range(min_rows, example_count + 1):
        for row_indices in combinations(range(example_count), row_count):
            bit_indices = tuple(
                bit_index
                for bit_index in range(8)
                if all(
                    diffs_per_row[row_index][bit_index] == "0"
                    for row_index in row_indices
                )
            )
            if len(bit_indices) >= min_bits:
                raw_blocks.append((row_indices, bit_indices))

    maximal_blocks: list[ZeroDiffBlock] = []
    for row_indices, bit_indices in raw_blocks:
        row_index_set = set(row_indices)
        bit_index_set = set(bit_indices)
        dominated = False
        for other_rows, other_bits in raw_blocks:
            other_row_set = set(other_rows)
            other_bit_set = set(other_bits)
            if row_index_set == other_row_set and bit_index_set == other_bit_set:
                continue
            if row_index_set <= other_row_set and bit_index_set <= other_bit_set:
                dominated = True
                break
        if dominated:
            continue

        maximal_blocks.append(
            ZeroDiffBlock(
                row_indices=row_indices,
                bit_labels=tuple(_bit_label(bit_index) for bit_index in bit_indices),
            )
        )

    maximal_blocks.sort(
        key=lambda block: (
            -block.area,
            -len(block.row_indices),
            -len(block.bit_labels),
            block.row_indices,
            block.bit_labels,
        )
    )
    return tuple(maximal_blocks)


def analyze_diff_column(
    diffs_per_row: list[str],
    *,
    min_rows: int = 2,
    min_bits: int = 3,
) -> DiffColumnAnalysis:
    """Analyze one visible diff column using `Diff == 0` as match semantics."""
    valid_diffs = [diff for diff in diffs_per_row if _is_valid_diff(diff)]
    example_count = len(valid_diffs)
    zero_counts = tuple(
        sum(diff[bit_index] == "0" for diff in valid_diffs) for bit_index in range(8)
    )
    row_hamming_weights = tuple(diff.count("1") for diff in valid_diffs)
    full_bit_labels = tuple(
        _bit_label(bit_index)
        for bit_index, zero_count in enumerate(zero_counts)
        if example_count > 0 and zero_count == example_count
    )
    maximal_zero_diff_blocks = _find_maximal_zero_diff_blocks(
        valid_diffs,
        min_rows=min_rows,
        min_bits=min_bits,
    )
    exact_row_indices = tuple(
        row_index for row_index, weight in enumerate(row_hamming_weights) if weight == 0
    )
    near_row_indices_1 = tuple(
        row_index for row_index, weight in enumerate(row_hamming_weights) if weight == 1
    )
    near_row_indices_2 = tuple(
        row_index for row_index, weight in enumerate(row_hamming_weights) if weight == 2
    )

    largest_block = maximal_zero_diff_blocks[0] if maximal_zero_diff_blocks else None
    return DiffColumnAnalysis(
        example_count=example_count,
        zero_counts=zero_counts,
        row_hamming_weights=row_hamming_weights,
        full_bit_labels=full_bit_labels,
        maximal_zero_diff_blocks=maximal_zero_diff_blocks,
        exact_row_indices=exact_row_indices,
        near_row_indices_1=near_row_indices_1,
        near_row_indices_2=near_row_indices_2,
        largest_partial_block_area=largest_block.area if largest_block else 0,
        largest_partial_block_rows=len(largest_block.row_indices)
        if largest_block
        else 0,
        largest_partial_block_bits=len(largest_block.bit_labels)
        if largest_block
        else 0,
        sum_partial_block_areas=sum(block.area for block in maximal_zero_diff_blocks),
        exact_rows=len(exact_row_indices),
        near_rows_1=len(near_row_indices_1),
        near_rows_2=len(near_row_indices_2),
    )


def extract_visible_candidate_features(
    *,
    primary_diffs: list[str],
    secondary_diffs: dict[str, list[str]],
    min_rows: int = 2,
    min_bits: int = 3,
) -> VisibleCandidateFeatures:
    """Convert rendered diff columns into deterministic ranking features."""
    primary = analyze_diff_column(
        primary_diffs,
        min_rows=min_rows,
        min_bits=min_bits,
    )
    secondary = tuple(
        (
            column_name,
            analyze_diff_column(
                column_diffs,
                min_rows=min_rows,
                min_bits=min_bits,
            ),
        )
        for column_name, column_diffs in sorted(secondary_diffs.items())
    )
    return VisibleCandidateFeatures(
        primary=primary,
        secondary=secondary,
        primary_full_bits=len(primary.full_bit_labels),
        largest_primary_partial_block_area=primary.largest_partial_block_area,
        largest_primary_partial_block_rows=primary.largest_partial_block_rows,
        largest_primary_partial_block_bits=primary.largest_partial_block_bits,
        sum_primary_partial_block_areas=primary.sum_partial_block_areas,
        secondary_full_bits_total=sum(
            len(analysis.full_bit_labels) for _, analysis in secondary
        ),
        secondary_partial_block_area_total=sum(
            analysis.sum_partial_block_areas for _, analysis in secondary
        ),
        primary_exact_rows=primary.exact_rows,
        primary_near_rows_1=primary.near_rows_1,
        primary_near_rows_2=primary.near_rows_2,
    )


def extract_visible_candidate_features_from_relation_evidence(
    *,
    primary_relation: object,
    secondary_relations: tuple[object, ...],
) -> VisibleCandidateFeatures:
    primary = primary_relation.analysis
    secondary = tuple(
        (relation.target_column, relation.analysis)
        for relation in sorted(
            secondary_relations, key=lambda relation: relation.target_column
        )
    )
    return VisibleCandidateFeatures(
        primary=primary,
        secondary=secondary,
        primary_full_bits=len(primary.full_bit_labels),
        largest_primary_partial_block_area=primary.largest_partial_block_area,
        largest_primary_partial_block_rows=primary.largest_partial_block_rows,
        largest_primary_partial_block_bits=primary.largest_partial_block_bits,
        sum_primary_partial_block_areas=primary.sum_partial_block_areas,
        secondary_full_bits_total=sum(
            len(analysis.full_bit_labels) for _, analysis in secondary
        ),
        secondary_partial_block_area_total=sum(
            analysis.sum_partial_block_areas for _, analysis in secondary
        ),
        primary_exact_rows=primary.exact_rows,
        primary_near_rows_1=primary.near_rows_1,
        primary_near_rows_2=primary.near_rows_2,
    )


def build_visible_candidate_features_from_evidence_bundle(
    evidence_bundle: object,
) -> VisibleCandidateFeatures:
    primary_relation = None
    secondary_relations: list[object] = []
    for relation in evidence_bundle.relation_evidence:
        if relation.target_column == "OUT":
            primary_relation = relation
            continue
        secondary_relations.append(relation)
    if primary_relation is None:
        raise ValueError("candidate evidence bundle must include an OUT relation")
    return extract_visible_candidate_features_from_relation_evidence(
        primary_relation=primary_relation,
        secondary_relations=tuple(secondary_relations),
    )


def build_visible_candidate_features(
    *,
    candidate_values: list[str],
    out_values: list[str],
    materialized_columns: list["VisibleColumnRecord"],
    example_count: int,
    min_rows: int = 2,
    min_bits: int = 3,
) -> VisibleCandidateFeatures:
    """Build scheduler features directly from candidate-visible values."""
    primary_diffs: list[str] = []
    secondary_diffs: dict[str, list[str]] = {
        col.column_id: [] for col in materialized_columns
    }

    for row_index in range(example_count):
        candidate_value = (
            candidate_values[row_index] if row_index < len(candidate_values) else "?"
        )
        out_value = out_values[row_index] if row_index < len(out_values) else "?"
        diff_out = _xor_bits(candidate_value, out_value)
        if diff_out != "?":
            primary_diffs.append(diff_out)

        for col in materialized_columns:
            step_name = col.column_id
            step_value = col.rows[row_index] if row_index < len(col.rows) else "?"
            diff_step = _xor_bits(candidate_value, step_value)
            if diff_step != "?":
                secondary_diffs[step_name].append(diff_step)

    return extract_visible_candidate_features(
        primary_diffs=primary_diffs,
        secondary_diffs=secondary_diffs,
        min_rows=min_rows,
        min_bits=min_bits,
    )


def format_full_match_summaries(analysis: DiffColumnAnalysis) -> str:
    return ", ".join(analysis.full_bit_labels) if analysis.full_bit_labels else "None"


def format_partial_block_summaries(analysis: DiffColumnAnalysis) -> str:
    if not analysis.maximal_zero_diff_blocks:
        return "None"

    return "; ".join(
        "rows [{rows}] x bits [{bits}] (area {area})".format(
            rows=", ".join(str(row_index) for row_index in block.row_indices),
            bits=", ".join(block.bit_labels),
            area=block.area,
        )
        for block in analysis.maximal_zero_diff_blocks
    )


def format_exact_near_row_summaries(analysis: DiffColumnAnalysis) -> str:
    def _format_rows(rows: tuple[int, ...]) -> str:
        return ", ".join(str(row_index) for row_index in rows) if rows else "None"

    return (
        f"Exact rows: {_format_rows(analysis.exact_row_indices)}; "
        f"Near rows (1 off): {_format_rows(analysis.near_row_indices_1)}; "
        f"Near rows (2 off): {_format_rows(analysis.near_row_indices_2)}"
    )


def build_visible_score_vector(
    features: VisibleCandidateFeatures,
) -> tuple[int, ...]:
    """Build the lexicographically ordered visible-evidence score vector."""
    return (
        features.primary_full_bits,
        features.largest_primary_partial_block_area,
        features.largest_primary_partial_block_rows,
        features.largest_primary_partial_block_bits,
        features.sum_primary_partial_block_areas,
        features.secondary_full_bits_total,
        features.secondary_partial_block_area_total,
        features.primary_exact_rows,
        features.primary_near_rows_1,
        features.primary_near_rows_2,
    )


def build_visible_score_bounds(
    *,
    example_count: int,
    secondary_count: int,
    min_rows: int = 2,
    min_bits: int = 3,
) -> tuple[int, ...]:
    """Build explicit mixed-radix bounds for the visible score vector."""
    del min_bits

    if example_count < min_rows:
        max_partial_block_area_sum = 0
    else:
        max_partial_block_area_sum = sum(
            comb(example_count, row_count) * row_count * 8
            for row_count in range(min_rows, example_count + 1)
        )

    return (
        8,
        example_count * 8,
        example_count,
        8,
        max_partial_block_area_sum,
        secondary_count * 8,
        secondary_count * max_partial_block_area_sum,
        example_count,
        example_count,
        example_count,
    )


def pack_visible_score_vector(
    score_vector: tuple[int, ...],
    bounds: tuple[int, ...],
) -> int:
    """Pack a visible score vector into one integer."""
    if len(score_vector) != len(bounds):
        raise ValueError("score vector and bounds must have the same length")

    packed = 0
    for value, bound in zip(score_vector, bounds, strict=True):
        if value < 0 or value > bound:
            raise ValueError(f"score value {value} outside bound 0..{bound}")
        packed = packed * (bound + 1) + value
    return packed


def rank_visible_candidates(
    *,
    visible_candidates: list[VisibleCandidate],
    out_values: list[str],
    materialized_columns: list["VisibleColumnRecord"],
    example_count: int,
    candidate_evidence_bundles: dict[tuple[str, str], object] | None = None,
    min_rows: int = 2,
    min_bits: int = 3,
) -> list[RankedVisibleCandidate]:
    """Rank the full visible ready set using Phase 2 visible evidence only."""
    bounds = build_visible_score_bounds(
        example_count=example_count,
        secondary_count=len(materialized_columns),
        min_rows=min_rows,
        min_bits=min_bits,
    )
    ranked: list[RankedVisibleCandidate] = []
    for visible_candidate in visible_candidates:
        evidence_bundle = None
        if candidate_evidence_bundles is not None:
            evidence_bundle = candidate_evidence_bundles.get(
                (visible_candidate.label, visible_candidate.expression)
            )
        features = (
            build_visible_candidate_features_from_evidence_bundle(evidence_bundle)
            if evidence_bundle is not None
            else build_visible_candidate_features(
                candidate_values=visible_candidate.rows,
                out_values=out_values,
                materialized_columns=materialized_columns,
                example_count=example_count,
                min_rows=min_rows,
                min_bits=min_bits,
            )
        )
        # Compute Phase 06 diagnostics
        from .residuals import compute_residual

        example_out = out_values[:-1]
        c_examples = visible_candidate.rows[:-1]

        # Support is computed against the target row
        support = compute_residual(visible_candidate.rows[-1], out_values[-1])

        # Bitmasks for match rows and out rows
        example_mask = 0
        for i, (c_v, o_v) in enumerate(zip(c_examples, example_out)):
            if c_v == o_v:
                example_mask |= 1 << i

        out_mask = 0  # Not strictly defined in README but implied by field name
        if visible_candidate.rows[-1] == out_values[-1]:
            out_mask = 1

        score_vector = build_visible_score_vector(features)
        ranked.append(
            RankedVisibleCandidate(
                candidate=visible_candidate,
                packed_score=pack_visible_score_vector(score_vector, bounds),
                support=support,
                example_mask=example_mask,
                out_mask=out_mask,
            )
        )

    ranked.sort(
        key=lambda entry: (
            -entry.packed_score,
            entry.candidate.consumed_node_ids,
            entry.candidate.label,
        )
    )
    return ranked


def build_phase06_shown_candidates(
    *,
    visible_candidates: list[VisibleCandidate],
    visible_source_values: dict[str, list[str]],
    out_values: list[str],
    materialized_columns: list["VisibleColumnRecord"],
    example_count: int,
    candidate_evidence_bundles: dict[tuple[str, str], object] | None = None,
    min_rows: int = 2,
    min_bits: int = 3,
) -> Phase06ShownCandidates:
    """Build the eligible set and an optional contrast candidate for Phase 06."""
    # 1. Rank the on-formula (eligible) candidates
    eligible_ranked = rank_visible_candidates(
        visible_candidates=[c for c in visible_candidates if c.is_on_formula],
        out_values=out_values,
        materialized_columns=materialized_columns,
        example_count=example_count,
        candidate_evidence_bundles=candidate_evidence_bundles,
        min_rows=min_rows,
        min_bits=min_bits,
    )
    if not eligible_ranked:
        raise ValueError("No eligible candidates found in frontier")

    eligible = tuple(eligible_ranked)

    final_raw_expressions = {
        entry.candidate.raw_expression or entry.candidate.expression
        for entry in eligible
        if entry.candidate.rows[:example_count] == out_values[:example_count]
    }

    # 2. If final step, no contrast
    if len(final_raw_expressions) == 1:
        return Phase06ShownCandidates(eligible=eligible, contrast=None)

    # 3. Identify the weakest eligible score for the contrast floor
    eligible_floor = eligible[-1].packed_score

    # 4. Build and rank the off-formula (negative) vocabulary
    excluded_expressions = {c.candidate.expression for c in eligible}
    negative_vocab = build_negative_vocabulary(
        visible_source_values=visible_source_values,
        exclude_expressions=excluded_expressions,
    )

    if not negative_vocab:
        # If no legal off-formula candidate exists, this is an invariant failure per plan
        raise RuntimeError(
            "No legal off-formula candidates available for contrast selection"
        )

    negative_ranked = rank_visible_candidates(
        visible_candidates=negative_vocab,
        out_values=out_values,
        materialized_columns=materialized_columns,
        example_count=example_count,
        candidate_evidence_bundles=candidate_evidence_bundles,
        min_rows=min_rows,
        min_bits=min_bits,
    )

    # 5. Contrast selection: prefer highest-ranked off-formula strictly weaker than eligible_floor
    contrast_candidates = [
        c for c in negative_ranked if c.packed_score < eligible_floor
    ]
    if contrast_candidates:
        contrast = contrast_candidates[0]
    else:
        # Fallback to the best overall off-formula if none are strictly weaker
        contrast = negative_ranked[0]

    return Phase06ShownCandidates(eligible=eligible, contrast=contrast)


def _render_node_expression(
    dag: list[DagNode],
    node_id: int,
    cache: dict[int, str],
) -> str:
    if node_id in cache:
        return cache[node_id]

    node = dag[node_id]
    if node.operator is None:
        cache[node_id] = node.label
        return node.label

    arguments = [
        _render_node_expression(dag, dep_id, cache) for dep_id in node.dependencies
    ]
    expression = f"{node.label}({','.join(arguments)})"
    cache[node_id] = expression
    return expression


def _load_node_values(
    evaluator_state: dict[str, list[str]],
    node_id: int,
) -> list[str]:
    return evaluator_state.get(f"_node_{node_id}", [])


def _build_direct_visible_candidate(
    *,
    node: DagNode,
    expression: str,
    raw_expression: str,
    values: list[str],
    source_node_ids: tuple[int, ...],
) -> VisibleCandidate:
    return VisibleCandidate(
        label=node.label,
        expression=expression,
        rows=values,
        operator=node.operator or node.label,
        amount=node.amount,
        is_on_formula=True,
        consumed_node_ids=(node.node_id,),
        source_node_ids=source_node_ids,
        raw_expression=raw_expression,
    )


def _build_fused_expression(child: DagNode, child_expression: str) -> str:
    return f"NOT_{child.label}{child_expression[len(child.label) :]}"


def _build_fused_visible_candidate(
    *,
    wrapper: DagNode,
    child: DagNode,
    child_expression: str,
    child_raw_expression: str,
    values: list[str],
) -> VisibleCandidate:
    label = f"NOT_{child.label}"
    return VisibleCandidate(
        label=label,
        expression=_build_fused_expression(child, child_expression),
        rows=values,
        operator=f"NOT_{child.operator}",
        amount=child.amount,
        is_on_formula=True,
        consumed_node_ids=(child.node_id, wrapper.node_id),
        source_node_ids=(child.node_id, wrapper.node_id),
        raw_expression=_build_fused_expression(child, child_raw_expression),
    )


def build_visible_frontier(
    *,
    dag: list[DagNode],
    evaluator_state: dict[str, list[str]],
    processed_node_ids: set[int],
    materialized_expressions: set[str] | None = None,
    materialized_expression_tokens: dict[str, str] | None = None,
) -> list[VisibleCandidate]:
    """Build visible candidates from unresolved DAG work.

    The visible frontier may include direct ready nodes and fused unary
    ``NOT(child)`` candidates even though the execution DAG itself remains
    unchanged.
    """
    materialized = materialized_expressions or set()
    materialized_tokens = materialized_expression_tokens or {}
    expression_cache: dict[int, str] = {}
    visible_expression_cache: dict[int, str] = {}
    unresolved_nodes = [
        node
        for node in dag
        if node.operator is not None and node.node_id not in processed_node_ids
    ]
    unresolved_by_expression: dict[str, list[DagNode]] = {}
    for node in unresolved_nodes:
        expression = _render_node_expression(dag, node.node_id, expression_cache)
        unresolved_by_expression.setdefault(expression, []).append(node)

    def render_visible_expression(node_id: int) -> str:
        if node_id in visible_expression_cache:
            return visible_expression_cache[node_id]

        node = dag[node_id]
        if node.operator == "NOT" and len(node.dependencies) == 1:
            child = dag[node.dependencies[0]]
            if child.operator in _FUSED_UNARY_NOT_OPERATORS:
                child_raw_expression = _render_node_expression(
                    dag, child.node_id, expression_cache
                )
                fused_raw_expression = _build_fused_expression(
                    child, child_raw_expression
                )
                token = materialized_tokens.get(fused_raw_expression)
                if token is not None:
                    visible_expression_cache[node_id] = token
                    return token

        raw_expression = _render_node_expression(dag, node_id, expression_cache)
        token = materialized_tokens.get(raw_expression)
        if token is not None:
            visible_expression_cache[node_id] = token
            return token

        if node.operator is None:
            visible_expression_cache[node_id] = node.label
            return node.label

        arguments = [render_visible_expression(dep_id) for dep_id in node.dependencies]
        expression = f"{node.label}({','.join(arguments)})"
        visible_expression_cache[node_id] = expression
        return expression

    ready_direct_nodes = [
        node
        for node in unresolved_nodes
        if all(dep_id in processed_node_ids for dep_id in node.dependencies)
    ]

    fused_wrappers: list[DagNode] = []
    suppressed_direct_ids: set[int] = set()
    for node in unresolved_nodes:
        if node.operator != "NOT" or len(node.dependencies) != 1:
            continue

        child_id = node.dependencies[0]
        if child_id in processed_node_ids:
            continue

        child = dag[child_id]
        if child.operator not in _FUSED_UNARY_NOT_OPERATORS:
            continue
        if not all(dep_id in processed_node_ids for dep_id in child.dependencies):
            continue

        fused_wrappers.append(node)
        child_expression = _render_node_expression(dag, child.node_id, expression_cache)
        has_other_unresolved_direct = any(
            other.node_id != child.node_id
            for other in unresolved_by_expression.get(child_expression, [])
        )
        if not has_other_unresolved_direct:
            suppressed_direct_ids.add(child.node_id)

    visible_candidates: list[VisibleCandidate] = []
    seen_expressions: set[str] = set()
    for node in ready_direct_nodes:
        if node.node_id in suppressed_direct_ids:
            continue

        raw_expression = _render_node_expression(dag, node.node_id, expression_cache)
        if raw_expression in materialized:
            continue

        expression = render_visible_expression(node.node_id)
        if expression in seen_expressions:
            continue

        source_node_ids = tuple(
            sorted(n.node_id for n in unresolved_by_expression.get(raw_expression, []))
        )
        visible_candidates.append(
            _build_direct_visible_candidate(
                node=node,
                expression=expression,
                raw_expression=raw_expression,
                values=_load_node_values(evaluator_state, node.node_id),
                source_node_ids=source_node_ids or (node.node_id,),
            )
        )
        seen_expressions.add(expression)

    for wrapper in fused_wrappers:
        child = dag[wrapper.dependencies[0]]
        child_raw_expression = _render_node_expression(
            dag, child.node_id, expression_cache
        )
        fused_raw_expression = _build_fused_expression(child, child_raw_expression)
        if fused_raw_expression in materialized:
            continue

        child_expression = render_visible_expression(child.node_id)
        fused_expression = _build_fused_expression(child, child_expression)
        if fused_expression in seen_expressions:
            continue

        visible_candidates.append(
            _build_fused_visible_candidate(
                wrapper=wrapper,
                child=child,
                child_expression=child_expression,
                child_raw_expression=child_raw_expression,
                values=_load_node_values(evaluator_state, wrapper.node_id),
            )
        )
        seen_expressions.add(fused_expression)

    visible_candidates.sort(
        key=lambda candidate: (candidate.consumed_node_ids, candidate.label)
    )
    return visible_candidates


def build_negative_vocabulary(
    *,
    visible_source_values: dict[str, list[str]],
    exclude_expressions: set[str] | None = None,
    exclude_labels: set[str] | None = None,
) -> list[VisibleCandidate]:
    """Generate deterministic off-formula visible candidates.

    Negatives are synthesized from the current visible source expressions,
    including fused unary-not forms such as ``NOT_SHL_1(IN)``.
    """
    excluded_expressions = set(exclude_expressions or ())
    excluded_labels = set(exclude_labels or ())
    negatives: list[VisibleCandidate] = []

    for source_expression in sorted(visible_source_values):
        source_values = visible_source_values[source_expression]
        for op, amount in _SINGLE_OP_VOCAB:
            label = _make_label(op, amount)
            expression = f"{label}({source_expression})"
            if label not in excluded_labels and expression not in excluded_expressions:
                direct_values = _apply_single_op(op, amount, source_values)
                negatives.append(
                    VisibleCandidate(
                        label=label,
                        expression=expression,
                        rows=direct_values,
                        operator=op,
                        amount=amount,
                        is_on_formula=False,
                        consumed_node_ids=(),
                        source_node_ids=(),
                        raw_expression=expression,
                    )
                )
                excluded_expressions.add(expression)

            if op not in _FUSED_UNARY_NOT_OPERATORS:
                continue

            fused_label = f"NOT_{label}"
            fused_expression = f"{fused_label}({source_expression})"
            if (
                fused_label in excluded_labels
                or fused_expression in excluded_expressions
            ):
                continue

            fused_values = _apply_single_op(
                "NOT",
                None,
                _apply_single_op(op, amount, source_values),
            )
            negatives.append(
                VisibleCandidate(
                    label=fused_label,
                    expression=fused_expression,
                    rows=fused_values,
                    operator=f"NOT_{op}",
                    amount=amount,
                    is_on_formula=False,
                    consumed_node_ids=(),
                    source_node_ids=(),
                    raw_expression=fused_expression,
                )
            )
            excluded_expressions.add(fused_expression)

    negatives.sort(key=lambda candidate: (candidate.expression, candidate.label))
    return negatives


def select_winner(candidates: list[Candidate]) -> Candidate:
    """Select the winner from on-formula candidates by highest support.

    Ties are broken by lowest node_id for stability.
    """
    on_formula = [c for c in candidates if c.is_on_formula]
    if not on_formula:
        raise ValueError("No on-formula candidates to select from")
    return min(on_formula, key=lambda c: (-c.support.support_score(), c.node_id))


def _apply_single_op(op: str, amount: int | None, values: list[str]) -> list[str]:
    """Apply a single unary operator to a batch of values."""
    results = []
    for v in values:
        if v == "?":
            results.append("?")
            continue
        if op == "NOT":
            results.append(not_bits(v))
        elif op == "SHL":
            results.append(shl(v, amount or 0))
        elif op == "SHR":
            results.append(shr(v, amount or 0))
        elif op == "ROTL":
            results.append(rotl(v, amount or 0))
        elif op == "ROTR":
            results.append(rotl(v, (8 - (amount or 0)) % 8))
        else:
            results.append("?")
    return results


def _make_label(op: str, amount: int | None) -> str:
    if amount is not None:
        return f"{op}_{amount}"
    return op


def generate_negatives(
    *,
    ready_values: dict[str, list[str]],
    count: int,
    preferred_label: str = "",
    formula_node_ids: set[int] | None = None,
    exclude_labels: set[str] | None = None,
) -> list[Candidate]:
    """Generate off-formula single-operator negatives to pad candidate list.

    Excludes operators matching the preferred_label or in exclude_labels.
    """
    if count <= 0:
        return []

    in_values = ready_values.get("IN", [])
    if not in_values:
        return []

    # Build candidates, excluding the preferred operator
    scored: list[tuple[int, Candidate]] = []
    for idx, (op, amount) in enumerate(_SINGLE_OP_VOCAB):
        label = _make_label(op, amount)
        if label == preferred_label:
            continue
        if exclude_labels and label in exclude_labels:
            continue

        values = _apply_single_op(op, amount, in_values)

        scored.append(
            (
                idx,
                Candidate(
                    node_id=-(idx + 1),
                    operator=op,
                    amount=amount,
                    label=label,
                    rows=values,
                    support=ResidualMask.unknown(),
                    is_on_formula=False,
                ),
            )
        )

    # Sort by index for determinism, take count
    scored.sort(key=lambda x: x[0])
    return [c for _, c in scored[:count]]
