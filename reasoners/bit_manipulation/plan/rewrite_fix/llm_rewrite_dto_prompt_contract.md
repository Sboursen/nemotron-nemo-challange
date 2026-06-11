# LLM Rewrite DTO Prompt Contract

## 1. Title And Scope

This document defines the public DTO/input contract for the bit-manipulation natural CoT rewrite path. The same structured input must feed both:

- deterministic fallback CoT rendering with no LLM
- optional LLM rewrite that turns public structured solver output into the natural CoT shape in `model_cot_template.md`

This is a data contract and prompt contract. It is not a reasoner code-change plan, renderer implementation plan, manual CoT exemplar, debug-export format, or private formula provenance spec.

The contract name should be `BitRewriteInput`, or a versioned successor such as `BitRewriteInputV2`. It is a public rewrite-facing DTO derived from a validated `BitProofDTO`. It must contain enough row, column, position, bit, materialization, validation, and formula replay data for a renderer or LLM to write the final markdown without inventing arithmetic.

The final rendered CoT must follow `model_cot_template.md` exactly. It must be a public proof-style answer, not a DTO dump.

## 2. DTO Vs DOT

Use `DTO`.

No literal Graphviz/DOT format was found in the requested bit-manipulation source files. The code and docs consistently use `DTO` for public proof and rewrite payloads, including `BitProofDTO`, `BitProofRow`, `BitRewriteInput`, `serialize_bit_proof_dto()`, and `serialize_bit_rewrite_input()`.

If a future graph visualization is added, it should remain separate from this rewrite contract. The LLM path must consume structured public DTO JSON, not DOT graph text.

## 3. Design Principles

- Public-only data: include support-row `IN`, support-row `OUT`, query-row `query_input`, public columns, public evidence packets, public materialization values, root support-output validation, deterministic formula replay, and the locked final answer. Do not expose hidden query-row `OUT`.
- No private answer leakage: the only query-row answer value allowed is the validated final replay value, carried as `final_answer` and `boxed_final_answer`. This is the solver-computed result, not an observed query `OUT`.
- Support `OUT` is evidence/check data only. It must never appear as an operation source.
- No candidate ids in the LLM-facing/public rendered layer. Internal implementation may still have `candidate_1`, but the DTO-to-prompt view should use `Col_N` and `Step_N` only.
- No `Target_Explaining_Bundle`, no private formula DAG ids, no canonical keys, no raw node ids, no debug evidence ids, no artifact paths, and no rejected/off-formula candidate evidence.
- Include enough row/position/bit data for the renderer and LLM to avoid arithmetic invention. Evidence rows must already contain normalized bit-position labels, source bits, named derived columns such as `NOT IN bits`, `expected OUT bits`, `forced OUT bits`, `majority OUT bits`, `selected operand bits`, support-row `OUT bits`, row statuses, and aggregate match counts.
- One shared contract must serve deterministic fallback and LLM rewrite. The fallback must not use a richer private object than the LLM path; the LLM must not consume raw report markdown.
- Preserve exact terminology from `model_cot_template.md`: `query_input`, `## Formula Search`, `## Found formula`, `## Formula replay`, `checked bit positions`, `source IN positions`, `checked OUT positions`, `expected OUT bits`, `forced OUT bits`, `majority OUT bits`, `selected operand bits`, `OUT bits`, and `full value`.
- The DTO may include debug-gated public formula/provenance fields for developer inspection, but they must be marked `render_policy: "debug_only"` and omitted from the LLM prompt unless explicitly testing provenance. The published CoT must not mention raw formula provenance.
- Root validation is special. Full-value comparison to `OUT full value` is allowed only for the root column. Intermediate composition evidence can be OUT-facing, but intermediate full materialization tables must not compare complete values to support-row `OUT`.
- Compact output is preferred. Renderers should use `Trace:`, `Sources:`, `Status:`, `Legend:`, `Mapping:`, and `Rule:` lines instead of repeated explanatory paragraphs when the table data already carries the proof.
- Partial, weak, missing-domain, alignment-only, and polarity-inverted evidence are valid public states. The renderer and LLM must state those limitations rather than upgrading weak evidence into standalone proof.
- Weak or masked Step_1 evidence may justify a materialized operand only as a structured operand for later or subsequent composition evidence. The DTO must carry that status with `materialization_rationale` or an equivalent renderer-facing field.

## 4. Proposed JSON-Like Schema

The shape below is exhaustive for the rewrite contract. Field names are intentionally renderer-facing. Implementations can use dataclasses, Pydantic, TypedDict, or plain dicts, but serialization should preserve this logical structure.

```json
{
  "schema_version": "bit_rewrite_input.v2",
  "dto_kind": "public",
  "problem_view": {
    "support_rows": [
      {
        "row_id": "Row_1",
        "row_role": "support",
        "input_value": "11000011",
        "output_value": "00000000"
      }
    ],
    "query_row": {
      "row_id": "Query_Row",
      "row_role": "query",
      "query_input": "00100001",
      "output_value": null
    },
    "bit_width": 8,
    "bit_order": "b7_to_b0",
    "allowed_public_labels": ["Row_N", "Query_Row", "Step_N", "Col_N"],
    "public_formula": {
      "normalized_full_formula": "AND(SHR_7(IN),NOT(IN))",
      "render_policy": "render_found_formula_only"
    },
    "formula_provenance_debug": {
      "render_policy": "debug_only_not_for_llm_prompt",
      "raw_formula_text": "AND(SHR7(IN),NOT(IN))",
      "normalizations": ["SHR7 -> SHR_7"]
    }
  },
  "columns": [
    {
      "column_id": "Col_1",
      "step_id": "Step_1",
      "expression": "SHR_7(IN)",
      "operator": "SHR",
      "source_refs": ["IN"],
      "query_value": "00000000",
      "support_values": {
        "Row_1": "00000001",
        "Row_2": "00000000"
      },
      "is_root": false,
      "materialization_rationale": "partial visible support; materialize as a structured operand because later composition evidence can test this operand's role"
    }
  ],
  "steps": [
    {
      "step_id": "Step_1",
      "visible_trace_before": ["IN"],
      "visible_trace_labels": {
        "trace_sentence": "The current visible trace has IN, support-row OUT, and query_input.",
        "operation_source_sentence": "Operation source: IN. OUT is evidence/check data only, not an operation source."
      },
      "operation_source_refs": ["IN"],
      "evidence_blocks": [],
      "materialization": {},
      "query_computations": [],
      "visible_trace_after": ["Col_1", "Col_2"]
    }
  ],
  "formula_replay": {
    "query_input": "00100001",
    "rows": [
      {
        "step_id": "Step_1",
        "column_id": "Col_1",
        "expression": "SHR_7(IN)",
        "source_refs": ["IN"],
        "source_values": {"IN": "00100001"},
        "calculation": "SHR_7(00100001)",
        "value": "00000000"
      }
    ],
    "final_column_id": "Col_3",
    "final_answer": "00000000"
  },
  "final_answer": {
    "source": "formula_replay.final_answer",
    "root_column_id": "Col_3",
    "raw_value": "00000000",
    "boxed_value": "\\boxed{00000000}",
    "must_render_exactly_once": true
  },
  "rendering_constraints": {
    "template": "model_cot_template.md",
    "required_section_order": [
      "# Bit manipulation proof",
      "## Support rows",
      "## Query row",
      "## Formula Search",
      "## Found formula",
      "## Formula replay",
      "## Boxed answer"
    ],
    "forbidden_terms": [
      "problem_id",
      "chosen_formula",
      "formula_dag",
      "canonical_key",
      "node_id",
      "artifact_metadata",
      "artifact_path",
      "formula_provenance",
      "validated_correct",
      "gold_answer",
      "prediction",
      "query OUT",
      "target OUT",
      "private",
      "debug",
      "Target_Explaining_Bundle",
      "candidate_",
      "PB_",
      "PE_",
      "VE_",
      "CMP_",
      "CE_",
      "VPO_",
      "OI_",
      "IO_VPO_",
      "## Column plan",
      "## Target evaluation"
    ]
  }
}
```

### `problem_view`

`problem_view` carries only prompt-visible facts and public normalized formula metadata.

Required fields:

- `support_rows`: ordered support rows with `row_id`, `row_role="support"`, `input_value`, and visible support `output_value`.
- `query_row`: `row_id="Query_Row"`, `row_role="query"`, `query_input`, and `output_value=null`.
- `bit_width`: `8` for current fixtures.
- `bit_order`: `b7_to_b0`.
- `allowed_public_labels`: public labels the final CoT may use.
- `public_formula.normalized_full_formula`: the public proof formula assembled from public columns/root, used in `## Found formula`.
- `public_formula.render_policy`: `render_found_formula_only` unless the field is omitted.

Optional debug-gated fields:

- `formula_provenance_debug.raw_formula_text`
- `formula_provenance_debug.normalizations`
- `formula_provenance_debug.render_policy="debug_only_not_for_llm_prompt"`

Debug-gated provenance may be retained in developer artifacts but must not be sent in `{natural_cot_input_json}` for production LLM rewriting.

### `columns`

Each public materialized column must appear once in public dependency/materialization order.

Required fields:

- `column_id`: `Col_N`.
- `step_id`: producing step.
- `expression`: public expression, for example `NOT_SHR_3(IN)` or `CHOICE(Col_1,Col_2,Col_3)`.
- `operator`: `NOT`, `SHL`, `SHR`, `ROTL`, `XOR`, `AND`, `OR`, `MAJ`, or `CHOICE`.
- `source_refs`: `IN` and/or prior visible `Col_N` refs only.
- `query_value`: computed query-row value for this column.
- `support_values`: complete 8-bit values by support row.
- `is_root`: whether this column is the root formula output.
- `materialization_rationale`: renderer-facing status explaining why the column is materialized. For weak, partial, masked, alignment-only, or missing-domain evidence, it must say the column is a materialized operand for later/subsequent composition evidence, not a standalone proof.

`columns` must not include candidate ids. If the implementation internally maps candidates to columns, that mapping stays private or debug-only.

### `steps`

`steps` is the ordered proof body for `## Formula Search`.

Required fields:

- `step_id`
- `visible_trace_before`: visible public operation sources before the step, excluding support-row `OUT` and same-wave columns.
- `visible_trace_labels.trace_sentence`: exact sentence to render or enough data to deterministically generate it.
- `visible_trace_labels.operation_source_sentence`: exact operation-source sentence.
- `operation_source_refs`: legal operand refs for this step.
- `evidence_blocks`: ordered list of public evidence blocks, one or more per materialized column.
- `materialization`: single-column or grouped materialization block.
- `query_computations`: optional compact query computations for grouped steps; not a replacement for `formula_replay`.
- `visible_trace_after`: visible public columns after the step completes.

### `evidence_blocks` Typed Union

Every `evidence_block` must have:

- `block_id`: local public block id such as `Step_1:Col_1:unary_packet`. This id is for DTO structure only and should not be rendered.
- `block_type`: one of `unary_packet`, `composition_domain`, `root_validation`.
- `step_id`
- `column_id`
- `expression`
- `operator`
- `source_refs`
- `evidence_target_ref`: usually `OUT`; root validation uses `OUT` as full-value comparison target.
- `status`: `complete`, `partial_public_support`, `weak_public_support`, `alignment_only`, `polarity_inverted`, `missing_domain`, or `diagnostic_only`.
- `support_level`: `direct`, `partial`, `weak`, `diagnostic`, or `fallback`.
- `render_intent`: a natural-language intent string safe to use in prompt instructions, not final prose that must be copied.

#### Unary Packet

Use for Step_1 unary columns sourced from `IN`.

```json
{
  "block_type": "unary_packet",
  "step_id": "Step_1",
  "column_id": "Col_1",
  "expression": "SHR_7(IN)",
  "operator": "SHR",
  "source_refs": ["IN"],
  "evidence_target_ref": "OUT",
  "packet_status": "partial_public_support",
  "polarity_status": "direct",
  "materialization_rationale": "The fixed-fill evidence is strong, but the moved b0 evidence is partial. Keep the mismatches visible and materialize this operand because later AND composition evidence can test its role.",
  "operation_mapping_sentence": "The fixed-fill evidence is strong, but the moved b0 evidence is partial. Materialize this column so the later AND composition can test this operand's role:",
  "subrecords": [],
  "coverage": {
    "comparable_row_count": 8,
    "matched_bit_count": 61,
    "mismatched_bit_count": 3,
    "mismatches_by_row": {"Row_1": ["b0"]}
  }
}
```

Unary subrecord variants:

- `fixed_fill`: shift or inverted-shift fill region. Required fields: `fixed_effect_region`, `checked_bit_positions`, `expected_fill_bits_by_row`, `out_bits_by_row`, `rows`, `match_count`, `total_rows`, `matched_bit_count`, `mismatched_bit_count`, `status`.
- `movement`: non-inverted shifted or rotated source positions differ from checked OUT positions. Required fields: `source_in_positions`, `checked_out_positions`, `in_bits_by_row`, `out_bits_by_row`, `rows`, `offset_description`, `match_count`, `total_rows`, `status`.
- `same_position`: non-inverted same-position relation. Required fields: `checked_bit_positions`, `in_bits_by_row`, `out_bits_by_row`, `rows`, `match_count`, `total_rows`, `status`.
- `inverted_same_position`: `NOT(IN)` or same-position inverted relation. Required fields: `checked_bit_positions`, `in_bits_by_row`, `not_in_bits_by_row`, `out_bits_by_row`, `rows`, `match_count`, `total_rows`, `status`.
- `inverted_movement`: shifted/rotated inverted relation. Required fields: `source_in_positions`, `checked_out_positions`, `in_bits_by_row`, `not_in_bits_by_row`, `out_bits_by_row`, `rows`, `offset_description`, `match_count`, `total_rows`, `status`.

Every unary subrecord row must include:

```json
{
  "row_id": "Row_1",
  "source_in_positions": "b7",
  "checked_out_positions": "b0",
  "checked_bit_positions": null,
  "fixed_effect_region": null,
  "in_bits": "1",
  "not_in_bits": null,
  "expected_fill_bits": null,
  "out_bits": "0",
  "status": "mismatch",
  "mismatch_positions": ["b0"]
}
```

For same-position rows, use `checked_bit_positions` and set source/checked movement fields to `null`. For fixed-fill rows, use `fixed_effect_region` and `checked_bit_positions`.

Include diversity metadata when available:

- `distinct_source_values`
- `distinct_out_values`
- `source_one_count`
- `source_zero_count`
- `out_one_count`
- `out_zero_count`
- `coincidental_constant_possible`

#### Composition Domain Packet

Use for Step_2+ composition evidence against support-row `OUT`.

Required top-level fields:

- `block_type="composition_domain"`
- `operator`: `XOR`, `AND`, `OR`, `MAJ`, or `CHOICE`
- `source_refs`: public source columns in expression order.
- `source_roles`: role-labeled refs. For `CHOICE`: `selector`, `true_source`, `false_source`. For `MAJ`: `majority_source_1`, `majority_source_2`, `majority_source_3`. For binary operators: `condition` and `reference` when orientation is chosen for evidence, plus `left_operand` and `right_operand` preserving public expression order.
- `domains`: one or more domain records.
- `domain_completeness`: `complete`, `partial_public_support`, `missing_domain`, or `diagnostic_only`.
- `missing_domains`: list of missing required domains.
- `operation_mapping_sentence`: renderer-ready sentence for the operation introduction.

Domain records for XOR/AND/OR:

```json
{
  "domain_type": "and_force_zero_domain",
  "condition_ref": "Col_1",
  "condition_expression": "SHR_7(IN)",
  "condition_value": "0",
  "reference_ref": "Col_2",
  "reference_expression": "NOT(IN)",
  "checked_positions_by_row": {"Row_1": "b7..b1"},
  "derived_column_name": "forced OUT bits",
  "status": "complete",
  "domain_complete": true,
  "match_count": 8,
  "total_applicable_rows": 8,
  "matched_bit_count": 59,
  "mismatched_bit_count": 0,
  "rows": []
}
```

Rows for XOR/AND/OR domains must include:

- `row_id`
- `checked_bit_positions`
- condition column bits with expression-bearing ref
- reference/source column bits with expression-bearing ref
- one derived field named exactly one of `expected_out_bits`, `forced_out_bits`, or `not_reference_bits`
- `out_bits`
- `status`
- `mismatch_positions`

Domain records for `MAJ`:

- `domain_type="maj_majority_domain"`
- role-labeled three source refs
- `checked_positions_by_row`
- `derived_column_name="majority OUT bits"`
- rows with each source column bits, `majority_out_bits`, `out_bits`, `status`
- `domain_completeness`

Domain records for `CHOICE`:

- `domain_type="choice_selector_split_domain"` when both selector branches are shown in one table, or `choice_selector_zero_domain` / `choice_selector_one_domain` when split.
- role-labeled `selector_ref`, `true_source_ref`, `false_source_ref`.
- `checked_positions_by_row`.
- `derived_column_name="selected operand bits"`.
- rows with selector bits, true operand bits, false operand bits, selected operand bits, `out_bits`, `status`.
- branch coverage for selector-zero and selector-one positions.

Required `derived_column_name` values by operator/domain:

- XOR follow: `expected OUT bits`
- XOR invert: `NOT <reference> bits` in table header, or `expected OUT bits` if precomputed expected OUT bits are easier to render
- AND force-zero: `forced OUT bits`
- AND follow: `expected OUT bits`
- OR follow: `expected OUT bits`
- OR force-one: `forced OUT bits`
- MAJ: `majority OUT bits`
- CHOICE: `selected operand bits`

#### Root Validation Block

Use only for the root column.

```json
{
  "block_type": "root_validation",
  "step_id": "Step_4",
  "column_id": "Col_9",
  "expression": "XOR(Col_7,Col_8)",
  "evidence_target_ref": "OUT",
  "all_support_rows_match": true,
  "rows": [
    {
      "row_id": "Row_1",
      "root_full_value": "10010111",
      "out_full_value": "10010111",
      "status": "match",
      "mismatch_positions": []
    }
  ]
}
```

Root validation must render as a full-value table with `OUT full value` and `status`. No other full materialization table may use `OUT full value`.

### `materialization`

Use one materialization block per step.

Single-column step:

```json
{
  "mode": "single_column",
  "intro_column_id": "Col_3",
  "render_inside_column_evidence": true,
  "support_rows": [
    {
      "row_id": "Row_1",
      "values": {
        "Col_3": "00000000"
      }
    }
  ],
  "columns": [
    {
      "column_id": "Col_3",
      "expression": "AND(Col_1,Col_2)",
      "header": "Col_3 = `AND(Col_1,Col_2)` full value"
    }
  ]
}
```

Grouped step:

```json
{
  "mode": "grouped_step",
  "heading": "#### Step_1 materialization",
  "render_after_all_column_evidence": true,
  "columns": [
    {
      "column_id": "Col_1",
      "expression": "NOT_ROTL_4(IN)",
      "header": "Col_1 = `NOT_ROTL_4(IN)` full value"
    },
    {
      "column_id": "Col_2",
      "expression": "ROTL_1(IN)",
      "header": "Col_2 = `ROTL_1(IN)` full value"
    }
  ],
  "support_rows": [
    {
      "row_id": "Row_1",
      "values": {
        "Col_1": "11000101",
        "Col_2": "01000111"
      }
    }
  ]
}
```

### `query_computations`

Optional per-step query computation rows may be included for grouped steps. They must be compact and must not replace `## Formula replay`.

```json
{
  "column_id": "Col_2",
  "expression": "ROTL_1(IN)",
  "calculation": "ROTL_1(00111000)",
  "value": "01110000"
}
```

### `formula_replay`

Formula replay is mandatory and complete.

Required fields:

- `query_input`
- `rows`: one row per public column in dependency/materialization order.
- `rows[].column_id`
- `rows[].expression`
- `rows[].source_refs`
- `rows[].source_values`: query input or prior public column query values only.
- `rows[].calculation`: exact display calculation string.
- `rows[].value`: computed full 8-bit value.
- `final_column_id`
- `final_answer`

Replay must preserve distinct columns even when values collide, such as `ROTL_1(IN)` and `SHL_1(IN)` both yielding `01110000` in `fa3cd146`.

### `final_answer`

Required fields:

- `source="formula_replay.final_answer"`
- `root_column_id`
- `raw_value`
- `boxed_value`
- `must_render_exactly_once=true`

The LLM and fallback must render exactly one boxed answer, in `## Boxed answer`, with no answer-like text after it.

### `rendering_constraints`

Required fields:

- `required_section_order`
- `required_columns`: derived from `columns[].column_id`
- `required_expressions`: derived from `columns[].expression`
- `required_step_ids`: derived from `steps[].step_id`
- `forbidden_terms`
- `forbidden_headings`
- `allowed_public_ids`: `Row_N`, `Query_Row`, `Step_N`, `Col_N`
- `must_hide_raw_evidence_ids=true`
- `must_hide_candidate_ids=true`
- `must_not_render_debug_gated_fields=true`

## 5. Compact Example DTO Fragments

These fragments are illustrative but structurally exact for the proposed schema. They are not complete problem DTOs.

### `780bf5c8`: Unary Packet For `SHR_7(IN)`

```json
{
  "block_id": "Step_1:Col_1:unary_packet",
  "block_type": "unary_packet",
  "step_id": "Step_1",
  "column_id": "Col_1",
  "expression": "SHR_7(IN)",
  "operator": "SHR",
  "source_refs": ["IN"],
  "evidence_target_ref": "OUT",
  "packet_status": "partial_public_support",
  "support_level": "partial",
  "polarity_status": "direct",
  "materialization_rationale": "The fixed-fill evidence is strong, but the moved b0 evidence is partial. Keep the mismatch rows visible and materialize this operand because later AND composition evidence can test its role.",
  "operation_mapping_sentence": "The fixed-fill evidence is strong, but the moved b0 evidence is partial. Materialize this column so the later AND composition can test this operand's role:",
  "subrecords": [
    {
      "subrecord_kind": "fixed_fill",
      "fixed_effect_region": "SHR_7 high fill",
      "checked_bit_positions": "b7..b1",
      "expected_polarity": "fill_zero",
      "observed_polarity": "fill_zero",
      "polarity_status": "direct",
      "match_count": 8,
      "total_rows": 8,
      "matched_bit_count": 56,
      "mismatched_bit_count": 0,
      "status": "complete",
      "rows": [
        {
          "row_id": "Row_1",
          "fixed_effect_region": "SHR_7 high fill",
          "checked_bit_positions": "b7..b1",
          "expected_fill_bits": "0000000",
          "out_bits": "0000000",
          "status": "match",
          "mismatch_positions": []
        },
        {
          "row_id": "Row_8",
          "fixed_effect_region": "SHR_7 high fill",
          "checked_bit_positions": "b7..b1",
          "expected_fill_bits": "0000000",
          "out_bits": "0000000",
          "status": "match",
          "mismatch_positions": []
        }
      ]
    },
    {
      "subrecord_kind": "movement",
      "source_in_positions": "b7",
      "checked_out_positions": "b0",
      "offset_description": "IN[b7] lands at OUT[b0] under SHR_7",
      "expected_polarity": "same",
      "observed_polarity": "mixed",
      "polarity_status": "mixed",
      "match_count": 5,
      "total_rows": 8,
      "matched_bit_count": 5,
      "mismatched_bit_count": 3,
      "status": "partial_public_support",
      "rows": [
        {
          "row_id": "Row_1",
          "source_in_positions": "b7",
          "checked_out_positions": "b0",
          "in_bits": "1",
          "out_bits": "0",
          "status": "mismatch",
          "mismatch_positions": ["b0"]
        },
        {
          "row_id": "Row_7",
          "source_in_positions": "b7",
          "checked_out_positions": "b0",
          "in_bits": "1",
          "out_bits": "1",
          "status": "match",
          "mismatch_positions": []
        }
      ]
    }
  ]
}
```

### `034fb629`: CHOICE Composition Fragment

```json
{
  "block_id": "Step_2:Col_4:choice_selector_split",
  "block_type": "composition_domain",
  "step_id": "Step_2",
  "column_id": "Col_4",
  "expression": "CHOICE(Col_1,Col_2,Col_3)",
  "operator": "CHOICE",
  "source_refs": ["Col_1", "Col_2", "Col_3"],
  "source_roles": [
    {"ref": "Col_1", "expression": "ROTL_2(IN)", "role": "selector"},
    {"ref": "Col_2", "expression": "ROTL_5(IN)", "role": "true_source"},
    {"ref": "Col_3", "expression": "SHR_3(IN)", "role": "false_source"}
  ],
  "evidence_target_ref": "OUT",
  "domain_completeness": "complete",
  "missing_domains": [],
  "operation_mapping_sentence": "That is a bitwise selector operation, so materialize:",
  "domains": [
    {
      "domain_type": "choice_selector_split_domain",
      "derived_column_name": "selected operand bits",
      "status": "complete",
      "domain_complete": true,
      "selector_zero_bit_count": 4,
      "selector_one_bit_count": 4,
      "matched_bit_count": 64,
      "mismatched_bit_count": 0,
      "rows": [
        {
          "row_id": "Row_1",
          "checked_bit_positions": "b7..b0",
          "selector_bits": "00110100",
          "true_operand_bits": "10100001",
          "false_operand_bits": "00000001",
          "selected_operand_bits": "00100001",
          "out_bits": "00100001",
          "status": "match",
          "mismatch_positions": []
        }
      ]
    }
  ]
}
```

### `fa3cd146`: Deep-Proof Grouped Materialization Fragment

```json
{
  "step_id": "Step_1",
  "visible_trace_before": ["IN"],
  "visible_trace_labels": {
    "trace_sentence": "The current visible trace has IN, support-row OUT, and query_input.",
    "operation_source_sentence": "Operation source: IN. OUT is evidence/check data only, not an operation source."
  },
  "evidence_blocks": [
    {"block_ref": "Step_1:Col_1:unary_packet"},
    {"block_ref": "Step_1:Col_2:unary_packet"},
    {"block_ref": "Step_1:Col_3:unary_packet"},
    {"block_ref": "Step_1:Col_4:unary_packet"},
    {"block_ref": "Step_1:Col_5:unary_packet"}
  ],
  "materialization": {
    "mode": "grouped_step",
    "heading": "#### Step_1 materialization",
    "render_after_all_column_evidence": true,
    "columns": [
      {"column_id": "Col_1", "expression": "NOT_ROTL_4(IN)", "header": "Col_1 = `NOT_ROTL_4(IN)` full value"},
      {"column_id": "Col_2", "expression": "ROTL_1(IN)", "header": "Col_2 = `ROTL_1(IN)` full value"},
      {"column_id": "Col_3", "expression": "NOT_SHR_3(IN)", "header": "Col_3 = `NOT_SHR_3(IN)` full value"},
      {"column_id": "Col_4", "expression": "SHL_1(IN)", "header": "Col_4 = `SHL_1(IN)` full value"},
      {"column_id": "Col_5", "expression": "SHR_3(IN)", "header": "Col_5 = `SHR_3(IN)` full value"}
    ],
    "support_rows": [
      {
        "row_id": "Row_1",
        "values": {
          "Col_1": "11000101",
          "Col_2": "01000111",
          "Col_3": "11101011",
          "Col_4": "01000110",
          "Col_5": "00010100"
        }
      },
      {
        "row_id": "Row_2",
        "values": {
          "Col_1": "01001000",
          "Col_2": "11110110",
          "Col_3": "11110000",
          "Col_4": "11110110",
          "Col_5": "00001111"
        }
      }
    ]
  },
  "query_computations": [
    {"column_id": "Col_2", "expression": "ROTL_1(IN)", "calculation": "ROTL_1(00111000)", "value": "01110000"},
    {"column_id": "Col_4", "expression": "SHL_1(IN)", "calculation": "SHL_1(00111000)", "value": "01110000"}
  ],
  "notes_for_renderer": [
    "Do not merge Col_2 and Col_4 even though their query values match.",
    "Do not imply Col_3 derives from Col_5; both are Step_1 materializations from IN in this public plan."
  ]
}
```

## 6. LLM Prompt Contract

The prompt below is directly usable. The production caller should insert the serialized public DTO as `{natural_cot_input_json}`. Debug-gated fields must be stripped before insertion.

### System Prompt

```text
You write public bit-manipulation proof CoTs from structured public solver data.

You must produce only the final markdown CoT. Do not output JSON, analysis notes, implementation notes, or explanations outside the CoT.

The input is public proof data. Treat it as authoritative. Do not infer hidden query-row OUT, do not invent rows, columns, formulas, evidence, arithmetic, ids, or validation results. Use only the support rows, query_input, public columns, public evidence packets, materialization values, root validation, formula replay rows, and locked final answer in the input.

When Step_1 unary evidence is weak, partial, or masked by later composition, do not overstate the evidence. State exactly what the visible facts show, keep mismatch rows and ratios visible, and materialize the column only because later or subsequent composition evidence can test this operand's role. Do not invent extra calculations.

The CoT must follow the exact public template and terminology required by the developer instructions. It must contain exactly one boxed final answer, and that boxed answer must match the locked final answer in the input.
```

### Developer / Instruction Prompt

```text
Render a natural public CoT for the bit-manipulation proof from the provided JSON DTO.

Use this exact section order and these exact headings:

# Bit manipulation proof

## Support rows

## Query row

## Formula Search

### Step_N

#### Col_N evidence

#### Step_N materialization

## Found formula

## Formula replay

## Boxed answer

Rules for section order:
- Start with # Bit manipulation proof.
- Render ## Support rows, then ## Query row, then ## Formula Search.
- Inside ## Formula Search, render steps in input order.
- Inside each step, render each column evidence block before introducing that column with Col_N = `expression`.
- Use #### Step_N materialization only for grouped materialization. For a single-column step, the materialization table may appear inside #### Col_N evidence after the Col_N = `expression` line.
- Render ## Found formula after all formula-search steps.
- Render ## Formula replay after ## Found formula.
- Render ## Boxed answer last.

Allowed public labels:
- Row_N
- Query_Row
- Step_N
- Col_N
- IN
- OUT only as support-row evidence/check data, never as an operation source
- query_input

Forbidden content:
- problem id metadata
- raw formula source or formula provenance
- DTO, JSON, export, renderer, fallback, function, class, or validation-function names
- Manual Run Notes
- edge-case analysis sections
- code recommendations or implementation instructions
- Target_Explaining_Bundle
- candidate ids such as candidate_1
- raw evidence ids such as PB_, PE_, VE_, CMP_, CE_, VPO_, OI_, IO_VPO_
- ## Column plan
- ## Target
- ## Target evaluation
- hidden query-row OUT, query OUT, target OUT, gold answer, prediction, private, debug, artifact, canonical_key, formula_dag, node_id

Step declaration rules:
- Every step must start with the input trace and operation-source declaration. Prefer compact `Trace:` and `Sources:` lines.
- For Step_1, the operation source is IN. Say OUT is evidence/check data only, not an operation source.
- For Step_2 and later, operation sources are the prior visible Col_N columns listed by the input. Do not include same-wave columns as sources.

Compact prose rules:
- Prefer table-first rendering.
- Use one `Status:` line before each column introduction.
- Use one `Legend:` line only when table headers need disambiguation.
- Use one `Mapping:` line for unary movement/fill relations.
- Use one `Rule:` line for composition domains.
- Use `Rationale:` only when evidence is weak, partial, masked, alignment-only, polarity-inverted, fill-only, or missing-domain.
- Do not repeat schema explanations such as "In each row..." when headers already name positions, source bits, derived bits, OUT bits, and status.
- Do not remove evidence rows, mismatch rows, materialization rows, found-formula rows, or formula-replay rows to save tokens.

Evidence rendering rules:
- Render visible evidence tables before materializing a column.
- Do not summarize evidence without a table when row/position/bit data is available.
- Use exact row ids from the DTO.
- Use normalized bit-position labels exactly as supplied.
- Preserve non-contiguous group boundaries with / in all bit cells when the position label has grouped ranges.
- Use match or mismatch exactly for status cells.
- Keep mismatch rows visible.
- Put OUT bits immediately before status in evidence tables.
- Step_1 unary movement tables use: row, source IN positions, checked OUT positions, IN bits, optional NOT IN bits, OUT bits, status.
- Step_1 fixed-fill tables use: row, fixed-effect region, checked bit positions, expected fill bits, OUT bits, status.
- Step_1 same-position tables use: row, checked bit positions, IN bits, optional NOT IN bits, OUT bits, status.
- XOR follow domains use expected OUT bits.
- XOR invert domains use NOT <source> bits or expected OUT bits, matching the input field names.
- AND force-zero domains use forced OUT bits.
- AND follow domains use expected OUT bits.
- OR follow domains use expected OUT bits.
- OR force-one domains use forced OUT bits.
- MAJ domains use majority OUT bits.
- CHOICE domains use selected operand bits.
- Composition evidence headers must be expression-bearing for public columns, for example Col_1 = `SHR_7(IN)` bits.

Partial and weak evidence wording rules:
- If packet_status or status is partial_public_support, weak_public_support, alignment_only, polarity_inverted, missing_domain, or diagnostic_only, state the limitation before materializing the column.
- Use phrases such as partial visible support, visible clue, weak public support, alignment-only evidence, missing visible domain, materialized operand, or later composition evidence can test this operand's role.
- Do not claim complete visible proof from a partial packet, and do not claim that a weak Step_1 table establishes the full operation.
- For shift packets with fixed-fill and movement subrecords, do not let a complete fill region imply the whole shift is complete if movement is partial.
- If later composition evidence explains earlier mismatches, say that after the relevant composition table, not before the earlier column is introduced.
- Exact Step_1 materialize-for-later rule: when Step_1 unary evidence is weak, partial, or masked by later composition, state exactly what the visible facts show, keep mismatch rows and ratios visible, and then materialize the column because the next or subsequent composition step can make that operand's role evident. The prose may derive complementarity or further insight from shown facts only, without doing extra calculations.
- Do not upgrade partial Step_1 evidence into standalone proof.

Materialization rules:
- Materialization tables show complete 8-bit values and use full value headers.
- Non-root materialization tables must not include OUT full value or status comparisons against support-row OUT.
- Grouped materialization appears only after all sibling column evidence blocks and Col_N introductions for that step.
- Grouped materialization headers must be expression-bearing and include full value.
- Root validation is separate from ordinary materialization and may compare root full value to OUT full value with status.

Found formula rules:
- List every public column in order as Col_N = `expression`.
- Then write Full formula: followed by the normalized public formula from the DTO.
- Do not mention raw formula provenance.

Formula replay rules:
- Use query_input exactly as supplied.
- Render every replay row in order with columns: column, expression, calculation, value.
- Preserve distinct columns even when two query values are equal.
- Use only query_input and prior replay values from the DTO.
- Do not compare query-row output to OUT.

Finality rules:
- ## Boxed answer must contain exactly one boxed answer.
- The boxed answer must exactly equal final_answer.boxed_value from the DTO.
- Do not write any answer-like binary result after the boxed answer.
```

### User Prompt Template

```text
Render the natural public bit-manipulation CoT from this public rewrite DTO.

Return only markdown. Do not return JSON. Do not include notes before or after the CoT.

Natural CoT input JSON:

```json
{natural_cot_input_json}
```
```

### Output Requirements

The model output must:

- start with `# Bit manipulation proof`
- use the exact section order from `model_cot_template.md`
- include support rows table with visible support `IN` and `OUT`
- include query row with `query_input` only
- include every `Step_N` in input order
- include every `Col_N` evidence block before materialization
- render evidence tables from DTO data, not invented calculations
- render materialization tables with `full value` headers
- include root validation only for the root column
- include found formula with all columns and `Full formula:`
- include formula replay with all replay rows
- end with exactly one boxed answer matching `final_answer.boxed_value`

### Forbidden Content List

The LLM output must not contain:

```text
problem_id
chosen_formula
formula_dag
canonical_key
node_id
artifact_metadata
artifact_path
artifact
formula_provenance
validated_correct
gold_answer
prediction
query OUT
target OUT
private
debug
Target_Explaining_Bundle
candidate_
PB_
PE_
VE_
CMP_
CE_
VPO_
OI_
IO_VPO_
## Column plan
## Target
## Target evaluation
Manual Run Notes
DTO
renderer
fallback
```

### Exact Section Order

```md
# Bit manipulation proof

## Support rows

## Query row

## Formula Search

### Step_1

#### Col_1 evidence

#### Step_1 materialization

### Step_2

#### Col_N evidence

## Found formula

## Formula replay

## Boxed answer
```

`#### Step_N materialization` is omitted for single-column inline materialization and required for grouped materialization.

### Evidence Rendering Rules

- Render the DTO's `unary_packet` subrecords in this order when present: `fixed_fill`, `movement`, `same_position`, `inverted_same_position`, `inverted_movement`, unless the DTO supplies an explicit order.
- Render composition domains in DTO order. For binary operators, prefer the natural family order: XOR follow then invert, AND force-zero then follow, OR follow then force-one.
- Render `MAJ` as one majority table when possible.
- Render `CHOICE` as one selector-split table when possible.
- If the DTO gives split CHOICE domains, render selector-zero and selector-one domains separately, but still use `selected operand bits`.
- For root validation, render a full-value table with root column full value, `OUT full value`, and `status`.

### Partial / Weak Evidence Wording Rules

Use these exact patterns when applicable:

- `This is partial visible support; the table does not establish the whole operation by itself.`
- `The fixed-fill evidence is strong, but the moved-bit evidence is partial.`
- `This alignment-only evidence fixes the movement relation but does not prove the selected polarity by itself.`
- `This visible evidence has a missing domain, so the table does not establish the whole operation by itself.`
- `The mismatch rows remain visible because support-row OUT is shaped by a later composition.`
- `Materialize this operand because later composition evidence can test its role.`

Do not use these claims unless the DTO statuses support them:

- `complete proof`
- `fully proves`
- `all support rows prove the operand`
- `OUT is computed from`
- `query OUT matches`

### Validation And Finality Rules

Before producing the final answer section, ensure:

- every `columns[]` entry appears in `## Found formula`
- every `formula_replay.rows[]` entry appears in `## Formula replay`
- root validation, if present, appears before `## Found formula`
- no non-root full-value table includes `OUT full value`
- exactly one `\boxed{...}` appears in the entire output
- the boxed value equals the DTO locked final answer

## 7. LLM Self-Check Checklist

The LLM must silently verify this checklist before final output:

- Did I output markdown only, not JSON or notes?
- Does the response start with `# Bit manipulation proof`?
- Are the top-level sections in the exact required order?
- Did I render support rows with `IN` and support-row `OUT`?
- Did I render query row with `query_input` only and no query `OUT`?
- Does every step start with the visible-trace sentence and operation-source sentence?
- Did I avoid using support-row `OUT` as an operation source?
- Does every `Col_N = expression` appear only after evidence for that column?
- Did I preserve all mismatch rows and weak/partial statuses?
- For weak, partial, or masked Step_1 evidence, did I avoid standalone-proof language and materialize only as an operand for later/subsequent composition evidence?
- Did I avoid inventing calculations outside the supplied evidence, materialization, and formula replay data?
- Did I use `checked bit positions`, `source IN positions`, `checked OUT positions`, `expected OUT bits`, `forced OUT bits`, `majority OUT bits`, `selected operand bits`, `OUT bits`, and `full value` exactly where required?
- Did I avoid `candidate_`, `Target_Explaining_Bundle`, raw evidence ids, DTO language, and debug/provenance terms?
- Did I group materialization only after all sibling evidence blocks?
- Did I avoid `OUT full value` for non-root materialization tables?
- Did I render root validation with `OUT full value` only for the root column?
- Did I list all columns in `## Found formula`?
- Did I render `Full formula:` using the normalized public formula only?
- Did I replay all columns in order on `query_input`, including duplicate query values as separate rows?
- Did I render exactly one boxed answer, matching the locked final answer, with nothing answer-like after it?

## 8. Deterministic Fallback Relationship

The deterministic fallback renderer must consume the same DTO as the LLM path. It should not read private artifacts, raw report markdown, debug evidence ids, or implementation-only candidate structures.

Fallback behavior:

- Render `problem_view` into `## Support rows` and `## Query row`.
- Render `steps` into `## Formula Search`.
- Render `evidence_blocks` using the same table schemas the LLM is instructed to use.
- Render `materialization` blocks exactly from supplied full values.
- Render root validation only from `root_validation` blocks.
- Render `columns` and `problem_view.public_formula.normalized_full_formula` into `## Found formula`.
- Render `formula_replay` into `## Formula replay`.
- Render `final_answer.boxed_value` into `## Boxed answer`.

Tests should compare fallback and LLM structure to manual exemplars, not exact prose. Both paths should satisfy the same validation rules:

- same section order
- same public columns and expressions
- same evidence table families
- same materialization/root-validation distinction
- same replay rows
- same locked boxed answer
- same forbidden-term exclusions

If the optional LLM output fails validation, the system should use deterministic fallback output for the final CoT.

## 9. Validation And Tests For DTO / Prompt Contract

DTO serialization tests:

- Assert serialized public rewrite DTO contains no `problem_id`, `chosen_formula`, `formula_dag`, `canonical_key`, `node_id`, `gold_answer`, `prediction`, artifact metadata, hidden query `OUT`, or private DTO records.
- Assert `schema_version` is present and stable.
- Assert `problem_view.query_row.output_value is null`.
- Assert support rows have visible `input_value` and `output_value`.
- Assert every `columns[]` entry has `column_id`, `expression`, `operator`, `source_refs`, `query_value`, `support_values`, `is_root`, and `step_id`.
- Assert every source ref is `IN` or a prior visible `Col_N`; no same-wave source refs.
- Assert `formula_replay.final_answer == final_answer.raw_value`.
- Assert `final_answer.boxed_value == "\\boxed{" + final_answer.raw_value + "}"`.

Evidence packet tests:

- Assert every Step_1 unary column has at least one `unary_packet` targeting `OUT` or an explicit public status explaining why evidence is weak or partial.
- Assert no unary packet targets `Target_Explaining_Bundle`.
- Assert shift packets can include both `fixed_fill` and `movement`; do not allow a fill-only packet to claim complete shift support when movement exists and is weak.
- Assert `NOT(IN)` packets use `inverted_same_position` and include `NOT IN bits`.
- Assert `ROTL` packets use movement/wraparound records and include polarity status when direct evidence is weak.
- Assert `XOR` packets include follow and invert domains when visible.
- Assert `AND` packets include force-zero and follow domains when visible, and missing-domain metadata otherwise.
- Assert `OR` packets include follow and force-one domains when visible.
- Assert `MAJ` packets include `majority OUT bits`.
- Assert `CHOICE` packets include selector, true-source, false-source, and `selected operand bits`.
- Assert composition domain rows include checked positions, per-source bits, named derived columns such as `expected OUT bits` or `forced OUT bits`, `OUT bits`, and status.
- Assert root validation block exists exactly once and only for `is_root=true` column.

Prompt/render validation tests:

- Run deterministic fallback and optional LLM output through the same rendered-CoT validator.
- Assert output is not JSON-shaped.
- Assert exactly one boxed answer and it matches the locked final answer.
- Assert no forbidden terms appear.
- Assert no raw evidence ids or candidate ids appear.
- Assert required headings appear in order and forbidden headings do not appear.
- Assert each `Col_N =` first appears inside or after `#### Col_N evidence`, not in a global column plan.
- Assert grouped materialization appears after all sibling evidence blocks.
- Assert non-root materialization tables do not include `OUT full value`.
- Assert root validation includes `OUT full value` and `status`.
- Assert `## Formula replay` includes every replay row and preserves duplicate query values as distinct columns.

Fixture-specific tests:

- `780bf5c8`: `SHR_7(IN)` renders both fixed-fill and movement subrecords, keeps movement mismatches visible, labels movement partial, renders partial `NOT(IN)` evidence, renders `AND(Col_1,Col_2)` force-zero/follow domains, and ends with `\boxed{00000000}`.
- `034fb629`: `CHOICE` renders selector-split evidence with `selected operand bits`, role-labeled selector/true/false operands, and root validation.
- `fa3cd146`: Step_1 grouped materialization renders five unary columns with expression-bearing `full value` headers, replay keeps both `ROTL_1(IN)` and `SHL_1(IN)` despite equal query values, non-root `Col_6`, `Col_7`, and `Col_8` materializations do not include `OUT full value`, root `Col_9` validation does include `OUT full value`, and final replay computes `00001111`.
- `0311b798`: `MAJ` renders a majority table with `majority OUT bits`.
- `01e395d0`: XOR follow/invert and OR follow/force-one domains render with correct expression-bearing headers and `NOT_SHL_7` fixed-fill/inverted movement evidence.

## 10. Open Decisions

- Final DTO class name: keep `BitRewriteInput` and version via `schema_version`, or introduce `BitRewriteInputV2` dataclass name.
- Whether debug-gated formula provenance should live inside the same serialized DTO with `render_policy="debug_only"` or in a separate private/debug artifact. The safer production path is separate artifact plus only normalized public formula in LLM input.
- Whether the LLM prompt should include `notes_for_renderer` fields. They are useful for caveats such as duplicate query values, but must be public and must not mention debug/provenance. If retained, validators should forbid copying `notes_for_renderer` as a section heading.
- Exact status vocabulary: this spec proposes `complete`, `partial_public_support`, `weak_public_support`, `alignment_only`, `polarity_inverted`, `missing_domain`, and `diagnostic_only`. Implementation should freeze these before tests are written.
- Exact policy for rendering raw evidence block ids. This spec says no raw evidence ids in final CoT. DTO-local block ids may exist but should not appear in output.
- How much row data to include for very large support sets. Current examples are small. If future tasks have more rows, the DTO should still include enough selected rows to preserve mismatches and support counts, with explicit omission metadata.
- Whether composition evidence should be generated by `patterns.py` public packets, `validation.py` composition evidence, or a normalized rewrite packaging layer. The LLM/fallback contract only requires the final renderer-ready packet shape.
- Whether LLM validation should require exact table headers or allow equivalent expression-bearing headers. For first implementation, stricter header checks are safer because `model_cot_template.md` is explicit.
