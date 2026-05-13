# Phase 01: Tests, Contracts, And Active Surface Cleanup

## Goal

Align the active runtime, prompt, doc, and test surfaces on one coherent contract before deeper refactoring starts.

This phase is intentionally test-first and includes the light prompt work that is required to stop later phases from fighting stale active surfaces.

## Scope

1. Rewrite or add targeted tests first.
2. Rename ambiguous fields and fix spelling drift.
3. Move active operator definitions into the prompt surface.
4. Remove unsupported operators from active code, prompts, docs, and tests.
5. Preserve and document the current terminal-step LLM rule.
6. Lock the candidate contract that later phases will build on.
7. Inventory the step-name blast radius explicitly for later rollout.

## File Targets

1. `prompts.py`
2. `prompts/system_prompt.md`
3. `prompts/observations_prompt_template.md`
4. `prompts/candidates_prompt_template.md`
5. `prompts/deducation_prompt_template.md` to rename to `prompts/deduction_prompt_template.md`
6. New `prompts/operator_definitions.md`
7. `docs/operator_definitions.md`
8. `docs/step_prompt.md`
9. `docs/reasoner_system_prompt.md`
10. `expressions.py`
11. `formula.py`
12. `evaluator.py`
13. `bit_ops.py`
14. `bit_ops_tool.py`
15. `validator.py`
16. `generator_v2.py`
17. `tests/test_prompts.py`
18. `tests/test_operator_docs_contract.py`
19. `tests/test_expressions.py`
20. `tests/test_formula.py`
21. `tests/test_evaluator.py`
22. `tests/test_validator.py`
23. `tests/test_generator_v2.py`
24. `tests/test_renderer.py`
25. `tests/test_llm_renderer.py`
26. `tests/test_candidates.py`
27. `tests/test_evaluator_v2.py`
28. `tests/test_dag.py`

## Required Contract Changes

### 1. Rename `deducation` First

The spelling fix happens first so later search, patching, and test rewrites all target the final names.

Rename:

1. `build_deducation_prompt`
2. `DEDUCATION_PROMPT_TEMPLATE`
3. `prompts/deducation_prompt_template.md`

to the final `deduction` spelling across active runtime, prompts, docs, and tests.

### 2. Move Active Operator Definitions

`docs/operator_definitions.md` is an active runtime dependency today through `prompts.py`. That dependency should move into the prompt surface.

After this phase:

1. runtime prompt loading reads from `prompts/operator_definitions.md`,
2. `docs/operator_definitions.md` is no longer part of the active runtime path,
3. tests assert the new prompt-surface location.

### 3. Remove Unsupported Operators

Unsupported operators must stop existing anywhere in the active package surface.

That includes:

1. parser support,
2. expression support,
3. runtime lowering,
4. evaluator behavior,
5. bit-op helper docs,
6. operator docs,
7. tests,
8. prompt and system docs.

At minimum, this includes removing `REV`, `ZERO`, and `ONES` anywhere they are still treated as active supported operators.

### 4. Rename Observation Field

Rename:

1. `next_operation_hypothesis`

to:

1. `current_operation_hypothesis`

This change must be applied consistently across active runtime plus the minimal prompt/doc/test surfaces required to keep the package green in this phase.

Internal surfaces that must change now include:

1. schemas,
2. validators,
3. models,
4. tests,
5. prompt templates and active prompt docs that still name the old field,
6. any markdown compaction helpers that still mention the old field.

### 5. Lock The Candidate Contract

Later phases should not revisit the identity contract again.

New rule:

1. `candidate.label` stays the bare operator label.
2. `candidate.expression` is the exact visible source-qualified expression.
3. `chosen` is the exact visible source-qualified expression.
4. Candidate validation is against the shown `(label, expression)` pairs, not labels alone.

Examples:

1. `label="SHL_3"`, `expression="SHL_3(IN)"`
2. `label="SHL_3"`, `expression="SHL_3(Step_A)"`
3. `label="NOT_SHL_3"`, `expression="NOT_SHL_3(IN)"`

### 6. Preserve The Terminal-Step LLM Rule

The current rule stays intact:

1. later final calculation-only steps skip all LLM calls,
2. single-step formulas still perform one narrated reasoning step,
3. the refactor must not accidentally broaden or shrink that behavior.

### 7. Normalize Step Naming Target

The normalized naming target is still locked early, but full packet and final-CoT heading rollout happens in later phases after packet injection is removed.

1. Step label example: `Step_A`
2. Diff key example: `Diff_Step_A_OUT`
3. Post-`Z` behavior: `Step_AA`, `Step_AB`, ...

## Naming Blast Radius To Update In Later Phases

These files are known to still assert `Step A` / `Step B` style names today and must be explicitly handled in later implementation phases:

1. `tests/test_renderer.py`
2. `tests/test_llm_renderer.py`
3. `tests/test_candidates.py`
4. `tests/test_evaluator_v2.py`
5. `tests/test_dag.py`
6. `tests/test_evaluator.py`
7. `tests/test_operator_docs_contract.py`
8. `tests/test_prompts.py`
9. `tests/test_generator_v2.py`
10. `tests/test_validator.py`

## Implementation Tasks

1. Rewrite or add the targeted tests first for the rename, move, removal, and terminal-step behaviors in this phase.
2. Rename `build_deducation_prompt`, related constants, imports, docs, tests, and the template file to `deduction` spelling first.
3. Move operator definitions under `prompts/`, update loaders and tests, and remove the runtime dependency on `docs/operator_definitions.md`.
4. Remove `REV`, `ZERO`, `ONES`, and any other unsupported operators from active code, prompts, docs, and tests so they match the real runtime contract.
5. Replace all `next_operation_hypothesis` references with `current_operation_hypothesis` across the active runtime plus the minimal prompt/doc/test surfaces needed to keep the package green.
6. Lock the candidate contract around bare `label`, exact `expression`, and expression-based `chosen`.
7. Document and preserve the current terminal-step LLM rule without changing behavior.
8. Keep the full prompt wording and token-trimming pass for Phase 07.

## Tests To Add Or Rewrite

1. Active prompt loading uses `prompts/operator_definitions.md`.
2. `REV`, `ZERO`, and `ONES` are gone from active supported operator surfaces.
3. `current_operation_hypothesis` is the only accepted observation field name.
4. Candidate contract tests use bare labels, exact expressions, and expression-based `chosen` values.
5. Old `deducation` names are gone from the active import surface.
6. One-step formulas still run the LLM, and later final calculation-only steps do not.

## Exit Criteria

1. No active file uses `deducation` spelling.
2. The active prompt dependency no longer reads `docs/operator_definitions.md`.
3. No active code, prompt, doc, or test surface still treats unsupported operators as supported.
4. `current_operation_hypothesis` is the active observation-field contract.
5. The bare-label plus exact-expression candidate contract is locked and tested.
6. The terminal-step LLM rule is documented and tested.
