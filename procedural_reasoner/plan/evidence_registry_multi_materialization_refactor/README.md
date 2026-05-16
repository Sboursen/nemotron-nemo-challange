# Procedural Reasoner Evidence Registry And Multi-Materialization Refactor Plan

This directory is the new authoritative refactor plan for `procedural_reasoner`.

`implementation_addendum.md` in this same directory captures the current-code anchors, resolved policy choices, and dependency-clean execution notes that a build agent should use before editing runtime code.

It replaces the old single-choice phase-05-plus direction with a model that keeps the good evidence-registry work from phases 1-4 and then continues with a multi-materialization runtime.

Old plan reference for phases 1 - 4: references/tonghuikang/procedural_reasoner/plan/evidence_registry_refactor

## Why This New Plan Exists

The previous refactor plan improved the evidence layer, but it still preserved three runtime assumptions that no longer fit the target system:

1. one reasoning step equals one chosen operation,
2. deduction chooses one winner,
3. shown eligible candidates are a capped shortlist.

The new target system is different:

1. one `Step_N` is one reasoning iteration,
2. one `Step_N` may materialize multiple visible derived columns,
3. all immediate on-formula frontier candidates are shown as eligible,
4. exactly one explicit non-eligible contrast candidate is shown on non-final steps,
5. deduction confirms and explains the full materialization set instead of picking one winner.

## Current Status

1. The visible-source invariant work from the old phase 1 is still valid.
2. The shared evidence-registry work from the old phase 2 is still directionally valid.
3. The candidate-blind observation cutover from the old phase 3 is still valid.
4. The grouped candidate-local evidence direction from the old phase 4 is still valid.
5. The old phase-05 to phase-08 plan is not valid anymore because it still assumes single-choice step advancement and `Step_X` as both reasoning-step id and visible-column id.
6. After the grounded-summary and rewrite cutover, phase 10 hardens validator, prompt, and cleanup gaps that were only visible once phase 09 became real.
7. Phase 11 then normalizes saved LLM response artifacts into canonical parsed JSON plus investigation metadata so prompt and validator failures can be debugged from one stable on-disk surface.
8. Phase 12 tightens the observation, candidate, and deduction prompt contracts so field meaning and output-construction guidance are explicit without wasting prompt tokens.
9. Phase 13 hardens the grounded compaction and rewrite boundary so the final narrative path stays fact-preserving, plural-materialization-safe, and token-efficient.
10. Phase 14 reduces prompt-surface evidence bloat with a minimal filtering and projection layer so observation and candidate prompts stop carrying unnecessary raw evidence payload.
11. Phase 15 restores dropped observation pattern examples, widens observation prompt-facing pattern coverage, and reframes observation claims as grouped grounded synthesis rather than one-pattern paraphrase.
12. Phase 15 is now implemented in the active `renderer.py` and observation prompt template/test surfaces.

## Core Identity Split

This refactor is built around one non-negotiable separation:

1. `Step_N` means one reasoning iteration only.
2. `Col_N` means one materialized visible derived column only.
3. Expressions may reference `IN` and `Col_N`, never `Step_N`.
4. Diff columns are keyed by visible columns, for example `Diff_Col_1_X_OUT`.

Examples:

1. `Step_1` is the first reasoning step.
2. `Col_1` is the first materialized derived column.
3. `ROTL_4(Col_1)` is legal if `Col_1` is already visible.
4. `ROTL_4(Step_1)` is never legal because `Step_1` is not a visible operand. We are no longer depending on steps in any was other then to organize the reasoning.

## Locked Decisions

These decisions are already made for this plan.

1. Use `_` consistently in ids, schema field names, headings, and examples where ids appear.
2. Use `Step_1`, `Step_2`, ... for reasoning-step ids.
3. Use `Col_1`, `Col_2`, ... for visible derived columns.
4. Use `Diff_Col_1_X_OUT`, `Diff_Col_2_X_OUT`, ... for diff columns.
5. Never use `Step_A`, `Step_B`, or any lettered step naming in truth tables or visible trace.
6. Never use hexadecimal or decimal numeric values in examples or prompt contracts.
7. Always use full binary strings such as `00000110`. Never convert binary into decimals or hexadecimals.
8. Use `?` for unknown target outputs or target diff cells, not `0x??` or other placeholders.
9. Use `rows`, not `values`, in all new phase DTOs and examples.
10. Each `rows` entry contains example rows and the target row in the same structure.
11. Observation input is solver-produced fact input.
12. Observation output is LLM-produced synthesis over solver facts.
13. `pattern_definitions` belong to solver-produced input, not LLM output.
14. `relation_evidence` belong to solver-produced input, not LLM output.
15. Observation output should contain `pattern_claims` and `operation_hypotheses`.
16. Candidate input should use one top-level `candidates` array.
17. Candidate phase must remain blind to `eligible` and `non_eligible` status.
18. Deduction phase is the first phase that sees eligibility metadata.
19. On non-final steps, all immediate on-formula frontier candidates are shown as `eligible`.
20. On non-final steps, exactly one explicit `non_eligible_contrast` candidate is also shown.
21. On final steps, all immediate on-formula frontier candidates are shown and no contrast candidate is added.
22. The full immediate on-formula frontier must always be shown as eligible. Do not cap or truncate it.
23. Deduction should return the full eligible materialization set for the step.
24. Deduction is not a winner-selection phase anymore.
25. Validator should enforce exact equality between the shown eligible set and the returned materialized set.
26. Validator should also enforce exact exclusion of the shown `non_eligible_contrast` candidate.
27. The evidence layer stays step-scoped and is always built from one pre-step visible snapshot.
28. No newly materialized `Col_N` may participate in evidence for sibling candidates inside the same step.
29. Finality is a post-step runtime check, not a pre-step observation fact.
30. A run is solved immediately after the first step whose post-step trace contains exactly one derived `Col_N` whose `Diff_Col_N_X_OUT` is all zero on all example rows.
31. The target-row diff cell for that final column remains `?` until final target evaluation and is not part of the all-zero finality check.
32. The final step should collapse to one final candidate.
33. If more than one distinct final candidate survives, treat that as an invariant failure unless they were already deduplicated as the same expression.
34. Any `evidence_refs`, `observation_refs`, or `candidate_refs` used in an LLM prompt must resolve to concrete evidence records included in that same prompt payload.
35. No prompt may contain dangling ids that are not defined in the same rendered input.
36. `family_tags` must come from a closed documented vocabulary rather than ad hoc invented strings.
37. Candidate ids use flat step-qualified ids such as `Step_2_Cand_1`.
38. Sibling `Col_N` order does not carry semantic meaning, but runtime naming, persistence, and rendering must use one deterministic creation order.
39. The deterministic order for shown eligible candidates and same-step materialization should follow the frontier order already produced by the runtime, then be stored explicitly as creation order.
40. The shown non-final contrast candidate should come from the visible-source legal off-formula vocabulary and should be weaker than the eligible set when possible, otherwise use the best off-formula fallback.
41. Expression deduplication for materialization and finality uses canonical raw-expression identity, not evaluated-value equality.
42. If two different raw expressions happen to evaluate to the same rows, keep them distinct unless they were already canonicalized to the same expression upstream.
43. Entering a new step with an already-final trace is an invariant failure such as `trace_already_final_before_step`, not a recoverable branch.
44. Compaction should become a hybrid:
   - deterministic grounded step rendering first,
   - Nemotron rewrite second.
45. Gemma-style reasoning phases do the actual teaching and stepwise reasoning.
46. Nemotron should lightly rewrite already-grounded summaries into final CoT style and should not decide what facts to include.
47. The final Nemotron rewrite should run once per `problem_id`, not once per step.
48. Never rely on lexicographic sort order for `Col_1`, `Col_2`, `Col_10` style ids.
49. Store numeric creation order or parse numeric suffixes when ordering ids.

## Non-Negotiable Runtime Invariants

1. Every LLM phase within one `Step_N` sees the same pre-step visible state.
2. Observation, candidate evaluation, and deduction all operate over the same pre-step snapshot.
3. Evidence is computed once from the pre-step state and then reused.
4. The runtime may only materialize new `Col_N` after deduction is validated.
5. A candidate shown in a step may only use `IN` and already-visible `Col_N` operands.
6. Unresolved frontier expressions may never appear as visible operands.
7. Prompt markdown is presentation only and must never become semantic source of truth.
8. Final CoT rendering must consume validated semantic records, not packet markdown.
9. All phase outputs must validate with strict exact-key schemas.
10. Deduction may explain uncertainty, but it may not change the solver-owned eligible set.

## Target Architecture

At completion, the active architecture should have these layers.

1. Trace state layer.
   - Owns visible columns: `IN`, `OUT`, `Col_N`, `Diff_Col_N_X_OUT`.
   - Owns materialized expressions, processed node ids, and creation order.

2. Shared evidence-registry layer.
   - Owns `TraceSnapshot`.
   - Owns solver-produced `PatternDefinition` and `RelationEvidence`.
   - Builds one step-scoped observation evidence bundle and one candidate-local evidence bundle per shown candidate.

3. Frontier and materialization layer.
   - Computes the full immediate on-formula frontier.
   - Computes the one shown non-eligible contrast candidate on non-final steps.
   - Maps validated deduction output into new `Col_N` records.

4. LLM phase DTO and packet layer.
   - Builds canonical structured JSON inputs.
   - Renders human-readable packets from those DTOs.
   - Validates structured outputs.

5. Grounded summary and final CoT layer.
   - Builds deterministic grounded step summaries.
   - Sends those summaries to Nemotron for final rewrite.
   - Renders final CoT from validated semantic state, not packet formats.

## Evidence Layer And Multi-Materialization Runtime

The evidence layer and the new runtime must meet at one stable boundary:

`pre_step_visible_state -> evidence_bundles -> llm_phases -> validated_materialization_set -> post_step_visible_state`

Implications:

1. `Step_1` builds evidence from `IN` and `OUT` only.
2. `Step_2+` builds evidence from `IN`, `OUT`, and all already-materialized `Col_N` plus their diff columns.
3. If `Step_3` materializes `Col_4` and `Col_5`, neither candidate may rely on the other inside `Step_3` evidence.
4. `Col_4` and `Col_5` become visible only in `Step_4` input.

## Final-Step Definition

The new definition is:

1. A step is final if, after materializing its validated eligible set, the post-step trace contains exactly one derived `Col_N` whose `Diff_Col_N_X_OUT` is all zero on all example rows.
2. The target-row diff cell for that same column remains `?` at this stage and is not part of the finality predicate.
3. The run terminates immediately after that step.
4. The final step should have no explicit `non_eligible_contrast` candidate.
5. The final frontier should collapse to one final candidate.

## Canonical Phase DTO Direction

The new runtime should validate and persist structured DTOs, then render prompt packets from them.

Required DTO families:

1. `Observation_Phase_Input`
2. `Observation_Phase_Output`
3. `Candidate_Phase_Input`
4. `Candidate_Phase_Output`
5. `Deduction_Phase_Input`
6. `Deduction_Phase_Output`
7. `Grounded_Step_Summary`
8. `Grounded_Problem_Summary`
9. `Nemotron_Rewrite_Input`

### Observation Phase Input

Observation input should contain solver-produced facts only.

`Step_1` is the special case with no `Col_N` or diff columns yet.

Minimum `Step_1` shape:

```json
{
  "step_id": "Step_1",
  "visible_columns": [
    {"column_id": "IN", "kind": "input"},
    {"column_id": "OUT", "kind": "output"}
  ],
  "rows": [
    {
      "row_id": "Row_1",
      "kind": "example",
      "cells": {
        "IN": "00000110",
        "OUT": "00000000"
      }
    },
    {
      "row_id": "Row_target",
      "kind": "target",
      "cells": {
        "IN": "01011011",
        "OUT": "?"
      }
    }
  ],
  "pattern_definitions": ["..."],
  "relation_evidence": []
}
```

`Step_2+` shape example:

Minimum `Step_2+` shape:

```json
{
  "step_id": "Step_2",
  "visible_columns": [
    {"column_id": "IN", "kind": "input"},
    {"column_id": "OUT", "kind": "output"},
    {"column_id": "Col_1", "kind": "derived"},
    {"column_id": "Diff_Col_1_X_OUT", "kind": "diff"}
  ],
  "rows": [
    {
      "row_id": "Row_1",
      "kind": "example",
      "cells": {
        "IN": "11111001",
        "OUT": "10111110",
        "Col_1": "00111110",
        "Diff_Col_1_X_OUT": "10000000"
      }
    },
    {
      "row_id": "Row_2",
      "kind": "example",
      "cells": {
        "IN": "01001111",
        "OUT": "10010110",
        "Col_1": "00010011",
        "Diff_Col_1_X_OUT": "10000101"
      }
    },
    {
      "row_id": "Row_target",
      "kind": "target",
      "cells": {
        "IN": "01011011",
        "OUT": "?",
        "Col_1": "00010110",
        "Diff_Col_1_X_OUT": "?"
      }
    }
  ],
  "pattern_definitions": [
    {
      "pattern_id": "P_1",
      "scope": "step_shared",
      "summary": "Rows Row_1 and Row_2 both show that `Col_1[b7]` stays different from `OUT[b7]` while lower mismatches are distributed across different lower slices, so the residual is structured rather than random. In Row_1, `Col_1=00111110` and `OUT=10111110`, which isolates the mismatch to bit `b7`. In Row_2, `Col_1=00010011` and `OUT=10010110`, which repeats the `b7` mismatch but adds lower residual bits.",
      "matched_examples": [
        {
          "row_id": "Row_1",
          "source_bits": "Col_1[b7]=0",
          "target_bits": "OUT[b7]=1",
          "why_it_matters": "the high-bit mismatch survives after Col_1 and becomes a stable residual fact"
        },
        {
          "row_id": "Row_2",
          "source_bits": "Col_1[b7]=0",
          "target_bits": "OUT[b7]=1",
          "why_it_matters": "the same high-bit mismatch repeats on another row instead of appearing as a one-off accident"
        }
      ],
      "excluded_examples": [],
      "exception_analysis": "No direct exception is shown in this minimal example pair, but Row_2 already demonstrates that the residual is not confined to the top bit alone. That means the persistent `b7` mismatch is stable, while lower residual structure still needs explanation.",
      "implication_for_search": "Prefer candidate families that preserve much of `Col_1` while selectively repairing the residual mismatch, instead of families that fully replace visible structure."
    }
  ],
  "relation_evidence": [
    {
      "relation_id": "R_1",
      "summary": "Rows Row_1 and Row_2 show that `Diff_Col_1_X_OUT` captures the remaining mismatch after applying `Col_1`, and that the residual is localized differently by row rather than spread uniformly. Row_1 gives `Diff_Col_1_X_OUT=10000000`, while Row_2 gives `Diff_Col_1_X_OUT=10000101`.",
      "matched_examples": [
        {
          "row_id": "Row_1",
          "left_value": "00111110",
          "right_value": "10111110",
          "relation_value": "10000000",
          "why_it_matters": "only the highest bit remains different on this row"
        },
        {
          "row_id": "Row_2",
          "left_value": "00010011",
          "right_value": "10010110",
          "relation_value": "10000101",
          "why_it_matters": "this row keeps the same high-bit mismatch but also carries lower residual differences"
        }
      ],
      "excluded_examples": [],
      "exception_analysis": "The residual shape changes between Row_1 and Row_2, so the next candidate family cannot assume a single fixed-bit repair. It must explain both the stable top-bit mismatch and the row-varying lower residuals.",
      "implication_for_search": "Prefer candidates that act like residual repair or selective bit realignment rather than candidates that discard `Col_1` structure entirely."
    }
  ]
}
```

### Observation Phase Output

Observation output should contain grounded synthesis only.

Minimum required shape:

```json
{
  "pattern_claims": [
    {
      "claim_id": "Obs_1",
      "summary": "Rows Row_1 and Row_2 suggest that the remaining error after `Col_1` is not a full recomputation of `OUT`. Row_1 isolates the residual to `b7` because `Col_1=00111110` and `OUT=10111110`. Row_2 repeats the `b7` mismatch with added lower residual bits because `Col_1=00010011` and `OUT=10010110`. Together these rows indicate that the next operation should preserve visible structure and only repair part of the residual.",
      "evidence_refs": ["P_1", "R_1"],
      "matched_examples": [
        {
          "row_id": "Row_1",
          "observed_input": "00111110",
          "observed_output": "10111110",
          "observed_relation": "10000000",
          "why_it_matters": "the row isolates a single-bit residual at the top bit"
        },
        {
          "row_id": "Row_2",
          "observed_input": "00010011",
          "observed_output": "10010110",
          "observed_relation": "10000101",
          "why_it_matters": "the row shows the same top-bit residual together with lower residual changes"
        }
      ],
      "excluded_examples": [],
      "exception_analysis": "The lower residual differs between Row_1 and Row_2, so a one-line claim like 'flip the top bit' would be too weak. The stable fact is the repeated `b7` mismatch; the lower residual still needs a family-level explanation.",
      "implication_for_search": "Favor candidate families that keep most visible structure intact and selectively realign residual bits."
    }
  ],
  "operation_hypotheses": [
    {
      "hypothesis_id": "Hyp_1",
      "name": "preserve_most_of_col_1_while_realigning_the_residual_bits",
      "family_tags": ["residual_alignment", "partial_preservation"],
      "parameter_guess": [],
      "summary": "Rows Row_1 and Row_2 support a follow-up operation family that keeps much of `Col_1` intact while moving or mixing only the residual mismatched bits. This is stronger than saying a generic shift might help because Row_1 shows a pure `b7` residual while Row_2 shows the same `b7` residual together with lower-bit disagreement.",
      "evidence_refs": ["Obs_1", "P_1", "R_1"],
      "matched_examples": [
        {
          "row_id": "Row_1",
          "input_bits": "00111110",
          "output_bits": "10111110",
          "claim": "`Col_1[b6..b0]` already matches most of `OUT`, while only `b7` differs, so a structure-preserving correction remains plausible on this row"
        },
        {
          "row_id": "Row_2",
          "input_bits": "00010011",
          "output_bits": "10010110",
          "claim": "the row keeps the same `b7` issue while also needing lower-bit repair, suggesting selective residual handling rather than full replacement"
        }
      ],
      "excluded_examples": [],
      "exception_analysis": "The two rows do not support a single exact bit action such as 'flip only `b7`'. The family remains plausible only at the level of residual-preserving behavior, not as a fully fixed operator identity yet.",
      "implication_for_search": "Prioritize candidate families that preserve visible slices and rework a limited residual, then let later candidate-local evidence separate rotation, shift, or mixing subfamilies."
    }
  ]
}
```

### Candidate Phase Input

Candidate phase input should stay blind to eligibility labels.

Minimum required shape:

```json
{
  "step_id": "Step_2",
  "observation_output": {
    "pattern_claims": ["..."],
    "operation_hypotheses": ["..."]
  },
  "candidates": [
    {
      "candidate_id": "Step_2_Cand_1",
      "expression": "ROTL_4(IN)",
      "source_column_ids": ["IN"],
      "rows": [
        {
          "row_id": "Row_1",
          "kind": "example",
          "cells": {
            "IN": "11111001",
            "OUT": "10111110",
            "ROTL_4(IN)": "10011111"
          }
        },
        {
          "row_id": "Row_target",
          "kind": "target",
          "cells": {
            "IN": "01011011",
            "OUT": "?",
            "ROTL_4(IN)": "10110101"
          }
        }
      ],
      "pattern_definitions": ["..."],
      "relation_evidence": ["..."]
    }
  ]
}
```

### Candidate Phase Output

Candidate output should remain grounded and candidate-local.

Minimum required shape:

```json
{
  "candidates": [
    {
      "candidate_id": "Step_2_Cand_1",
      "expression": "ROTL_4(IN)",
      "summary": "Rows Row_1 and Row_2 support this candidate more strongly than a generic near-match claim would. In Row_1, the candidate gives `10011111` against `OUT=10111110`, preserving the middle slice while isolating a smaller residual than several alternatives. In Row_2, the candidate gives `11110100` against `OUT=10010110`, again preserving key visible structure while leaving a patterned residual rather than random disagreement.",
      "observation_refs": ["Obs_1", "Hyp_1"],
      "candidate_refs": ["CP_1", "CR_1"],
      "matched_examples": ["..."],
      "excluded_examples": ["..."],
      "exception_analysis": "Any excluded rows must name the exact rows, slices, and bits where the candidate stops matching the observation-guided expectation. Those exceptions are required for honest candidate-local reasoning.",
      "implication_for_search": "State explicitly whether the candidate should stay eligible because it preserves the right structure despite exceptions, or whether the exceptions break the family-level explanation."
    }
  ]
}
```

### Deduction Phase Input

Deduction is the first phase that sees eligibility labels.

Minimum required shape:

```json
{
  "step_id": "Step_2",
  "is_final_step": false,
  "observation_output": {"...": "..."},
  "candidate_output": {"...": "..."},
  "candidates": [
    {
      "candidate_id": "Step_2_Cand_1",
      "expression": "ROTL_4(IN)",
      "role": "eligible"
    },
    {
      "candidate_id": "Step_2_Cand_2",
      "expression": "SHL_1(IN)",
      "role": "eligible"
    },
    {
      "candidate_id": "Step_2_Cand_3",
      "expression": "NOT_ROTL_4(IN)",
      "role": "non_eligible_contrast"
    }
  ],
  "eligible_candidate_ids": ["Step_2_Cand_1", "Step_2_Cand_2"],
  "non_eligible_contrast_candidate_id": "Step_2_Cand_3"
}
```

### Deduction Phase Output

Minimum required shape:

```json
{
  "summary": "Rows Row_1 and Row_2 keep both eligible candidates plausible from the visible evidence, so both should be materialized together for the next step. The contrast candidate should not be materialized because it is not on the immediate formula frontier even if parts of its row behavior overlap with visible claims.",
  "matched_examples": ["..."],
  "excluded_examples": ["..."],
  "exception_analysis": "If one eligible candidate has a known exception row, the deduction must explain why that exception still allows frontier materialization instead of hiding it.",
  "implication_for_search": "Explain how materializing the full eligible set exposes new visible columns that the next step can compare directly.",
  "materialized_candidate_ids": ["Step_2_Cand_1", "Step_2_Cand_2"]
}
```

## Mandatory Schema Rules

These are implementation rules, not optional style suggestions.

1. All phase DTO models should reject unknown fields.
2. `step_id` must match `Step_\\d+`.
3. Derived `column_id` must match `Col_\\d+`.
4. Diff ids must match `Diff_Col_\\d+_X_OUT`.
5. `candidate_id` must match `Step_\\d+_Cand_\\d+`.
6. Row ids must match `Row_\\d+` or `Row_target`.
7. Known binary cells must match `[01]{8}`.
8. Only target `OUT` and target diff cells may contain `?`.
9. Candidate-phase entries must preserve exact `candidate_id` and `expression` pairs from the shown frontier.
10. Deduction output must preserve exact candidate ids and return `materialized_candidate_ids` only from the shown eligible set.
11. On final steps, `non_eligible_contrast_candidate_id` should be `null` and no shown candidate may have role `non_eligible_contrast`.
12. Remove old fields such as `fit`, `limitations`, `chosen`, `preferred`, and `support` from the new DTOs.

## Candidate Identity And Ordering Rules

Use these rules throughout the runtime.

1. Candidate identity is solver-owned, not LLM-invented.
2. Build the full immediate on-formula frontier first.
3. Assign flat ids in shown order: `Step_2_Cand_1`, `Step_2_Cand_2`, ...
4. Preserve the exact candidate `expression`, `source_column_ids`, `consumed_node_ids`, and raw-expression identity alongside each id.
5. Candidate ids only need to be stable within one step because they are step-qualified already.
6. The same deterministic shown order should drive candidate id assignment, persisted candidate arrays, deduction `eligible_candidate_ids`, and same-step `Col_N` materialization order.

## Contrast Selection Rule

Use this algorithm on non-final steps.

1. Build the visible-source legal off-formula vocabulary.
2. Score or rank those off-formula candidates with the same runtime feature pipeline already used for frontier ranking.
3. Prefer the best off-formula candidate whose score is weaker than the weakest eligible immediate-frontier candidate.
4. If no off-formula candidate satisfies that weaker-than-eligible preference, use the best available off-formula fallback.
5. If no legal off-formula candidate exists at all, treat that as an invariant failure rather than silently omitting the contrast.

## Finality And Equivalence Rules

1. Materialization deduplication uses canonical raw-expression identity.
2. Post-step finality checks the full post-step trace after all validated eligible candidates are materialized.
3. Compute the set of derived columns whose diff vs `OUT` is all zero on example rows only.
4. If that set size is `0`, continue.
5. If that set size is `1`, terminate successfully.
6. If that set size is greater than `1`, raise an invariant failure because more than one distinct final candidate survived.
7. If the trace is already final before a new step begins, raise `trace_already_final_before_step`.

## Reference Dereferencing Rule

Any phase payload sent to an LLM must contain both:

1. the ids used in references such as `evidence_refs`, `observation_refs`, and `candidate_refs`, and
2. the concrete records those ids resolve to.

Rules:

1. Observation prompt contains direct `pattern_definitions` and `relation_evidence` records, so no dereferencing issue exists there.
2. Candidate prompt must contain the observation outputs it cites and the concrete evidence records behind those cited ids.
3. Deduction prompt must contain the observation outputs, candidate outputs, and the concrete evidence records behind every referenced id.
4. Final grounded summaries and Nemotron rewrite input must present the actual grounded content, not just ids.
5. Validators should reject any rendered prompt payload that contains dangling unresolved refs.

## Family Tag Vocabulary

`family_tags` must come from a closed vocabulary. Start with the following allowed tags:

1. operator-family tags:
   - `shift_left`
   - `shift_right`
   - `rotate_left`
   - `rotate_right`
   - `bitwise_not`
   - `xor`
   - `and`
   - `or`
   - `majority`
2. behavior tags:
   - `partial_preservation`
   - `residual_alignment`
   - `high_bit_residual`
   - `low_bit_transfer`
   - `zero_fill`
   - `wraparound`
   - `slice_preservation`
   - `localized_exception`
   - `near_match_not_exact`

If later work needs more tags, extend the vocabulary explicitly in docs and validators instead of inventing one-off strings inline.

### Grounded Step Summary, Grounded Problem Summary, And Nemotron Rewrite

Compaction should become a three-stage process.

1. Deterministic script produces `Grounded_Step_Summary`.
2. Deterministic script aggregates all step summaries into one `Grounded_Problem_Summary` for the `problem_id`.
3. Nemotron rewrites that one problem-level grounded summary into final CoT style.

Minimum grounded problem-summary direction:

```json
{
  "problem_id": "bf20f12c",
  "target_input": "01011011",
  "step_summaries": [
    {
      "step_id": "Step_2",
      "observations": [
        {
          "summary": "Rows Row_1 and Row_2 show that `Col_1` leaves a repeated high-bit residual while lower residual bits vary by row, so the next operation should preserve visible structure and repair only part of the mismatch.",
          "matched_examples": ["..."],
          "excluded_examples": ["..."],
          "exception_analysis": "...",
          "implication_for_search": "..."
        }
      ],
      "candidate_summaries": [
        {
          "candidate_id": "Step_2_Cand_1",
          "expression": "ROTL_4(IN)",
          "summary": "Rows Row_1 and Row_2 both preserve strong visible structure while leaving a smaller patterned residual than several alternatives.",
          "matched_examples": ["..."],
          "excluded_examples": ["..."],
          "exception_analysis": "...",
          "implication_for_search": "..."
        }
      ],
      "deduction_summary": {
        "summary": "Materialize all eligible candidates and reject the one explicit non-eligible contrast candidate.",
        "matched_examples": ["..."],
        "excluded_examples": ["..."],
        "exception_analysis": "...",
        "implication_for_search": "..."
      },
      "materialized_columns": [
        {
          "column_id": "Col_2",
          "candidate_id": "Step_2_Cand_1",
          "expression": "ROTL_4(IN)"
        }
      ]
    }
  ],
  "final_formula_summary": "...",
  "target_evaluation_summary": "..."
}
```

Nemotron should rewrite the deterministic grounded problem summary and should not decide which facts to keep.

## Nemotron Validation And Fallback

1. Deterministic code owns factual selection, step order, candidate identities, and the boxed answer.
2. Nemotron input must be built only from validated grounded summaries.
3. Nemotron output should be structured enough to validate against the grounded summary before rendering.
4. Reject a rewrite if it fails to parse, returns mismatched `step_id` coverage, introduces unknown `Step_`, `Col_`, `Diff_`, `Row_`, or `Step_*_Cand_*` ids, changes the boxed final answer, or adds facts not grounded in the deterministic summary.
5. On any rewrite failure, fall back to deterministic grounded rendering and do not fail the solver run.

## Explanation Quality Requirements

All new explanation contracts should avoid weak generic phrasing such as:

1. "a small rotation may help",
2. "this candidate looks plausible",
3. "the mismatch seems lower".

Instead, explanation entries must be tied to explicit binary examples and why those examples matter.

Minimum standard for explanation-bearing fields:

1. Every explanation-bearing record should use this structure:
   - `summary`
   - `matched_examples`
   - `excluded_examples`
   - `exception_analysis`
   - `implication_for_search`
2. The `summary` must already mention the exact rows, columns, bit slices, and transformation behavior at stake, not just a high-level conclusion.
3. Every observation claim must cite `evidence_refs` and include at least one concrete matched or excluded example.
4. Every operation hypothesis must include example-backed reasoning, not just a family name.
5. Every candidate assessment must include example-backed reasoning.
6. Deduction must include concrete row-backed reasons for materializing the eligible set and rejecting the contrast candidate.
7. `exception_analysis` must explain which rows or slices fail, how they fail, and whether that failure weakens or kills the broader reasoning entry.
8. `implication_for_search` must explain what the runtime should do with that reasoning entry: keep a family eligible, demote a candidate, preserve a slice, expose a new residual, or terminate the run.

The style target should be closer to the richer narrative seen in `references/tonghuikang/procedural_reasoner/.tmp/procedural-reasoner-v2/20260513_074435/bf20f12c/`, but updated to the new structured contracts and without carrying forward the old single-choice assumptions.

## Dependency-Clean Phase Order

1. `phase-05-step-and-column-identity-split.md`
2. `phase-01-visible-source-and-frontier-invariants.md`
3. `phase-02-shared-evidence-registry.md`
4. `phase-03-candidate-blind-observation.md`
5. `phase-04-candidate-local-evidence.md`
6. `phase-08-llm-phase-io-and-packet-redesign.md`
7. `phase-06-full-frontier-eligibility-and-multi-materialization.md`
8. `phase-07-runtime-validator-and-artifact-cutover.md`
9. `phase-09-grounded-summary-nemotron-rewrite-and-final-cot.md`
10. `phase-10-contract-hardening-and-rewrite-guardrails.md`
11. `phase-11-response-artifacts-and-provider-investigation.md`
12. `phase-12-prompt-contract-standardization-and-token-budget.md`
13. `phase-13-grounded-compaction-and-rewrite-budget.md`
14. `phase-14-prompt-evidence-filtering-and-budget-guardrails.md`

## Build Agent Notes

1. Land `phase-05` first in the active codebase because current runtime still aliases visible columns through `Step_A`-style identities.
2. Land `phase-08` before `phase-07` because validators and artifacts need the new DTO shapes before they can enforce or persist them.
3. Existing code seams to replace are summarized in `implementation_addendum.md` in this directory.
4. Existing tests still lock old contracts such as `Step_A`, `Diff_Step_A_OUT`, singular `chosen`, and free-form compaction. Rewrite them as part of the phase that removes each contract.
