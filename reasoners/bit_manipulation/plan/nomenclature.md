# Bit Reasoner Nomenclature

This document defines the vocabulary for the native bit-manipulation reasoner docs and DTOs.

The goal is to avoid overloaded names, especially `target`, and to keep the public proof artifact aligned with the later LLM rewrite layer. The solver may use the known formula privately as a prior, but the public DTO should expose only current visible evidence, current frontier candidates, computation, validation, and materialization.

## Core Row Terms

Support row:

An example row with known `IN` and known `OUT`. Support rows are the only rows that can provide observed output evidence.

Query row:

The additional row whose answer must be computed. It has known `IN` and unknown `OUT`. When referencing old code, this may be called `query_row` (old target row).

Target input:

The 8-bit `IN` value in the query row. Reserve `target_input` for this value only.

Gold answer:

The hidden correct `OUT` value for the query row. It is not available to the public proof and must not be used as evidence.

Computed query value:

The value produced by a candidate or materialized column on the query row. This is not an observed value and must not be compared to `OUT` during public validation.

## Output Terms

Support output:

The visible `OUT` value on a support row.

Observed output value:

The concrete support-row output value used in pattern evidence or validation. Use field names such as `observed_out_value`, `observed_out_slice`, and `observed_out_bit`.

Expected result value:

The value predicted by an operation, relation, or detector pattern on a support row. Use field names such as `expected_result_value`, `expected_result_slice`, and `expected_result_bit`.

Output reference:

The public right-side reference for support-row comparisons. Use `support_output_ref = "OUT"` or `comparison_ref = "OUT"` when the compared value is support-row `OUT`.

## Candidate And Materialization Terms

Frontier candidate:

A step-local value being evidenced, computed, validated, and then materialized in the current step. Use ids such as `candidate_1` and `candidate_2` before public `Col_N` ids are assigned.

Candidate frontier:

The set of frontier candidates in the current step. The public DTO should not include rejected, off-formula, or contrast candidates in v1.

Operation hypothesis:

The current operation supported by visible pattern evidence. It carries the exact expression, source columns, result column id, source visibility, pattern evidence, computation, and validation data needed for one materialization.

Result column:

The public `Col_N` assigned during materialization. Use `result_column_id`, not `target_column_id`.

Subject ref:

The object an evidence record is about. Before materialization this is usually a frontier candidate id such as `candidate_1`; after materialization it can be a public column id such as `Col_3`.

Materialization:

The moment a frontier candidate becomes a public result column and is appended to the visible trace.

## Private Prior And Public DTO Boundary

Private formula prior:

The solver may privately use the known correct formula to restrict attention to on-formula frontier operations. This is an implementation prior, not public proof content.

Public DTO boundary:

The DTO must expose only current-step visible trace facts, frontier candidates, source columns visible before the step, support-row `OUT`, computed values, validation, and materialization deltas.

Public rewrite stance:

The later LLM rewrite layer should be able to describe the proof as step-by-step reasoning from visible evidence. The DTO must not force rewrite language that sounds like formula lookahead, private planning, or negative search.

## Preferred Field Names

Use these names in new DTO sketches:

- `query_row`, not `target_row`
- `target_input`, only for the query row `IN` value
- `computed_query_value`, not `target_value`
- `query_row_computed`, not `target_row_computed`
- `query_row_index`, not `target_row_index`
- `result_column_id`, not `target_column_id`
- `support_output_ref`, not `target_column_id="OUT"`
- `observed_out_value`, not `observed_target_value`
- `expected_result_value`, not `expected_target_value`
- `subject_ref`, not `target_ref`
- `comparison_ref`, not `comparison_target`
- `frontier_candidate`, not `planned candidate`
- `hypothesis expression`, not `planned expression` in public DTO-facing sections
- `hypothesis source columns`, not `planned source columns` in public DTO-facing sections
- `current-step materialization`, not `planned materialization` in public DTO-facing sections

## Forbidden Public DTO Language

Avoid these in new public DTO fields and rewrite-facing documentation:

- `target_column_id`
- `observed_target_value`
- `expected_target_value`
- `target_value` when it means a computed query-row value
- `target_row` when it means the query row
- `planned candidate`
- `future column`
- `future step`
- `planned parent node`
- private formula DAG node ids
- rejected/off-formula candidate language
- negative contrast sets

Old names may appear sparingly only when referencing old reasoner code, using the new term first and the old name in parentheses.

## Examples

Support-row pattern evidence:

```text
row_id = Row_2
subject_ref = candidate_1
source_values = {Col_1: 10110000, Col_2: 00110011}
support_output_ref = OUT
observed_out_value = 10011111
expected_result_value = 10011111
```

Query-row computation:

```text
query_row.input = target_input
subject_ref = candidate_1
source_values = {Col_1: 01000000, Col_2: 11110000}
computed_query_value = 10110000
observed_out_value = unavailable
```

Materialization:

```text
candidate_1 -> Col_3
result_column_id = Col_3
expression = XOR(Col_1,Col_2)
computed_query_value = 10110000
```
