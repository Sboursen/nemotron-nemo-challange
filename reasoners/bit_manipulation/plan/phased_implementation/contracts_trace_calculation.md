# Standalone Contract: Column Trace, Calculation, And Final Answer

This file is the local source of truth for public column planning, visible trace scheduling, mechanical calculation, and root/final-answer validation.

## Column Plan Node

```python
@dataclass(frozen=True)
class ColumnPlanNode:
    dto_kind: Literal["public"]
    column_id: str
    step_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    is_root: bool
```

`column_plan` is a public materialization schedule derived from the private formula DAG. It says which visible public columns are materialized, in which step, from which public sources, and with which public expression. It is not formula provenance and must not include private formula DAG node ids.

## Lowering And Ordering

- Lowering starts from a parsed and normalized formula AST.
- Traverse the normalized formula tree with deterministic post-order DFS.
- Preserve artifact argument order for first public occurrence.
- Assign each unique operation node a first-seen traversal index.
- Derive materialization waves from dependency visibility, with ties by first-seen traversal index.
- `Col_N` is assigned only to operation nodes, never to `IN`.
- If the same canonical subexpression appears multiple times, assign one `Col_N` at first materialization and reuse it later.
- If the root has already been materialized because of deduping, mark that existing `Col_N` as `is_root=True`; do not create a duplicate root column.
- If no progress is possible while unmaterialized operation nodes remain, hard-fail with a column-plan lowering/source-policy failure.

## Materialization Waves

- `Step_1` materializes all unique required unary leaves in traversal order.
- `Step_2` materializes every composition node whose sources are visible before `Step_2`.
- Later `Step_N` materializes every remaining composition node whose sources are visible before `Step_N`.
- A source is visible if it is `IN` or an already-materialized `Col_N` from a prior completed step.
- Columns created inside a step become visible only after the step completes.
- Multiple independent composition nodes can materialize in the same step.
- Same-wave candidates are never visible to each other as materialization sources.

## Source Policy

Legal materialization sources:

- `IN`, always visible.
- Prior-step `Col_N` columns.

Forbidden materialization sources:

- `OUT`.
- diff columns.
- private aliases.
- inline nested expressions.
- private formula ids.
- future/unknown columns.
- current same-wave candidates.

Repeated operands are legal if they come from the formula. Expressions such as `XOR(Col_1,Col_1)`, `AND(Col_1,Col_1)`, `OR(Col_1,Col_1)`, `MAJ(Col_1,Col_1,Col_2)`, and `CHOICE(Col_1,Col_2,Col_2)` stay explicit. `source_refs` may contain duplicate refs.

## Public Expression Rendering

- Use no spaces.
- Use only `IN` and `Col_N` as public source refs.
- Unary examples: `SHL_1(IN)`, `SHR_4(IN)`, `ROTL_3(IN)`, `NOT(IN)`, `NOT_SHL_7(IN)`, `NOT_SHR_2(IN)`, `NOT_ROTL_5(IN)`.
- Composition examples: `XOR(Col_1,Col_2)`, `AND(IN,Col_1)`, `CHOICE(Col_1,IN,Col_2)`.
- For commutative public expression rendering, sort refs by public source order: `IN` first, then `Col_N` numerically.
- For `CHOICE`, preserve selector, true-source, false-source order exactly.
- `MAJ` is symmetric for canonical-key deduping but public source ordering still follows `IN`, then ascending `Col_N`.

## Step And Materialization Records

```python
@dataclass(frozen=True)
class BitProofStep:
    dto_kind: Literal["public"]
    step_id: str
    visible_columns_before: tuple[str, ...]
    candidate_frontier_validation: StepCandidateFrontierValidation | None
    materializations: tuple[Materialization, ...]
    visible_columns_after: tuple[str, ...]


@dataclass(frozen=True)
class Materialization:
    dto_kind: Literal["public"]
    step_id: str
    candidate_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    hypothesis: OperationHypothesis
    computed_column: ComputedColumn
    validation: ColumnValidation
    visible_trace_delta: VisibleTraceDelta


@dataclass(frozen=True)
class VisibleTraceDelta:
    dto_kind: Literal["public"]
    added_column_id: str
    added_expression: str
    visible_columns_before: tuple[str, ...]
    visible_columns_after: tuple[str, ...]
    values_by_row: Mapping[str, str]
    computed_query_value: str
```

`VisibleTraceDelta` must make these facts checkable without prose: the column did not exist before the step, the expression was computed from visible sources, support/query values were computed, and the column is visible after the step.

## Mechanical Calculation

```python
@dataclass(frozen=True)
class ComputedColumn:
    dto_kind: Literal["public"]
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    row_values: tuple[ComputedRowValue, ...]
    computed_query_value: str


@dataclass(frozen=True)
class ComputedRowValue:
    dto_kind: Literal["public"]
    row_id: str
    is_query_row: bool
    source_values: Mapping[str, str]
    computed_value: str
    bit_calculations: tuple[BitCalculation, ...]


@dataclass(frozen=True)
class BitCalculation:
    dto_kind: Literal["public"]
    bit: int
    bit_label: str
    source_bits: Mapping[str, int]
    computed_bit: int
```

Every materialized column emits a full `ComputedColumn` matrix. Every support row and the query row emit `ComputedRowValue`. Every computed row emits one `BitCalculation` for each bit `b7..b0` in descending public bit order.

For `XOR(Col_1,Col_2)`, each bit calculation records both source bits and the computed XOR bit. For `CHOICE(selector,true,false)`, each bit calculation records selector, true-source, false-source, and computed bit. For unary operations, each bit calculation records the input bit or constant edge value used to produce the output bit.

## Root Validation And Final Answer

Root support-row comparison to `OUT` is full-row and full-bit; every support row and every bit must be checkable. The root column must match every support-row `OUT` exactly.

```python
@dataclass(frozen=True)
class FinalAnswerPath:
    dto_kind: Literal["public"]
    source: Literal["materialized_public_root_column"]
    step_id: str
    root_column_id: str
    root_expression: str
    computed_query_value: str
    final_answer: str
    boxed_final_answer: str
```

Final-answer invariants:

- `final_answer` is an 8-bit binary string.
- `final_answer == final_answer_path.computed_query_value`.
- `final_answer == root_column.computed_query_value`.
- `boxed_final_answer == f"\\boxed{{{final_answer}}}"`.
- No anonymous composition evidence is used as a final-answer path.
- Neither optional rewrite nor deterministic fallback rendering may alter the locked answer.

## Required Stress Plan

For fixture `0ec17d2e`, the normalized stress formula lowers as:

```text
Step_1:
  Col_1 = NOT_SHL_4(IN)
  Col_2 = ROTL_2(IN)
  Col_3 = NOT_SHR_1(IN)
  Col_4 = SHR_1(IN)

Step_2:
  Col_5 = OR(Col_2,Col_3)
  Col_6 = XOR(Col_2,Col_4)

Step_3:
  Col_7 = AND(Col_1,Col_5)

Step_4:
  Col_8 = XOR(Col_6,Col_7)
```

`Col_8` is the root and its query value is `00111111`.
