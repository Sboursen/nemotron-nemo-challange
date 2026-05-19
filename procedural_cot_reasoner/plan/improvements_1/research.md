# Improvements 1 Research

## Goal

The final grounding JSON used for the Nemotron rewrite should be a compact public rewrite DTO, not a raw bundle of every per-step public DTO. This does not require changing the step-by-step grounding approach, the observation layer, the candidate layer, the deduction layer, or the existing audit artifacts. The change is about what data is presented to the rewrite LLM and how that data is shaped.

The current `grounded_problem_summary.json` is useful as an audit artifact, but it is too large and too noisy for rewrite. It embeds full `observation_output`, `candidate_output`, and `deduction_output` for every step. In the analyzed `01e395d0` batch, this made the rewrite prompt exceed the model context window even though the public solver path succeeded.

The rewrite DTO should contain only public information needed to explain the successful public proof path:

- plain public input
- ordered step summaries
- compressed observation/candidate/deduction dictionaries per step
- final public answer path
- deterministic solution calculation on the target input using only on-formula materialized columns

The full per-step artifacts should remain available for debugging and audit. Nemotron should consume the compact DTO only.

## Artifact Split

Keep these artifact roles separate:

- `steps/Step_N/input.json`: full step input artifact for debugging the public step.
- `steps/Step_N/observation.json`: full observation output artifact.
- `steps/Step_N/candidate_output.json`: full candidate evaluation artifact.
- `steps/Step_N/deduction.json`: full deduction artifact.
- `steps/Step_N/grounded_step_summary.json`: full per-step grounded audit summary.
- `grounded_problem_summary.json`: either keep as full audit, or rename it to `grounded_problem_audit.json` if the compact DTO takes its name.
- `rewrite_grounding.json` or `public_rewrite_summary.json`: compact DTO consumed by Nemotron.

Preferred path: add `rewrite_grounding.json` first and point the rewrite prompt at it. Do not delete or shrink audit artifacts until the compact path is stable.

## Steps

Each step in the rewrite DTO should have this public shape:

```json
{
  "step_id": "Step_1",
  "columns": {},
  "observations": {},
  "candidates": {},
  "deduction": {}
}
```

The `columns` field should be the current visible public trace for that step. This means the step sees `IN`, `OUT`, and all currently materialized `Col_N` columns, plus any public diff columns that are intentionally visible for that step. The target row should stay aligned in these arrays, with `OUT` target as `?` when unknown.

The `observations`, `candidates`, and `deduction` dictionaries should be compressed projections of the existing public layer outputs. They should preserve ids, expressions, decisions, and caveats needed for a faithful rewrite, but they should not dump every detector, candidate, rejected branch, or row-level audit detail.

### Top-Level Input

The final rewrite DTO should contain a plain public problem input object. It should be derived from the Step 1 public input, but cleaned for rewrite.

Recommended shape:

```json
{
  "input": {
    "target": "11010100",
    "example_count": 8,
    "columns": {
      "IN": [
        "10111100",
        "00101100",
        "10001101",
        "11101000",
        "01101010",
        "01000001",
        "01111111",
        "00110010",
        "11010100"
      ],
      "OUT": [
        "00011011",
        "10011110",
        "00011011",
        "10111110",
        "10101110",
        "01110101",
        "10000111",
        "01101111",
        "?"
      ]
    }
  }
}
```

Rules:

- Add `target` as a standalone field for rewrite clarity.
- Keep the target input in `columns["IN"]` too, because row alignment is important.
- Keep the target output in `columns["OUT"]` as `?`.
- Do not include `pattern_records` in the rewrite input object.
- Do not include `coverage_requirements` in the rewrite input object.

This is a rewrite presentation rule. The private solver and full step artifacts may still carry whatever they need internally, but the compact DTO should show only the plain public problem input.

### Step_1

- In `observation.json`, `detector_records` for `shifted_slice_equality` and `inverted_shifted_slice_equality` should include a dedicated public field showing how far the transformation is shifted or rotated. For example, if `P1` says `IN b4..b0` matches `OUT b7..b3`, there is a clear shift/rotation distance of `3` between the input and output slices. The artifact should expose that distance directly instead of requiring the reader to infer it from prose.
- `detector_records` should include dedicated public `source_range` and `target_range` fields using bit-label ranges such as `b4..b0` and `b7..b3`. These fields should be the public-facing range representation for the detected source and target slices.
- `matched_examples` and `excluded_examples` should also carry the relevant public bit-slice information. Each example should include the slice range and the represented bit slice, for example `slice_range: b4..b0` and `bit_slice: 001`, so the example can be understood without machine-index fields.

## Compact Step DTOs

The compact step dictionaries should be intentionally lossy. The LLM needs the public proof story, not the full audit log.

### Observations Dictionary

The `observations` dictionary should be hypothesis-first. It should contain only the public hypotheses that directly feed on-formula frontier candidates, and each retained hypothesis should link directly to its raw detector evidence, presented as plain `patterns`.

Do not expose `pattern_claims` in the rewrite DTO. Pattern claims can remain in full audit artifacts and can still be used internally if they help connect current structures, but they are not a good rewrite-facing abstraction. Current claim summaries can overstate the evidence, and they force the LLM to reason through an extra layer that is not needed for final explanation.

The rewrite-facing observation story should be:

```text
hypothesis -> patterns -> exhaustive matched/excluded examples
```

not:

```text
pattern_claims -> hypotheses -> detector_records
```

Selection is still driven by final proof relevance. The builder should internally trace from the final answer path to on-formula candidates, then to seeds, then to hypotheses, then to detector patterns. However, the emitted DTO should not expose those internal `used_by` links.

Recommended fields:

```json
{
  "observations": {
    "hypotheses": [
      {
        "id": 1,
        "transformation": {
          "kind": "inverted_shifted_slice_equality",
          "source_column": "IN",
          "target_column": "OUT",
          "shift": 3,
          "polarity": "inverted"
        },
        "supported_rows": ["Row_0", "Row_1", "Row_3", "Row_4"],
        "excluded_rows": ["Row_2", "Row_5", "Row_6", "Row_7"],
        "patterns": [
          {
            "id": 1,
            "type": "inverted_shifted_slice_equality",
            "source_column": "IN",
            "target_column": "OUT",
            "source_range": "b4..b0",
            "target_range": "b7..b3",
            "shift": 3,
            "supported_rows": ["Row_0", "Row_1", "Row_3", "Row_4"],
            "excluded_rows": ["Row_2", "Row_5", "Row_6", "Row_7"],
            "matched_examples": [
              {
                "row": "Row_0",
                "input": "10111100",
                "output": "00011011",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "11100"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "00011"
                }
              },
              {
                "row": "Row_1",
                "input": "00101100",
                "output": "10011110",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "01100"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "10011"
                }
              },
              {
                "row": "Row_3",
                "input": "11101000",
                "output": "10111110",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "01000"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "10111"
                }
              },
              {
                "row": "Row_4",
                "input": "01101010",
                "output": "10101110",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "01010"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "10101"
                }
              }
            ],
            "excluded_examples": [
              {
                "row": "Row_2",
                "input": "10001101",
                "output": "00011011",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "01101"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "00011"
                }
              },
              {
                "row": "Row_5",
                "input": "01000001",
                "output": "01110101",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "00001"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "01110"
                }
              },
              {
                "row": "Row_6",
                "input": "01111111",
                "output": "10000111",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "11111"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "10000"
                }
              },
              {
                "row": "Row_7",
                "input": "00110010",
                "output": "01101111",
                "source_slice": {
                  "range": "b4..b0",
                  "bits": "10010"
                },
                "target_slice": {
                  "range": "b7..b3",
                  "bits": "01101"
                }
              }
            ]
          }
        ]
      }
    ]
  }
}
```

Selection policy:

- Start from the final answer dependency closure.
- Keep only hypotheses that directly result in one of the on-formula frontier candidates.
- Resolve each selected hypothesis to its `detector_records` through the hypothesis evidence refs.
- Emit those detector records as `patterns`.
- Drop all hypotheses that are not connected to an on-formula candidate.
- Drop all detector records that are not attached to a retained hypothesis.
- Drop all `pattern_claims` from the rewrite DTO.
- Do not emit `used_by`, `seed_ids`, `candidate_ids`, or `column_ids` inside observations. Those links are for internal selection only.
- Do not emit current hypothesis fields such as `name`, `primary_family`, `qualifiers`, `parameter_hint`, `search_hint`, or `transformation_note`. They are currently too broad and can be misleading.
- Replace those fields with a small structured `transformation` object.

ID policy:

- Before serializing the public rewrite JSON for the LLM, rewrite observation ids into simple contiguous integers.
- `hypothesis_id` values such as `H25` should become `id: 1`, `id: 2`, `id: 3`, and so on.
- `pattern_id` values such as `P166` should become `id: 1`, `id: 2`, `id: 3`, and so on.
- Remapping should be stable within one payload: traverse steps in order, then hypotheses in order, then patterns in order.
- If the same original pattern is emitted more than once, use the same rewritten pattern id each time.
- Original ids should remain in full audit artifacts; the compact rewrite DTO should use the simple ids.

Hypothesis row aggregation:

- A hypothesis should include `supported_rows` and `excluded_rows` at the hypothesis level.
- A hypothesis-level row is supported if any associated pattern includes that row in its `supported_rows`.
- A hypothesis-level row is excluded if no associated pattern supports that row.
- In practice, compute the hypothesis row universe from the visible example rows for the step, normally `Row_0` through `Row_{example_count - 1}`.
- `hypothesis.supported_rows = union(pattern.supported_rows for pattern in hypothesis.patterns)`.
- `hypothesis.excluded_rows = all_visible_example_rows - hypothesis.supported_rows`.
- This keeps the hypothesis summary honest: if none of the attached patterns supports a row, the hypothesis does not support that row.
- Do not compute hypothesis-level `excluded_rows` as a union of pattern exclusions, because one pattern can exclude a row while another pattern under the same hypothesis supports it.

Pattern example policy:

- Every selected pattern must include `supported_rows` and `excluded_rows`.
- Every selected pattern must include exhaustive `matched_examples` and exhaustive `excluded_examples`.
- `matched_examples` must contain exactly every row listed in that pattern's `supported_rows`.
- `excluded_examples` must contain exactly every row listed in that pattern's `excluded_rows`.
- No truncation is allowed in the rewrite DTO. Do not use preview logic like `supported_rows[:3]` or `excluded_rows[:2]` for selected rewrite patterns.
- Each `matched_examples` entry should include the full public `input`, full public `output`, source slice range/bits, and target slice range/bits.
- Each `excluded_examples` entry should use the same shape as `matched_examples`.
- Do not include `transformed_source_slice`; the transformation is already described at the hypothesis/pattern level, and repeating a computed transformed slice in every row makes the DTO heavier than necessary.

Example row shape:

```json
{
  "row": "Row_0",
  "input": "10111100",
  "output": "00011011",
  "source_slice": {
    "range": "b4..b0",
    "bits": "11100"
  },
  "target_slice": {
    "range": "b7..b3",
    "bits": "00011"
  }
}
```

Pattern coherence rules:

- All patterns under one hypothesis should represent the same transformation.
- For Step 1 shifted/inverted shifted evidence, the patterns should agree on `type`, `source_column`, `target_column`, `shift`, and `polarity`.
- Ranges and widths may differ, but the underlying transformation should be the same.
- If patterns do not represent the same transformation, split them into separate hypotheses instead of adding extra role fields.
- Do not emit fields such as `role`, `complementary_shift`, `primary_slice`, or `wraparound_complement` in the final DTO. Those add complexity and make the DTO feel like an internal audit object.

Fields that must not appear in the rewrite-facing observations DTO:

- `pattern_claims`
- `claim_id`
- `claim_kind`
- `used_by`
- `candidate_ids`
- `column_ids`
- `seed_ids`
- current hypothesis `name`
- current hypothesis `primary_family`
- current hypothesis `qualifiers`
- current hypothesis `parameter_hint`
- current hypothesis `search_hint`
- current hypothesis `transformation_note`
- `complementary_shift`
- `role`
- `is_exhaustive_for_selected_patterns`
- `caveats`
- `transformed_source_slice`

The final observation DTO should be lean: hypotheses, structured transformations, patterns, row lists, and exhaustive examples.

Implementation details:

- Build this projection inside the compact rewrite DTO builder, not by changing the observation layer first.
- The builder can use current `OperationHypothesis.evidence_refs` to locate `DetectorRecord` objects.
- The builder should regenerate exhaustive pattern examples from `detector.supported_rows`, `detector.excluded_rows`, `step_input.columns`, `detector.source_range`, and `detector.target_range` instead of copying the current capped observation examples.
- The builder should compute public bit slices for examples from the public column values and public bit-label ranges.
- The builder should validate that each emitted pattern's example row set exactly matches its row lists.
- The builder should validate that each hypothesis has at least one pattern.
- The builder should validate that each hypothesis is connected to at least one on-formula candidate internally, even though that connection is not emitted.

For Step 1, raw slice facts should remain raw facts. Higher-level interpretation should not be hidden inside raw detector prose, but the compact DTO also should not add extra interpretive role fields. If a set of patterns cannot be described as one coherent transformation, split it into multiple hypotheses.

### Step 1 Grouping And Projection Boundary

The current Step 1 observation layer groups raw `P*` detector records before it creates `C*` claims and `H*` hypotheses. The grouping key is useful for search, but it is too coarse to expose directly as the rewrite-facing hypothesis shape.

Current Step 1 grouping key:

```text
source column, usually IN
target column, usually OUT
movement family: leftward, rightward, no_movement, constant, invert_only
offset amount
polarity: plain or negated
```

In code, this is `UnaryClusterKey` in `observation/unary_grouping.py`:

```python
UnaryClusterKey(
    source_column_ids=(evidence.source_column,),
    target_column_id=evidence.target_column,
    movement_family=evidence.movement_family,
    offset_bucket=evidence.offset,
    polarity=evidence.polarity,
)
```

This means different raw slice patterns can be grouped together even when they have different exact ranges and widths. For example, these can all become one internal group if they share source, target, movement direction, offset, and polarity:

```text
P1: NOT(IN b3..b0) matches OUT b6..b3
P2: NOT(IN b2..b0) matches OUT b5..b3
P3: NOT(IN b7..b6) matches OUT b2..b1
```

The internal group then becomes one `PatternClaim`, and that claim may become one or more `OperationHypothesis` objects. This is acceptable for candidate search because broad grouping helps recover plausible formulas from partial public slice evidence. It is not ideal for rewrite presentation because a grouped `H*` can look stronger or cleaner than the underlying `P*` evidence.

Do not change the private solver or per-step public layers first just to fix this presentation issue. Keep the existing grouping for search and audit stability. The first implementation should be a rewrite-facing projection layer that treats current `H*` objects as selection hints, then rebuilds stricter presentation hypotheses directly from the selected `P*` detector records.

Projection rule:

```text
on-formula candidate
  -> current H* refs
  -> H*.evidence_refs
  -> selected P* detector records
  -> regroup/split into rewrite-facing presentation hypotheses
```

For Step 1, one emitted rewrite hypothesis should contain only patterns with the same structured transform identity:

```text
source_column
target_column
movement/operation kind
shift
polarity
```

Ranges and widths may differ inside one emitted hypothesis because multiple public slices can support the same transform. But if selected patterns disagree on source column, target column, movement kind, shift, or polarity, split them into separate rewrite hypotheses.

Examples:

- `NOT` left-shift-by-3 slice evidence should be one rewrite hypothesis.
- `NOT` right-shift-by-5 wraparound-side evidence should be a separate rewrite hypothesis.
- constant target-region evidence should be a separate rewrite hypothesis.

The rewrite DTO should therefore not expose the current internal `C*` claim summary and should not blindly serialize the current `H*` text fields. It should emit new presentation hypotheses with simple numeric ids, structured transformations, selected patterns, row lists, and exhaustive examples.

Change lower layers only after this projection exists and exposes a real correctness problem. Lower-layer changes would be justified if final candidates cannot be traced to public patterns, if coverage fallback materializes formulas with no honest public evidence, if candidate expressions depend on hidden/private columns, or if the final answer path depends on private data. The Step 1 grouping coarseness alone is a presentation problem, not a reason to destabilize solver search.

### Candidates Dictionary

The `candidates` dictionary should contain selected candidates, especially materialized candidates and final-path candidates. It should be data-first: no misleading fit prose, no internal candidate-local evidence ids, and no capped examples. It should show what expression was evaluated, what public source values it used, what value it produced on every visible row, how that value compares to `OUT`, and whether it helps explain specific output bit slices.

Recommended shape with a mixed-result candidate:

```json
{
  "candidates": {
    "selected": [
      {
        "id": 1,
        "expression": "OR(Col_1,Col_4)",
        "source_columns": ["Col_1", "Col_4"],
        "based_on_hypotheses": [1],
        "matched_rows": ["Row_1", "Row_6"],
        "excluded_rows": ["Row_0", "Row_2", "Row_3", "Row_4", "Row_5", "Row_7"],
        "row_evidence": [
          {
            "row": "Row_0",
            "source_values": {"Col_1": "11001001", "Col_4": "00000000"},
            "candidate_value": "11001001",
            "output_value": "11100110",
            "xor_with_output": "00101111",
            "matches_output": false,
            "matching_bit_slices": ["b7..b6", "b4"],
            "non_matching_bit_slices": ["b5", "b3..b0"]
          },
          {
            "row": "Row_1",
            "source_values": {"Col_1": "10110000", "Col_4": "00000000"},
            "candidate_value": "10110000",
            "output_value": "10110000",
            "xor_with_output": "00000000",
            "matches_output": true,
            "matching_bit_slices": ["b7..b0"],
            "non_matching_bit_slices": []
          },
          {
            "row": "Row_2",
            "source_values": {"Col_1": "01101101", "Col_4": "00000000"},
            "candidate_value": "01101101",
            "output_value": "00101111",
            "xor_with_output": "01000010",
            "matches_output": false,
            "matching_bit_slices": ["b7", "b5..b2", "b0"],
            "non_matching_bit_slices": ["b6", "b1"]
          },
          {
            "row": "Row_3",
            "source_values": {"Col_1": "00011110", "Col_4": "00000000"},
            "candidate_value": "00011110",
            "output_value": "10011110",
            "xor_with_output": "10000000",
            "matches_output": false,
            "matching_bit_slices": ["b6..b0"],
            "non_matching_bit_slices": ["b7"]
          },
          {
            "row": "Row_4",
            "source_values": {"Col_1": "11110000", "Col_4": "00000000"},
            "candidate_value": "11110000",
            "output_value": "00001111",
            "xor_with_output": "11111111",
            "matches_output": false,
            "matching_bit_slices": [],
            "non_matching_bit_slices": ["b7..b0"]
          },
          {
            "row": "Row_5",
            "source_values": {"Col_1": "01010101", "Col_4": "00000000"},
            "candidate_value": "01010101",
            "output_value": "01000101",
            "xor_with_output": "00010000",
            "matches_output": false,
            "matching_bit_slices": ["b7..b5", "b3..b0"],
            "non_matching_bit_slices": ["b4"]
          },
          {
            "row": "Row_6",
            "source_values": {"Col_1": "10000111", "Col_4": "00000000"},
            "candidate_value": "10000111",
            "output_value": "10000111",
            "xor_with_output": "00000000",
            "matches_output": true,
            "matching_bit_slices": ["b7..b0"],
            "non_matching_bit_slices": []
          },
          {
            "row": "Row_7",
            "source_values": {"Col_1": "00111100", "Col_4": "00000000"},
            "candidate_value": "00111100",
            "output_value": "00110100",
            "xor_with_output": "00001000",
            "matches_output": false,
            "matching_bit_slices": ["b7..b4", "b2..b0"],
            "non_matching_bit_slices": ["b3"]
          }
        ],
        "bit_match_summary": {
          "per_bit": [
            {"bit": "b7", "matched_rows": ["Row_0", "Row_1", "Row_2", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_3", "Row_4"]},
            {"bit": "b6", "matched_rows": ["Row_0", "Row_1", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_2", "Row_4"]},
            {"bit": "b5", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_4"]},
            {"bit": "b4", "matched_rows": ["Row_0", "Row_1", "Row_2", "Row_3", "Row_6", "Row_7"], "excluded_rows": ["Row_4", "Row_5"]},
            {"bit": "b3", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6"], "excluded_rows": ["Row_0", "Row_4", "Row_7"]},
            {"bit": "b2", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_4"]},
            {"bit": "b1", "matched_rows": ["Row_1", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_2", "Row_4"]},
            {"bit": "b0", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_4"]}
          ]
        },
        "comparison_to_visible_columns": [
          {
            "column": "Col_5",
            "candidate_improves_rows": ["Row_6"],
            "candidate_regresses_rows": ["Row_5"],
            "row_comparisons": [
              {
                "row": "Row_6",
                "candidate_value": "10000111",
                "column_value": "00000111",
                "output_value": "10000111",
                "candidate_xor_output": "00000000",
                "column_xor_output": "10000000",
                "candidate_matching_bit_slices": ["b7..b0"],
                "column_matching_bit_slices": ["b6..b0"],
                "improved_bit_slices": ["b7"],
                "regressed_bit_slices": []
              },
              {
                "row": "Row_5",
                "candidate_value": "01010101",
                "column_value": "01000101",
                "output_value": "01000101",
                "candidate_xor_output": "00010000",
                "column_xor_output": "00000000",
                "candidate_matching_bit_slices": ["b7..b5", "b3..b0"],
                "column_matching_bit_slices": ["b7..b0"],
                "improved_bit_slices": [],
                "regressed_bit_slices": ["b4"]
              }
            ]
          }
        ],
        "target_calculation": {
          "source_values": {"Col_1": "01011101", "Col_4": "00000000"},
          "candidate_value": "01011101"
        },
        "materialized_as": "Col_6"
      }
    ],
    "rejected": []
  }
}
```

Selection policy:

- Include all candidates that became `Col_N` columns and are on the final formula dependency path.
- Include other materialized candidates only if they are needed to understand later visible trace context.
- Include rejected candidates only when they explain a meaningful branch decision, ambiguity, or caveat.
- Do not include every rejected candidate.
- Remap internal candidate ids such as `Step_3_Cand_23` to compact numeric ids.
- Keep public `Col_N` names unchanged because expressions depend on them.
- Preserve expressions, source columns, matched rows, excluded rows, target calculation, materialized column id, and row-level data proof.
- Do not expose raw `seed_refs`, `candidate_refs`, `CP*`, `CR*`, raw `observation_refs`, `C*`, `H*`, or `P*` ids in the candidate DTO. Use `based_on_hypotheses` with compact numeric hypothesis ids from the rewrite observations DTO.

Candidate row evidence rules:

- `candidate_value` is the evaluated candidate expression on that row.
- `output_value` is the visible `OUT` value for that row.
- `xor_with_output` is `candidate_value XOR output_value`.
- `matches_output` is true only when `xor_with_output` is all zeroes.
- `matching_bit_slices` are all maximal contiguous bit-label ranges where `candidate_value` equals `output_value`.
- `non_matching_bit_slices` are all maximal contiguous bit-label ranges where `candidate_value` differs from `output_value`.
- `row_evidence` must include every visible example row, not a preview.
- `matched_rows` must exactly equal the rows where `matches_output` is true.
- `excluded_rows` must exactly equal the rows where `matches_output` is false.
- `matched_rows + excluded_rows` must exactly cover `Row_0..Row_{example_count-1}`.
- Empty slice lists are allowed when a row has no matching bits or no non-matching bits.

Candidate-level bit summary rules:

- Include `per_bit` entries for every bit `b7` through `b0`.
- Each `per_bit` entry must include all visible rows split into `matched_rows` and `excluded_rows`.
- The candidate-level summary should be computed from the same XOR rows used for `row_evidence`.
- Do not use prose fields such as `fit_summary`, `materialization_value`, `near_rows_hamming_le_1`, `stable_matching_slices`, `residual_summary`, `redundancy_summary`, or `complementarity_summary` in the rewrite DTO. If a comparison matters, express it as explicit public row/bit data under `comparison_to_visible_columns`.

Comparison-to-visible-column rules:

- Include `comparison_to_visible_columns` only when it helps explain complementarity, improvement, or regression against an already visible `Col_N`.
- `candidate_improves_rows` means rows where candidate matches `OUT` and the compared column does not.
- `candidate_regresses_rows` means rows where the compared column matches `OUT` and the candidate does not.
- `improved_bit_slices` means bits where candidate matches `OUT` and the compared column does not.
- `regressed_bit_slices` means bits where the compared column matches `OUT` and candidate does not.
- All comparison rows should be derived from public column values, candidate values, and visible `OUT` values.
- Do not include comparison prose; let the rewrite model derive the explanation from the data.

Hypothesis support rules:

- Keep `based_on_hypotheses`, but do not claim the hypothesis proves the candidate through prose.
- The observation DTO proves the hypothesis with selected patterns and exhaustive examples.
- The candidate DTO proves the evaluated expression's behavior with row evidence and bit-slice evidence.
- The deduction DTO proves materialization with decision data.
- If a selected mechanism-derived candidate has no compact observation hypothesis connection, the builder should fail validation rather than hide the gap.

### Deduction Dictionary

The `deduction` dictionary should explain why selected candidates were materialized or rejected using data already present in the compact candidate DTO. It should not ask the rewrite model to trust labels such as `strong_fit`, `distinct_intermediate`, or prose justification strings. The proof basis should be row sets, XOR rows, bit-slice evidence, target value availability, and comparison data against existing visible columns when that comparison matters.

Recommended shape:

```json
{
  "deduction": {
    "decisions": [
      {
        "candidate": 1,
        "decision": "materialized",
        "new_column": "Col_6",
        "basis": {
          "matched_rows": ["Row_1", "Row_6"],
          "excluded_rows": ["Row_0", "Row_2", "Row_3", "Row_4", "Row_5", "Row_7"],
          "xor_with_output_by_row": [
            {"row": "Row_0", "xor": "00101111"},
            {"row": "Row_1", "xor": "00000000"},
            {"row": "Row_2", "xor": "01000010"},
            {"row": "Row_3", "xor": "10000000"},
            {"row": "Row_4", "xor": "11111111"},
            {"row": "Row_5", "xor": "00010000"},
            {"row": "Row_6", "xor": "00000000"},
            {"row": "Row_7", "xor": "00001000"}
          ],
          "bit_match_summary": {
            "per_bit": [
              {"bit": "b7", "matched_rows": ["Row_0", "Row_1", "Row_2", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_3", "Row_4"]},
              {"bit": "b6", "matched_rows": ["Row_0", "Row_1", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_2", "Row_4"]},
              {"bit": "b5", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_4"]},
              {"bit": "b4", "matched_rows": ["Row_0", "Row_1", "Row_2", "Row_3", "Row_6", "Row_7"], "excluded_rows": ["Row_4", "Row_5"]},
              {"bit": "b3", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6"], "excluded_rows": ["Row_0", "Row_4", "Row_7"]},
              {"bit": "b2", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_4"]},
              {"bit": "b1", "matched_rows": ["Row_1", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_2", "Row_4"]},
              {"bit": "b0", "matched_rows": ["Row_1", "Row_2", "Row_3", "Row_5", "Row_6", "Row_7"], "excluded_rows": ["Row_0", "Row_4"]}
            ]
          },
          "comparison_to_visible_columns": [
            {
              "column": "Col_5",
              "candidate_improves_rows": ["Row_6"],
              "candidate_regresses_rows": ["Row_5"],
              "improved_bit_slices_by_row": [
                {"row": "Row_6", "improved_bit_slices": ["b7"]}
              ],
              "regressed_bit_slices_by_row": [
                {"row": "Row_5", "regressed_bit_slices": ["b4"]}
              ]
            }
          ],
          "target_value_available": true,
          "target_value": "01011101"
        }
      }
    ],
    "groups": [],
    "important_rejections": []
  }
}
```

Rules:

- Include materialization decisions for on-formula columns.
- Include the `new_column_id` assigned by materialization.
- Reference compact numeric candidate ids, not internal ids such as `Step_3_Cand_23`.
- Use candidate row evidence and bit summaries as the materialization basis.
- Include every visible row in `xor_with_output_by_row`; do not truncate to only failures.
- Include every bit `b7..b0` in `bit_match_summary.per_bit` when bit summaries are part of the basis.
- Include `target_value_available` and `target_value` when the candidate can be evaluated on the target row.
- Include comparison data only when it materially explains complementarity, improvement, or regression against an existing visible column.
- Include group summaries only when a group decision is needed to explain why a set of candidates was materialized together, and keep group summaries data-first.
- Include important rejection decisions only when they are relevant to the final public proof story.
- Do not include all `rejected_candidate_ids` by default.
- Avoid prose-only `decision_basis`, `justification`, and `group_basis` fields in the rewrite DTO. If a tiny generated label is needed later, it should be derived from the data, not treated as evidence.

## Solution Calculation

The final DTO should contain a deterministic `solution_calculation` section. This section should be generated by code, not invented by the LLM.

The calculation should evaluate the found public formula on the target input using only on-formula materialized columns. It should not include every materialized column, only the dependency closure needed by the final answer path.

For the analyzed `01e395d0` run, the final answer path is:

```json
{
  "source": "materialized_public_column",
  "step_id": "Step_3",
  "column_id": "Col_6",
  "candidate_id": "Step_3_Cand_23",
  "expression": "OR(Col_1,Col_4)",
  "target_row_index": 8,
  "final_answer": "01011101",
  "seed_refs": ["S24"],
  "observation_refs": ["C25", "H25", "P3", "P6", "R2"],
  "candidate_refs": ["CP45", "CR46"]
}
```

The solution calculation should start from `Col_6 = OR(Col_1,Col_4)`, then recursively include only the public materialized columns needed to compute `Col_1` and `Col_4`.

Recommended shape:

```json
{
  "solution_calculation": {
    "target_row_index": 8,
    "target_input": "11010100",
    "final_column_id": "Col_6",
    "final_expression": "OR(Col_1,Col_4)",
    "on_formula_columns": [
      {
        "step_id": "Step_1",
        "column_id": "Col_1",
        "candidate_id": "...",
        "expression": "...",
        "target_value": "00001101"
      },
      {
        "step_id": "Step_2",
        "column_id": "Col_4",
        "candidate_id": "...",
        "expression": "...",
        "target_value": "01011001"
      },
      {
        "step_id": "Step_3",
        "column_id": "Col_6",
        "candidate_id": "Step_3_Cand_23",
        "expression": "OR(Col_1,Col_4)",
        "input_values": {
          "Col_1": "00001101",
          "Col_4": "01011001"
        },
        "target_value": "01011101"
      }
    ],
    "answer": "01011101"
  }
}
```

Rules:

- Use `final_answer_path` as the root of the calculation.
- Traverse expression dependencies recursively through materialized `Col_N` bindings.
- Include only columns that are necessary for the final expression.
- Keep topological order: dependencies before consumers.
- Include the target value for each on-formula materialized column.
- Include input values for each expression when the expression references other `Col_N` columns.
- Do not put the answer in `\boxed{}` in the DTO. Boxing belongs to final answer rendering, not the grounding payload.
- `solution_calculation.answer` is authoritative for rewrite.

This section is the bridge from public proof path to final answer. Nemotron should rewrite it, not recompute it.

## Full Rewrite DTO Shape

Recommended full shape:

```json
{
  "problem_id": "01e395d0",
  "input": {
    "target": "11010100",
    "example_count": 8,
    "columns": {
      "IN": [],
      "OUT": []
    }
  },
  "steps": [
    {
      "step_id": "Step_1",
      "columns": {},
      "observations": {},
      "candidates": {},
      "deduction": {}
    }
  ],
  "final_answer_path": {},
  "solution_calculation": {
    "target_row_index": 8,
    "target_input": "11010100",
    "final_column_id": "Col_6",
    "final_expression": "OR(Col_1,Col_4)",
    "on_formula_columns": [],
    "answer": "01011101"
  }
}
```

## Implementation Plan

Add a new compact builder instead of changing the private solver or public layers first. The builder should project a stricter rewrite-facing presentation from the existing audit outputs.

Recommended new module:

```text
procedural_cot_reasoner/grounding/rewrite_dto.py
```

Recommended main function:

```python
def build_rewrite_grounding_payload(
    *,
    problem_id: str,
    target_input: str,
    step_inputs: list[StepInput],
    step_results: list[StepResult],
    grounded_problem: GroundedProblemSummary,
) -> dict[str, object]:
    ...
```

This function can be called from `ArtifactWritingRunner.run(...)` after `grounded_problem` is built.

Runner changes:

```python
rewrite_grounding = build_rewrite_grounding_payload(
    problem_id=problem_id,
    target_input=target_input,
    step_inputs=solver_result.step_inputs,
    step_results=step_results,
    grounded_problem=grounded_problem,
)
_write_json(paths.run_dir / "rewrite_grounding.json", rewrite_grounding)
rewrite_result = self.rewrite_adapter.rewrite_with_artifacts(rewrite_grounding)
```

The exact adapter signature may differ, but the important change is that rewrite consumes `rewrite_grounding`, not the full `GroundedProblemSummary` with embedded audit payloads.

### Builder Helpers

Suggested helper functions:

```python
def _plain_problem_input(step_input: StepInput, *, target_input: str) -> dict[str, object]:
    ...

def _compact_step(
    *,
    step_input: StepInput,
    step_result: StepResult,
    final_dependency_column_ids: set[str],
) -> dict[str, object]:
    ...

def _compact_observations(
    *,
    step_result: StepResult,
    selected_observation_refs: set[str],
) -> dict[str, object]:
    ...

def _compact_candidates(
    *,
    step_result: StepResult,
    selected_candidate_ids: set[str],
    column_binding_by_candidate_id: dict[str, dict[str, object]],
) -> dict[str, object]:
    ...

def _compact_deduction(
    *,
    step_result: StepResult,
    selected_candidate_ids: set[str],
    column_binding_by_candidate_id: dict[str, dict[str, object]],
) -> dict[str, object]:
    ...

def _build_solution_calculation(
    *,
    final_answer_path: dict[str, object],
    step_results: list[StepResult],
) -> dict[str, object]:
    ...
```

For observations, `_compact_observations` should not serialize current `PatternClaim` or `OperationHypothesis` objects directly. It should:

1. Use selected on-formula candidates to find current `hypothesis_refs`.
2. Use each current hypothesis as a selection hint only.
3. Follow `hypothesis.evidence_refs` to selected `P*` detector records.
4. Ignore `C*` claims in the emitted rewrite DTO.
5. Regroup selected `P*` records into presentation hypotheses using structured transform identity.
6. Split selected patterns into multiple presentation hypotheses if they do not share the same source column, target column, movement kind, shift, and polarity.
7. Regenerate exhaustive pattern examples from public columns.
8. Emit simple numeric hypothesis and pattern ids.

### Dependency Closure Algorithm

The solution calculation should be built from the final public column path.

Algorithm:

1. Collect every `materialized_column_binding` from every grounded step summary or step result.
2. Build maps:
   - `binding_by_column_id`
   - `binding_by_candidate_id`
3. Start from `final_answer_path["column_id"]`.
4. Parse that binding's `expression` and collect referenced `Col_N` arguments.
5. For each referenced `Col_N`, find its binding and recurse.
6. Stop recursion at base public columns such as `IN` or columns that have no materialized binding.
7. Emit dependencies before consumers.
8. Deduplicate by `column_id`.

Pseudo-code:

```python
def dependency_closure(final_column_id, binding_by_column_id):
    ordered = []
    seen = set()

    def visit(column_id):
        if column_id in seen:
            return
        binding = binding_by_column_id.get(column_id)
        if binding is None:
            return
        for arg in public_column_args(binding["expression"]):
            visit(arg)
        seen.add(column_id)
        ordered.append(binding)

    visit(final_column_id)
    return ordered
```

Use the existing expression parser if available; otherwise implement a narrow `Col_N` extractor for this DTO builder. Prefer the existing parser for correctness.

### Selected Step Context

The compact step context should be driven by the final dependency closure.

For each on-formula binding:

- select its `candidate_id`
- select its `seed_refs`
- select its `observation_refs`
- select its `candidate_refs`
- include its deduction decision
- include its materialized `new_column_id`

For each step, also include any public visible columns needed to interpret expressions in that step. This allows Nemotron to describe the step without seeing unrelated audit noise.

### Rewrite Prompt Changes

Current `rewrite/prompts.py` serializes `GroundedProblemSummary` directly:

```python
serialize_grounded_summary(summary)
```

That should change to serialize the compact DTO.

Recommended prompt language:

```text
You are rewriting a compact public grounding DTO into final markdown reasoning.
Use only the provided public rewrite grounding payload.
Do not invent hidden formulas, private replay nodes, gold answers, or missing evidence.
Preserve ids, materialization order, caveats, and final answer exactly.
Use solution_calculation.answer as authoritative.
Do not recompute candidates.
Do not output JSON.
End with exactly one final answer line: Answer: <answer>
```

The prompt should describe the compact fields:

- `input`: public examples and target input
- `steps`: compressed public trace by step
- `observations`: selected public evidence and claims
- `candidates`: selected candidates and fit summaries
- `deduction`: selected materialization/rejection decisions
- `solution_calculation`: deterministic target evaluation over on-formula columns

### Tests

Add tests that lock the intended behavior.

Recommended tests:

```text
test_rewrite_grounding_payload_omits_full_public_audit_outputs
test_rewrite_grounding_payload_has_plain_input_without_pattern_records_or_coverage_requirements
test_rewrite_grounding_payload_includes_target_as_standalone_field
test_solution_calculation_uses_only_final_dependency_closure
test_solution_calculation_orders_dependencies_before_final_column
test_rewrite_prompt_uses_compact_payload_under_character_budget
test_rewrite_payload_preserves_final_answer_path_and_answer
```

For the `01e395d0` regression artifact, assert:

- `final_answer_path.column_id == "Col_6"`
- `final_answer_path.expression == "OR(Col_1,Col_4)"`
- `solution_calculation.answer == "01011101"`
- `solution_calculation.on_formula_columns` includes `Col_6`
- `solution_calculation.on_formula_columns` includes only dependencies needed by `Col_6`
- serialized rewrite prompt is below a fixed budget

The exact budget can be character-based at first, for example under 50k characters, then replaced with token accounting if needed.

## Open Design Decisions

- Should the compact DTO be named `rewrite_grounding.json`, `public_rewrite_summary.json`, or should it replace `grounded_problem_summary.json`?
- Should `grounded_problem_summary.json` remain full audit, or be renamed to `grounded_problem_audit.json`?
- How much non-final materialized context should be included per step?
- Should important rejected candidates be selected automatically, or only when they are referenced by final-path caveats?
- Should Step 1 range/shift improvements be implemented before compact rewrite DTO, or independently?
- After the compact projection is stable, should the lower observation schemas gain first-class structured transform fields so the projection no longer has to derive them?
- Should `PatternClaim` remain an audit-only bridge, or should future public layers reduce its role if presentation hypotheses prove sufficient?

## Recommendation

Implement the compact rewrite DTO as an additive artifact first. Keep the private solver, existing public layer outputs, and step grounding files unchanged while this projection is built. The current Step 1 `P* -> C* -> H*` grouping should remain available for search and audit, but the rewrite DTO should project stricter presentation hypotheses from selected `P*` records instead of exposing current `C*` claims or raw `H*` wording.

Once the compact DTO is stable and rewrite works reliably, decide whether to shrink or rename the current top-level `grounded_problem_summary.json`. Only revisit the lower observation schemas or private solver if the projection reveals a real correctness problem, such as on-formula candidates that cannot be traced to public patterns or final answer derivation that depends on private data.

The core principle: the rewrite LLM should see the public proof path, not the entire public audit database.
