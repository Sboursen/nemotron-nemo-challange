# Procedural Formula-Blind Trace Implementation Strategy

## Purpose

This document is an execution guide for implementing the standalone procedural solver under `procedural_cot_reasoner/`.

Use this file to guide a capable coding agent through a one-shot implementation attempt without losing the frozen architecture and contract boundaries.

Document roles:

1. `companion_spec.md` is the source of truth for public and publicly observable contracts.
2. `architecture.md` is the source of truth for internal boundaries, private policy owners, and BDD-style testing principles.
3. `research.md` is the source of truth for rationale, reuse seams, and old-vs-new comparison notes.
4. this file is the source of truth for implementation sequencing, blocker awareness, test focus, and one-shot execution strategy.

## What Success Looks Like

The first serious implementation pass should be considered successful only if all of the following are true:

1. the new package can produce deterministic `ObservationOutput`, `CandidateOutput`, `DeductionOutput`, grounding output, and optional rewrite output for at least minimal `Step_1` and `Step_2+` scenarios,
2. public DTOs conform to `companion_spec.md`,
3. phase blindness and ownership boundaries match `architecture.md`,
4. every shown candidate traces back to public `candidate_seeds`,
5. rewrite remains implemented but optional,
6. the package does not depend on runtime imports from `references/tonghuikang/procedural_reasoner/`,
7. tests cover both contract validation and representative phase-boundary behavior.

## Non-Goals For The First Pass

1. perfect detector threshold tuning,
2. exhaustive problem coverage,
3. performance optimization,
4. broad hidden scoring systems,
5. polished final prose before grounding and rewrite are correct.

## One-Shot Operating Model

The desired mode is a one-shot implementation attempt, but it should not be treated as one undifferentiated coding burst.

Use this rule:

1. implement in one branch or one execution wave,
2. validate in strict internal phases,
3. do not move to the next phase until the previous phase has working acceptance checks,
4. if a later phase is blocked, keep the earlier phase correct and honest rather than faking a complete pipeline.

The right interpretation of one-shot is:

1. one coherent delivery,
2. phased internal build order,
3. zero cheating on the public contract.

## Critical Things To Be Aware Of

1. Public vs private is the most important architectural boundary.
Public outputs should read like human pattern detection, comparison, and proof structure. Private logic may use scores, hidden probes, compact analysis, and comparators, but those must not become a second public evidence system.

2. Seed planning is the only owner of final public `candidate_seeds`.
Observation analysis may propose mechanism stories, but only seed planning may finalize `hypothesis_derived` and `coverage` seeds.

3. Candidate planning and candidate evaluation are different stages.
Candidate planning canonicalizes and merges already-emitted seeds into a shown set. Candidate evaluation scores and attaches lineage to that shown set. Do not collapse those responsibilities into one monolithic module.

4. Deduction is the first role-aware phase.
Observation and candidate evaluation must stay blind to materialization-role concepts. Internal deduction roles such as `mandatory_coverage`, `exploratory_materialize`, and `rejected` must stay private.

5. Rewrite is optional but implemented.
Rewrite is a downstream adapter over grounded summaries. It must never be a hidden correctness dependency for earlier phases.

6. Explanatory strings are output-only.
Fields such as `claim_summary`, `search_hint`, `transformation_note`, `symbolic_relation`, `fit_explanation`, and `materialization_value` must never drive control flow.

7. The v1 step rule set must have a single owner.
Step legality belongs in one internal `StepRuleSet` implementation. Do not duplicate legality checks across many modules with slightly different logic.

8. Coverage seeds must stay honest.
If the solver cannot translate hidden evidence into public mechanism facts, it must emit a `coverage` seed rather than fake `P*`, `C*`, or `H*` support.

9. Determinism is part of correctness.
Stable IDs, stable shown order, stable ref ordering, stable example selection, and stable ambiguity tie-breaks are part of the design, not polish.

10. Copy-not-import is a real constraint.
Useful old solver code should be copied into the new package and evolved there. The final runtime should not depend on the old package as an import source.

## Most Likely Blockers

### 1. Old solver coupling leaks into the new package

Why it is likely:

1. `step_state.py` imports `VisibleCandidate` from `candidates.py`,
2. `prompts.py` eagerly loads prompt assets from a sibling `prompts/` directory,
3. `prompts.py` also lazy-imports `renderer.py`,
4. `renderer.py` imports candidate-layer types,
5. `generator_v2.py` ties behavior to `client is not None` and `client is None` branches.

Mitigation:

1. copy only low-level or boundary-safe code first,
2. fork `validator.py`, `formula.py`, and `expressions.py` before touching prompt or rendering seams,
3. treat `step_state.py`, `prompts.py`, `renderer.py`, and `cot_renderer.py` as partial-seam sources rather than safe first copies,
4. do not copy `generator_v2.py` structure into the new runtime.

### 2. Old DTO assumptions sneak back in

Why it is likely:

1. the old runtime uses `ObservationPhaseInput`, `CandidatePhaseInput`, `CandidateResponse`, and exact eligible-set deduction semantics,
2. the new runtime has materially different public schemas,
3. the old scheduler owned shown candidates before observation.

Mitigation:

1. implement new validators first,
2. treat old DTO names as historical references only,
3. reject any implementation that preserves old public contract shape for convenience.

### 3. Coverage-only and low-signal steps are mishandled

Why it is likely:

1. the design intentionally allows `coverage` seeds with weak or empty public lineage,
2. naive implementations will try to fabricate claims or hypotheses to avoid sparse outputs,
3. these cases often appear only after end-to-end testing.

Mitigation:

1. add explicit coverage-only fixtures early,
2. make coverage fallback a first-class test scenario,
3. prefer honest sparse public output over invented support.

### 4. Candidate attachment creates fake public support

Why it is likely:

1. the old helper logic attached observation refs candidate-first,
2. the new policy is seed-first with bounded augmentation,
3. local `CP*` and `CR*` evidence is tempting to over-promote.

Mitigation:

1. implement `AttachmentPolicy` as reusable comparators,
2. test `coverage` seeds where `observation_refs` must remain empty,
3. assert that `candidate_refs` alone never justify new public `C*` or `H*` attachment.

### 5. Step legality and canonicalization drift across modules

Why it is likely:

1. unary vs composition rules affect seeds, candidates, validators, and evaluation,
2. `ROTR` normalization and commutative operand ordering are easy to apply inconsistently.

Mitigation:

1. centralize legality and canonicalization in shared core modules,
2. call that logic from validators, candidate planning, and tests,
3. add dedicated tests for `ROTR_k -> ROTL_{8-k}` normalization and commutative ordering.

### 6. Private heuristic duplication causes inconsistent behavior

Why it is likely:

1. row overlap,
2. support core,
3. mechanism equivalence,
4. ambiguity dominance,
5. visible-trace value.

These concepts are easy to reimplement ad hoc in several places.

Mitigation:

1. implement `SupportProfile`, `MechanismSignature`, `VisibleTraceValue`, and `AmbiguitySlot` as shared private comparison objects,
2. make `AttachmentPolicy` and `MaterializationPolicy` explicit owners,
3. do not hide comparator logic inside large phase functions.

### 7. Rewrite accidentally becomes a hidden dependency again

Why it is likely:

1. the old runtime tied rewrite to client presence,
2. polished outputs can make grounded outputs look secondary,
3. one-shot efforts often postpone grounding quality and rely on rewrite to cover gaps.

Mitigation:

1. test rewrite-disabled mode from the beginning,
2. ensure grounded summaries are complete enough to stand alone,
3. make rewrite consume grounded summaries only.

### 8. End-to-end determinism is missed until late

Why it is likely:

1. many rules include stable ordering,
2. ambiguity tie-breaks and example selection can drift,
3. seed merging can silently reorder shown candidates.

Mitigation:

1. add determinism tests for repeated runs,
2. assert exact shown-order preservation,
3. use stable ordering rules in every planner and comparator.

## Recommended Package Layout

Use a layout that matches the frozen stage boundaries rather than the old orchestrator.

Recommended v1 structure under `references/tonghuikang/procedural_cot_reasoner/`:

1. `core/`
Contains `formula.py`, `expressions.py`, `bit_ops.py`, `evaluator.py`, `dag.py`, and `step_rules.py`.

2. `contracts/`
Contains id helpers, public schema definitions, and validators.

3. `observation/`
Contains unary grouping, `Step_2+` public detector generation, grouped claim/hypothesis construction, and example selection helpers.

4. `seeds/`
Contains `CoverageRequirement`, probe translation logic, and seed planning.

5. `candidates/`
Contains candidate planning, seed merging, canonical shown-order assignment, candidate-local evaluation, and attachment helpers.

6. `deduction/`
Contains ambiguity-slot logic, dominance comparison, visible-trace value comparison, materialization planning, and public deduction building.

7. `grounding/`
Contains grounded step/problem summary builders.

8. `rewrite/`
Contains rewrite adapter logic and prompt-facing rewrite scaffolding only.

9. `tests/`
Contains contract, scenario, regression, and end-to-end acceptance tests.

10. `artifacts/`
Optional in v1. Add only if useful for persisted debugging outputs.

## Recommended Copy And Fork Order

The safest copy sequence is not the same as the final architecture sequence.

Start here:

1. fork `validator.py` structure,
2. copy and adapt `formula.py`,
3. copy and adapt `expressions.py`,
4. copy `bit_ops.py` and `evaluator.py` only after legality and expression tests pass.

Treat these as later seams:

1. `pattern_engine.py` for unary pruning ideas,
2. `step_state.py` for identity helpers after removing `VisibleCandidate` coupling,
3. `prompts.py` only for rewrite scaffolding and only together with its prompt assets if needed,
4. `renderer.py` only for selective prompt-projection helpers,
5. `cot_renderer.py` only after grounded summary DTOs exist.

Do not use these as the architectural backbone:

1. `generator_v2.py`,
2. `candidates.py`,
3. old eligible/contrast deduction flow,
4. old no-client fallback behavior.

## Phased Implementation Strategy

### Phase 0: Package Skeleton And Validation Nucleus

Deliverables:

1. package directories,
2. `core.step_rules`, `core.formula`, `core.expressions`,
3. `contracts.validator`,
4. tests for ids, schema shape, step legality, and normalization.

Acceptance gate:

1. minimal valid and invalid observation/candidate/deduction payloads can be validated,
2. `Step_1` unary legality and `Step_2+` composition legality are enforced centrally,
3. no runtime imports from the old solver are needed.

### Phase 1: Observation Analyzer And Seed Planner

Deliverables:

1. unary grouping for `Step_1`,
2. six public `Step_2+` detector families,
3. grouped `pattern_claim` and `operation_hypothesis` construction,
4. `CoverageRequirement`,
5. seed planning for `hypothesis_derived` and `coverage` seeds,
6. deterministic example selection for observation.

Acceptance gate:

1. minimal `Step_1` and `Step_2+` observation outputs match the public schema,
2. seed planning finalizes exhaustive public seeds,
3. coverage-only fallback is possible without fake support,
4. observation remains candidate-blind.

### Phase 2: Candidate Planner

Deliverables:

1. shown candidate identity and order,
2. seed merging and canonicalization,
3. deterministic `candidate_id` and `label` assignment,
4. lineage preservation from one or more seeds into one shown candidate.

Acceptance gate:

1. all shown candidates descend from final public seeds,
2. no new public seeds are added,
3. canonicalization is stable and repeatable,
4. repeated runs preserve shown order exactly.

### Phase 3: Candidate Evaluator

Deliverables:

1. candidate-local evidence ingestion,
2. seed-first attachment policy,
3. private `SupportProfile` and `MechanismSignature`,
4. public candidate outputs with row sets, examples, and short explanations.

Acceptance gate:

1. candidate phase stays role-blind,
2. `coverage` seeds may end with empty `observation_refs`,
3. public lineage never depends on local refs alone,
4. candidate order and identity are preserved exactly.

### Phase 4: Deduction Planner

Deliverables:

1. private `VisibleTraceValue`, `AmbiguitySlot`, and dominance comparison,
2. per-candidate decisions,
3. materialization groups,
4. public symbolic justification.

Acceptance gate:

1. deduction is the first role-aware phase,
2. every shown candidate is partitioned exactly once into materialized or rejected,
3. ambiguity cap and dominance rules behave deterministically,
4. public deduction stays formula-blind.

### Phase 5: Grounding And Rewrite Adapter

Deliverables:

1. grounded step summaries,
2. grounded problem summaries,
3. optional rewrite adapter,
4. rewrite toggle behavior.

Acceptance gate:

1. grounded output is useful without rewrite,
2. rewrite changes narrative only,
3. rewrite-disabled mode returns complete grounded output,
4. rewrite-enabled mode fails or skips only under explicit caller-controlled policy when client support is missing.

### Phase 6: Hardening And One-Shot Acceptance

Deliverables:

1. deterministic regression tests,
2. representative end-to-end fixtures,
3. copy-not-import audit,
4. formatting, lint, and type checks.

Acceptance gate:

1. all phase suites pass,
2. end-to-end smoke tests pass for both rewrite-disabled and rewrite-enabled pathways,
3. no unresolved contract mismatches remain,
4. no old-runtime import coupling remains in the new runtime package.

## Testing Strategy

### Core rule

Test mostly at public phase boundaries and shared private comparators.

Do not overfit tests to:

1. helper names,
2. private DTO field names beyond the explicitly owned comparator objects,
3. exact score values unless the score itself is a frozen policy input.

### 1. Contract tests

Target:

1. id namespaces,
2. field presence,
3. allowed ref namespaces,
4. step legality,
5. cross-schema invariants,
6. explanatory-string non-control-flow guarantees where enforceable.

Primary value:

1. catches schema drift immediately,
2. keeps old DTO assumptions from leaking in.

### 2. Shared-core tests

Target:

1. formula parsing,
2. expression normalization,
3. commutative canonicalization,
4. `ROTR_k -> ROTL_{8-k}` normalization,
5. `StepRuleSet` legality.

Primary value:

1. prevents one bug from reappearing in validators, planning, and evaluation.

### 3. Observation and seed tests

Required scenarios:

1. unary shift/rotation ambiguity becomes one claim with multiple hypotheses,
2. `Step_2+` XOR-like visible mechanism emits follow and invert public patterns and groups correctly,
3. coverage-only fallback emits honest `coverage` seeds without invented support,
4. private probe translation success and failure cases preserve the non-leakage rule.

### 4. Candidate planning and evaluation tests

Required scenarios:

1. multiple seeds descend to the same candidate and merge cleanly,
2. seed-first attachment preserves anchor claims,
3. `coverage` seeds keep `seed_refs` while allowing empty `observation_refs`,
4. shown order and candidate identity remain stable,
5. bounded augmentation adds only already-public same-step lineage.

### 5. Deduction tests

Required scenarios:

1. one strongest candidate and one dominated alternative,
2. two non-dominated ambiguity candidates,
3. redundant candidate with no distinct visible-trace value,
4. contradiction-heavy candidate rejected as `row_failures`,
5. group construction order and membership remain deterministic.

### 6. End-to-end tests

Required scenarios:

1. minimal `Step_1` unary path,
2. minimal `Step_2+` interaction path,
3. rewrite disabled,
4. rewrite enabled with grounded summaries as the only rewrite input,
5. repeated-run determinism.

### 7. Regression traps that deserve explicit tests

1. observation accidentally looking at shown candidates,
2. candidate evaluation accidentally seeing role labels,
3. candidate planning inventing new seeds,
4. public observation mentioning exact hidden candidate expressions,
5. rewrite reading private fit data,
6. multiple modules independently reimplementing ambiguity comparison.

## One-Shot Guidance For Another Coding Agent

If another capable agent is asked to do a one-shot build, it should follow this execution order exactly:

1. read `companion_spec.md`, then `architecture.md`, then this file,
2. implement validators and step legality before any phase engine,
3. implement observation plus seed finalization before candidate planning,
4. implement candidate planning before candidate evaluation,
5. implement candidate evaluation before deduction,
6. implement grounding before rewrite,
7. only after all of the above pass local acceptance checks should it attempt a full end-to-end run.

The agent should prefer these simplifications in the first pass:

1. narrow but honest heuristics,
2. deterministic defaults over ambitious ranking,
3. explicit `coverage` fallback over speculative public support,
4. small scenario fixtures over broad dataset-first debugging.

The agent should avoid these anti-patterns:

1. importing old runtime modules directly,
2. copying old DTO contracts unchanged,
3. collapsing candidate planning into candidate evaluation,
4. using rewrite to cover missing grounded structure,
5. making explanatory strings machine-readable control signals,
6. letting hidden local scores become public explanation content.

## Recommended Verification Commands

Once the package exists, the one-shot implementation should at minimum run:

1. `uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests -q`
2. `uv run --frozen ruff format references/tonghuikang/procedural_cot_reasoner`
3. `uv run --frozen ruff check references/tonghuikang/procedural_cot_reasoner`
4. `uv run --frozen mypy references/tonghuikang/procedural_cot_reasoner`

If an end-to-end runner is added, it should also run both:

1. rewrite disabled,
2. rewrite enabled.

## Final Recommendation

The plan state is strong enough for real implementation now.

The right strategy is:

1. treat the public contract as frozen,
2. treat private policies as implementable but empirically tunable,
3. enforce phase boundaries aggressively,
4. build in phases even during a one-shot attempt,
5. prefer honest narrow correctness over broad speculative cleverness.

If the one-shot effort fails anywhere, the preferred failure mode is a partially complete but contract-correct solver slice, not a fully connected pipeline that violates public lineage or blindness rules.
