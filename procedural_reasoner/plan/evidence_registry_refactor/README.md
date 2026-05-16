# Procedural Reasoner Evidence Registry Refactor Plan

This directory is the implementation plan for the next `procedural_reasoner` refactor.

The goal is to reorganize the runtime around a shared structured evidence registry while keeping the LLM packet surfaces and the final CoT renderer fully decoupled.

## Why This Refactor Exists

The current implementation is split along the wrong boundaries:

1. `evidence.py` builds only part of the observation facts.
2. `pattern_engine.py` extracts only one family of visible patterns.
3. `candidates.py` owns row-match and near-match evidence, but mostly for ranking.
4. `renderer.py` recomputes evidence while formatting packets.
5. observation responses are forced into prose buckets that mainly restate solver facts.
6. candidate negatives are currently synthesized from frontier expressions instead of only from currently visible source columns.

This creates duplicated logic, prompt leakage, and illegal shown candidates such as `NOT_SHR_2(ROTL_4(IN))` at a step where `ROTL_4(IN)` has not been materialized into the visible trace.

## Locked Decisions

These decisions are already made and are not open during implementation.

1. The runtime should use one shared structured evidence registry data layer.
2. The runtime should not use one shared presentation layer.
3. Observation-packet rendering and final CoT rendering must remain decoupled.
4. Observation-phase evidence and candidate-phase evidence must remain separate, even when they share underlying data shapes.
5. Observation phase may only reason over the current visible truth table.
6. Candidate phase may reason over candidate truth tables in comparison to the current visible trace.
7. Candidate phase may reference observation evidence IDs.
8. The runtime should distinguish between the full immediate on-formula frontier, the shown eligible on-formula candidates, and the shown negative padding candidates.
9. Evidence IDs must use separate namespaces:
   - observation pattern IDs: `P*`
   - observation relation IDs: `R*`
   - candidate-local pattern IDs: `CP*`
   - candidate-local relation IDs: `CR*`
10. `RelationEvidence` should be generic, even if the observation phase only uses visible diff-style instances.
11. `ColumnProfile` should not be introduced.
12. `pattern_definitions` should be solver-produced structured facts, not LLM-produced restatements.
13. `pattern_definitions` should be claim-free.
14. The observation LLM should synthesize higher-level claims from solver facts instead of rewriting them.
15. The old observation prose buckets should be replaced by structured outputs.
16. The old single `current_operation_hypothesis` field should be removed.
17. Observation output should support multiple hypotheses, not one dominant hypothesis.
18. Hypotheses do not need explicit ranking or a `plausibility` field.
19. Hypothesis array order should not carry semantic meaning.
20. Observation output does not need a separate summary field.
21. Hypothesis `name` should remain free-text.
22. Hypothesis `parameter_guess` should be a list.
23. Hypothesis support and exclusion examples should be structured objects.
24. Observation hypotheses should also expose machine-usable tags for solver reranking.
25. Observation prompts must not leak a solver-preselected candidate expression.
26. Observation prompts must not include operator definitions.
27. Observation prompts must not include `Active Target Metadata` that exposes a solver-preselected candidate expression.
28. Candidate evaluation should be solver-choice-blind and should not receive a solver-preselected candidate expression.
29. Any shown candidate operation, whether unary, binary, or ternary, must use only currently visible source columns as operands.
30. Currently visible source columns means `IN` and already materialized `Step_X` columns, not unresolved frontier expressions.
31. All shown immediate on-formula candidates are eligible deduction choices.
32. Negatives are contrast-only padding candidates and are never eligible deduction choices.
33. The solver may cap shown eligible on-formula candidates at 3, but should shortlist them using validated observation output plus solver evidence.
34. Any shown negative should score below the weakest shown eligible on-formula candidate under the solver shortlist policy.
35. The final CoT renderer should consume semantic step outputs, not prompt packets or prompt-only evidence views.
36. Compaction should run as a separate last phase with model `nemotron-3-nano:30b-cloud` using the same base URL as the other runtime calls.
37. Compaction output should remain markdown text, not JSON, but it should still follow an explicit evidence-grounded narrative structure.
38. Compaction should list observation patterns and hypotheses, summarize candidates and their fits, and justify the chosen operator using only grounded facts from the validated phase responses.
39. Compaction should include both positive and negative truth-table evidence when that evidence is present upstream.

## Non-Negotiable Rules

1. Solver-produced facts must be normalized once into structured records before packet rendering.
2. The scheduler, renderers, validators, and artifact writers should consume the same shared evidence records rather than recomputing parallel interpretations.
3. Observation packets must be candidate-blind in both wording and data.
4. Candidate packets must be solver-choice-blind in both wording and data.
5. Candidate packets may compare shown candidates, but may not pretend unresolved expressions are already visible columns.
6. Deduction may choose only from the shown eligible on-formula candidates, never from negatives.
7. Prompt-oriented markdown must never become the semantic source of truth.
8. Final CoT rendering must not depend on packet layouts or packet headings.
9. Compaction must not invent rows, binary strings, slice mappings, hypotheses, or stronger support than the validated upstream phase outputs provide.
10. All work is TDD-first.
11. Each phase starts by updating or adding the targeted tests before implementation code changes.
12. Preserve unrelated working behavior while changing the targeted contract for a phase.

## Target Architecture

At completion, the active architecture should have 5 clear layers.

1. Trace state layer.
   - Raw visible columns only.
   - `IN`, `OUT`, already materialized `Step_X`, and any visible diff columns.
   - No scoring, no packet markdown, no final CoT formatting.

2. Shared evidence registry layer.
   - Structured `PatternDefinition` records.
   - Structured `RelationEvidence` records.
   - Observation-phase and candidate-phase evidence views over the same underlying record shapes.
   - No packet markdown, no final CoT prose.

3. Selection layer.
   - Solver computes the full immediate on-formula frontier.
   - Observation output feeds solver-side reranking through structured claim overlap and machine-usable hypothesis tags.
   - Solver selects up to 3 shown eligible on-formula candidates.
   - Solver may add weaker negative padding candidates for contrast only.

4. Phase packet layer.
   - Observation packets are built from observation evidence views only.
   - Candidate packets are built from candidate evidence views only.
   - Deduction inputs are built from validated observation output, validated candidate output, eligible-candidate metadata, and compact structured comparison facts.
   - No packet renderer should recompute core evidence extraction.

5. Final CoT layer.
   - Deterministic outer frame plus validated semantic step outputs.
   - No copying of prompt packet structure.
   - No dependency on packet-only evidence serialization.

## Canonical Evidence Split

### Observation-Phase Input

Observation phase should receive only facts derived from the current visible truth table.

That includes:

1. visible trace table data,
2. observation `PatternDefinition` records comparing visible `IN` and materialized `Step_X` columns against `OUT`,
3. observation `RelationEvidence` records derived from visible diff columns such as `Diff_Step_A_OUT`,
4. deterministic row examples attached to those records.

Observation output claims and hypotheses should also be required to carry concrete row-level example backing. Pure prose-only claims are not part of the target contract.

Observation phase should not receive:

1. candidate operations,
2. solver-preselected candidate metadata,
3. operator definitions,
4. hidden scheduler conclusions.

### Candidate-Phase Input

Candidate phase should receive candidate-local evidence grouped under each shown candidate.

That includes:

1. the exact shown candidate label and expression,
2. candidate-local `PatternDefinition` records comparing that candidate to the visible trace,
3. candidate-local `RelationEvidence` records comparing that candidate against `OUT` and any allowed visible references,
4. references back to relevant observation evidence IDs when helpful,
5. operator definitions for the shown candidate.

Candidate phase may not use non-materialized expressions as operands.
Candidate phase should not know which shown eligible candidate, if any, the solver currently likes best.
Candidate phase should not receive formula-membership status, on-formula status, `eligible`, or `eligibility_id`.
Candidate phase should receive a single top-level `candidates` array, not separate candidate groups.

Deduction phase should receive a single top-level `candidates` array as well. Deduction-only legality metadata should appear there as `eligible: true|false` plus optional `eligibility_id`, but prompts must explicitly forbid using that legality metadata itself as evidence.

### Final CoT Input

Final CoT should consume validated semantic outputs, not raw evidence registries and not packet markdown.

That means:

1. validated observation synthesis,
2. validated candidate evaluations,
3. validated deduction selection,
4. validated compaction output,
5. deterministic chosen-expression metadata,
6. enough selection metadata to explain whether the chosen candidate was selected as the strongest current fit or as an exploratory probe.

## Target Observation Output Contract

The exact field naming can still be refined during implementation, but the target contract is structurally locked:

1. no top-level summary string,
2. no old prose buckets such as `current_trace_patterns`, `diff_patterns`, `cross_column_relationships`, and `row_exceptions`,
3. no single `current_operation_hypothesis`,
4. multiple structured `pattern_claims`,
5. multiple structured `operation_hypotheses`.

Field naming is now locked for examples and hypothesis IDs:

1. use `matched_examples`, not `support_examples`,
2. use `excluded_examples`, not `exclusion_examples`,
3. every operation hypothesis must include `hypothesis_id`,
4. use `evidence_refs`, not `evidence_patterns`, when a hypothesis points to supporting observation artifacts.

Recommended target shape:

```json
{
  "observations": {
    "pattern_claims": [
      {
        "claim_id": "C1",
        "pattern_refs": ["P1", "R2"],
        "matched_examples": [
          {
            "row": 0,
            "source_value": "00000110",
            "target_value": "00000000",
            "observed_bits": "00 -> 00"
          }
        ],
        "excluded_examples": [
          {
            "row": 4,
            "source_value": "10011110",
            "target_value": "00101101",
            "observed_bits": "10 -> 11"
          }
        ],
        "claim": "high input bits repeatedly reappear in middle output positions"
      }
    ],
    "operation_hypotheses": [
      {
        "hypothesis_id": "H1",
        "name": "right-shift-like behavior with zero fill",
        "family_tags": ["shift", "right", "zero_fill"],
        "parameter_guess": [2],
        "evidence_refs": ["P1", "R2", "C1"],
        "supported_rows": [0, 1, 5, 7, 8],
        "excluded_rows": [3, 4],
        "matched_examples": [
          {
            "row": 1,
            "input": "11111001",
            "output": "10111110",
            "claim": "high bits appear moved rightward into the middle"
          }
        ],
        "excluded_examples": [
          {
            "row": 4,
            "input": "10011110",
            "output": "00101101",
            "claim": "this row breaks a pure logical shift-right explanation"
          }
        ],
        "transformation_description": "Several rows support a rightward movement family, but some rows require additional mixing."
      }
    ]
  }
}
```

## Target Solver-Produced Pattern Definition Direction

The solver should provide structured patterns to the observation LLM as factual input.

That record family should be claim-free and should include row-level evidence directly.

Recommended target shape:

```json
{
  "pattern_id": "P1",
  "pattern_type": "same_position_slice_equality",
  "source_column": "IN",
  "target_column": "OUT",
  "source_bits": "b7..b6",
  "target_bits": "b3..b2",
  "supported_rows": [0, 1, 2, 3, 5, 6, 7, 8],
  "excluded_rows": [4],
  "matched_examples": [
    {
      "row": 0,
      "source_value": "00000110",
      "target_value": "00000000",
      "observed_bits": "00 -> 00"
    }
  ],
  "excluded_examples": [
    {
      "row": 4,
      "source_value": "10011110",
      "target_value": "00101101",
      "observed_bits": "10 -> 11"
    }
  ]
}
```

## Target Candidate And Deduction Contract Direction

Candidate-phase LLM input should use one top-level `candidates` array only, with no formula-membership or eligibility leakage.

Candidate-phase output should be structurally locked around:

```json
{
  "candidates": [
    {
      "label": "SHR_2",
      "expression": "SHR_2(IN)",
      "fit": "Matches several visible slice-preservation claims, but no exact row match is present.",
      "observation_refs": ["C1", "P1", "R1", "H1"],
      "candidate_refs": ["CP1", "CR1"],
      "matched_examples": [
        {
          "row": 1,
          "candidate_value": "00111110",
          "target_value": "10111110",
          "why_it_matches": "the middle six bits align exactly"
        }
      ],
      "excluded_examples": [
        {
          "row": 2,
          "candidate_value": "00010011",
          "target_value": "10010110",
          "why_it_fails": "the high bit and lower-middle positions diverge"
        }
      ],
      "limitations": "Rows 2 and 4 contradict a pure shift-right explanation."
    }
  ]
}
```

Deduction-phase input should also use one top-level `candidates` array. That array may add `eligible` and optional `eligibility_id`, but those fields are legality metadata only and are not evidence.

Deduction output should remain backed by explicit refs and explicit examples rather than numeric score breakdowns.

## Reference Attachment Rules

`observation_refs` should be attached deterministically, not by free-text intuition.

1. add a `P*` ref when candidate-local pattern evidence matches the same source-target bit movement captured by that observation pattern,
2. add an `R*` ref when candidate-local relation evidence overlaps the same row groups, near-row groups, or zero-block structure,
3. add a `C*` ref when the candidate's matched and excluded examples substantively support that observation claim,
4. add an `H*` ref when the candidate matches the hypothesis `family_tags`, `parameter_guess`, and cited evidence refs.

Candidate-local refs should use plain phase-local IDs such as `CP1` and `CR1`, not composite labels such as `ROTL_4:CP1`.

## Target Candidate Operand Invariant

This invariant should be introduced early and treated as non-negotiable.

1. Any shown candidate operation must be built only from currently visible source columns.
2. Visible source columns are `IN` plus already materialized `Step_X` columns.
3. Unresolved frontier expressions are not visible source columns.
4. This rule applies to unary, binary, and ternary candidates.
5. Positive frontier candidates may still be DAG-ready expressions, but every operand inside the shown expression must already resolve to a visible source column.
6. Off-formula negatives must obey the same operand rule.
7. `OUT` and `Diff_*` columns are visible analysis columns, not valid candidate operands.

Examples:

1. Allowed at `Step_A`:
   - `SHR_2(IN)`
   - `MAJ(IN, IN, IN)`
   - `XOR(IN, IN)`
2. Allowed at later steps when `Step_A` is materialized:
   - `ROTL_1(Step_A)`
   - `XOR(IN, Step_A)`
   - `MAJ(IN, Step_A, Step_B)`
3. Not allowed unless the inner expression has already been materialized as a visible source column:
   - `NOT_SHR_2(ROTL_4(IN))`
   - `XOR(SHL_1(IN), SHR_2(IN))` when neither operand is yet materialized as a visible `Step_X`

## Phase Order

1. `phase-01-visible-source-invariant-and-candidate-operands.md`
2. `phase-02-shared-evidence-registry-and-records.md`
3. `phase-03-observation-phase-contract-and-packets.md`
4. `phase-04-candidate-phase-contract-and-packets.md`
5. `phase-05-observation-informed-eligibility-and-deduction.md`
6. `phase-06-generator-validator-and-artifacts.md`
7. `phase-07-final-cot-boundary-and-cleanup.md`
8. `phase-08-compaction-model-and-grounded-markdown.md`

## Phase Execution Rule

Every phase follows the same workflow:

1. update or add the targeted tests first,
2. run the narrowest relevant pytest slice,
3. make the smallest implementation change that satisfies the new contract,
4. rerun the narrow slice, then the wider package slice,
5. update docs and examples only after runtime and tests agree.

## Required Test Commands

Use targeted pytest paths during each phase, then run the package slice from `references/tonghuikang`:

```sh
uv run --frozen python -m pytest procedural_reasoner/tests
uv run --frozen ruff format procedural_reasoner/*.py procedural_reasoner/tests/*.py
uv run --frozen ruff check procedural_reasoner/*.py procedural_reasoner/tests/*.py
```

Add narrower pytest targets per phase before the full run.

Do not use plain `uv run --frozen python -m pytest` as the package signal here; `pyproject.toml` currently sends default pytest discovery to `.claude`.

## Completion Gates

The refactor is only complete when all of the following are true:

1. Solver-produced evidence is normalized once before packet rendering.
2. Packet renderers do not recompute core evidence extraction.
3. Observation prompts are genuinely candidate-blind and do not leak preferred expressions.
4. Observation prompts do not include operator definitions.
5. Observation output is structured around claims and hypotheses rather than prose restatement buckets.
6. Candidate evidence is grouped per candidate and may reference observation evidence IDs.
7. Solver reranking can consume validated observation structure using both evidence overlap and machine-usable hypothesis tags.
8. Deduction may choose exactly one shown eligible on-formula candidate.
9. Candidate negatives never compose through unresolved frontier expressions.
10. Any shown candidate expression uses only visible source columns as operands.
11. Final CoT rendering remains decoupled from packet presentation.
12. Runtime artifacts under `.tmp` preserve enough semantic state, evidence, prompts, responses, shortlist inputs, and final eligibility decisions to debug both success and failure paths.
13. Compaction uses `nemotron-3-nano:30b-cloud` and produces explicit markdown grounded in validated observation, candidate, and deduction facts rather than a thin prose merge.
