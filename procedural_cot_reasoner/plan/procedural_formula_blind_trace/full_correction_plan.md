# Full Correction Plan

## Purpose

This document defines the next implementation pass required to bring `references/tonghuikang/procedural_cot_reasoner/` back into exact alignment with the frozen plan for the procedural formula-blind trace solver.

This is a correction plan, not a speculative redesign. The goal is to recover the already-agreed architecture with strict layer separation, deterministic behavior, honest public artifacts, and a rewrite stage that is useful but not structurally required for correctness.

## Source Of Truth Order

Use documents in this order when there is any conflict:

1. `companion_spec.md`
2. `architecture.md`
3. `implementation_strategy.md`
4. `research.md`
5. this file

The implementation report at `claude_oneshot_implementation_report.md` is historical context only. It is not normative. Any place where it justifies a shortcut, omission, or reinterpretation that conflicts with the frozen plan must be treated as implementation drift, not as a plan amendment.

## Reverified Drift Summary

The earlier static review already confirmed major runtime drift in observation payloads, seed ownership, canonicalization, candidate attachment, candidate evaluator explanations, deduction policy, rewrite toggle semantics, determinism, and tests.

This re-verification added or strengthened the following findings.

### Newly confirmed runtime and doc drift

1. `README.md` is stale and internally inconsistent.
   - It uses the wrong package name: `procedural_formula_blind_reasoner` instead of `procedural_cot_reasoner`.
   - It still claims that no runtime modules have been copied into the package.

2. Rewrite drift is broader than the first review captured.
   - The plan still wants Nemotron rewrite as a real downstream stage.
   - The old live runtime still defaults to `gemma4:31b-cloud`.
   - The new package has no real rewrite-client integration yet and currently always falls back to deterministic text rendering.

3. Rewrite output drift is real at the format level too.
   - The old rewrite prompt expects JSON output.
   - The correction target should be final CoT markdown, not an intermediate JSON rewrite response.
   - Rewrite should transform grounded JSON input into final markdown output directly.

4. Artifact-root drift is confirmed.
   - The old active generator writes under `references/tonghuikang/procedural_reasoner/.tmp/...`.
   - The new package currently has no dedicated artifact writer.
   - When a procedural-cot runtime/artifact layer exists, it must write under the new package, never the old package.

5. The one-shot implementation report contains multiple explicit decisions that conflict with the frozen plan.
   - rejecting commutative canonicalization,
   - omitting `distinct_intermediate`,
   - converting ambiguity-cap-per-slot into a global per-step cap,
   - treating silent rewrite fallback as acceptable,
   - treating empty example lists as an acceptable v1 endpoint.

### Plan-level contract holes that must be corrected or clarified

These are not implementation bugs alone. They are documentation inconsistencies that should be resolved explicitly during the correction pass.

1. Public `P*` / `R*` evidence is frozen as part of public observation output, but `ObservationOutput` has no field that can actually carry those records.

2. Public `CP*` / `CR*` candidate-local refs are allowed by the companion spec, but there is no corresponding frozen public record shape for them.

3. Historical research notes describe the old rewrite stage as consuming grounded JSON and returning rewrite JSON. That is valid as a description of the old solver, but it must not be mistaken for the correction target of the new solver.

## Non-Negotiable Recovery Rules

1. Observation remains candidate-blind.
2. Seed planning is the only owner of final public `candidate_seeds`.
3. Candidate planning consumes only finalized public seeds from `ObservationOutput`, never private or pre-finalization observation seed drafts.
4. Candidate planning and candidate evaluation stay separate.
5. Candidate evaluation stays role-blind.
6. Deduction is the first role-aware phase.
7. Grounding consumes only public outputs.
8. Rewrite consumes grounded summaries only and never changes any earlier decision.
9. Public outputs must stay formula-blind where the frozen plan requires formula blindness.
10. Tests must target public behavior and stable comparator behavior, not helper names or incidental implementation details.

## Correction Objectives

The correction pass must leave the package in a state where:

1. all public contracts are representable and validated,
2. every phase boundary matches the architecture,
3. normalization and canonicalization are shared and enforced centrally,
4. rewrite is aligned to the new architecture rather than inherited from the old solver,
5. runtime docs, prompt docs, and artifact paths all describe the same real behavior,
6. the package can be verified from `references/tonghuikang/` with deterministic tests.

## Handoff Completeness

This document is intended to be sufficient for a fresh build agent without access to prior review context.

To make that true, the rest of this file treats any still-open implementation choice as a liability and resolves it unless the frozen source docs already resolve it.

If a build agent finds a conflict between:

1. current code,
2. the implementation report,
3. old runtime behavior,

it must prefer the frozen source-of-truth order defined above and follow the explicit decisions in this file.

## Explicit Package Decisions

These decisions are now part of the correction target so a new build agent does not need to infer them.

### Package naming

1. The active package name is `procedural_cot_reasoner`.
2. The README and any new docs must use that exact name.
3. No new docs should introduce `procedural_formula_blind_reasoner` as an active package name.

### Public evidence direction

1. Keep `P*` and `R*` as public observation evidence.
2. Keep `CP*` and `CR*` as public candidate-local evidence.
3. Every public ref namespace that can appear in a public DTO must have a real emitted record shape in the schema layer.

### Rewrite direction

1. The new package rewrite target is final markdown CoT, not rewrite JSON.
2. The old rewrite JSON contract is legacy reference only.
3. Rewrite should be Nemotron-oriented through Ollama-compatible client plumbing.
4. The rewrite prompt must be rebuilt for the new grounded DTOs rather than copied from the old solver.

### Artifact direction

1. The new package must never write runtime artifacts under `procedural_reasoner/.tmp`.
2. Any new artifact-writing runtime for this package must write under `procedural_cot_reasoner/.tmp/`.

## File-Level Change Map

This section removes ambiguity about where each correction belongs.

### Must update existing files

1. `contracts/schemas.py`
2. `contracts/validator.py`
3. `contracts/ids.py`
4. `core/expressions.py`
5. `core/formula.py`
6. `core/step_rules.py`
7. `observation/analyzer.py`
8. `observation/unary_grouping.py`
9. `observation/detectors.py`
10. `observation/claim_builder.py`
11. `observation/example_selection.py`
12. `seeds/planner.py`
13. `seeds/coverage.py`
14. `candidates/planner.py`
15. `candidates/attachment.py`
16. `candidates/evaluator.py`
17. `deduction/planner.py`
18. `deduction/ambiguity.py`
19. `deduction/trace_value.py`
20. `grounding/builder.py`
21. `rewrite/adapter.py`
22. `pipeline.py`
23. `tests/test_contracts.py`
24. `tests/test_step_rules.py`
25. `tests/test_e2e.py`
26. `README.md`

### Expected new files

Unless a better existing file seam is discovered, the correction pass should add these files rather than overloading unrelated modules:

1. `observation/analysis.py`
   - private observation-analysis DTOs
2. `candidates/plan.py`
   - private candidate-plan DTOs if they do not fit cleanly in `candidates/planner.py`
3. `candidates/local_evidence.py`
   - public `CP*` / `CR*` record builders if candidate-local records remain public
4. `rewrite/prompts.py`
   - prompt builder for grounded-summary-to-markdown rewrite
5. `rewrite/client.py`
   - thin rewrite client interface or adapter layer if that helps isolate provider details
6. `tests/test_observation.py`
7. `tests/test_candidates.py`
8. `tests/test_deduction.py`
9. `tests/test_rewrite.py`
10. `tests/test_docs.py`

These filenames are recommended because they align to the architecture and reduce the chance that the build agent hides boundary corrections inside broad existing files.

## Required DTO And Schema Changes

This is the minimum contract work needed so the public contracts are self-representable.

### Observation schema

`ObservationOutput` must be extended to include explicit public evidence payloads.

Required fields to add:

1. `detector_records: list[DetectorRecord]`
2. `relation_records: list[RelationRecord]`

Required new DTO:

1. `RelationRecord`
   - public `R*` record shape
   - must include at least:
     1. `relation_id`
     2. relation kind/type field
     3. `source_column_ids`
     4. `target_column_id`
     5. `supported_rows`
     6. `excluded_rows`
     7. matched and excluded examples
     8. human-readable relation text
     9. any minimal sharpening metadata required by the frozen plan

Do not leave `R*` as a namespace with no emitted payload.

### Candidate schema

If `CP*` / `CR*` stay in the public contract, `CandidateOutput` must carry their emitted payloads explicitly.

Preferred shape:

1. add `candidate_pattern_records: list[CandidatePatternRecord]`
2. add `candidate_relation_records: list[CandidateRelationRecord]`

Required properties:

1. ids must match `CP*` and `CR*`
2. records must be same-step candidate-local evidence only
3. records must be deterministic and must not duplicate public observation evidence

### Grounding schema

Only enrich grounding DTOs if the existing fields are insufficient for rewrite to produce final markdown without invention.

Do not add private-fit or private-policy fields to grounded DTOs.

## Required Private DTO Boundaries

The build agent should introduce explicit private DTOs where the architecture requires them.

### Observation private DTO

Create `ObservationAnalysis` to hold at least:

1. grouped `P*` records
2. grouped `R*` records
3. grouped claim candidates
4. grouped hypothesis candidates
5. any private grouping metadata needed by seed planning

It must not expose final public seeds.

### Seed private DTO

Create `SeedPlan` if needed to separate:

1. hypothesis-derived public seeds
2. coverage public seeds
3. any private translation/probe metadata

The final `ObservationOutput` should be assembled only after seed planning is complete.

### Candidate private DTO

Create `CandidatePlan` to hold at least:

1. stable shown candidate identity
2. canonical expression
3. merged seed lineage
4. shown order

It must not contain public evaluation strings.

### Candidate evaluator private DTO

Create `CandidateFitAssessment` to hold at least:

1. fit classification
2. visible-trace-related local comparison data
3. candidate-local evidence selection data
4. any private support-profile structures

These records feed deduction but do not leak directly into grounding or rewrite.

### Deduction private DTO

Create `MaterializationPlan` if needed so the deduction layer can separate:

1. private ambiguity-slot resolution,
2. private dominance decisions,
3. public `DeductionOutput` emission.

## Exact Behavioral Rules To Preserve

These rules are easy for a build agent to accidentally weaken during refactoring, so they are spelled out explicitly.

### Observation

1. Observation may read visible columns, raw unary evidence, raw relation evidence, and step context only.
2. Observation may not read shown candidates, candidate fit state, or deduction state.
3. Observation examples must be populated through deterministic selection, not left empty as a permanent endpoint.

### Seed planning

1. Candidate layers must never consume pre-finalization observation seeds.
2. `coverage` seeds are honest fallback seeds and may have empty `observation_refs`.
3. `hypothesis_derived` seeds must descend from public observation artifacts only.

### Candidate planning

1. Candidate planning may merge by canonicalized expression only.
2. Candidate planning may not merge or split candidates using fit outcomes.
3. Candidate labels should remain generic stable display labels unless the frozen contract explicitly requires otherwise.

### Candidate evaluation

1. Candidate evaluation may attach public observation lineage only through allowed seed-first rules.
2. Candidate evaluation may generate candidate-local evidence only as candidate-local evidence.
3. Candidate evaluation may not emit role-aware explanations.

### Deduction

1. Deduction is the first phase allowed to reason about materialization role.
2. Deduction may use candidate-local evidence, but not to fabricate public observation support.
3. Every shown candidate must end exactly once as materialized or rejected.

### Rewrite

1. Rewrite may polish and teach.
2. Rewrite may not solve, infer, or repair missing facts.
3. Rewrite must preserve ids, ordering, grounded ambiguity, and final answer exactly.

## Concrete Implementation Sequence Per File

This section gives a fresh build agent a direct order of attack.

### Step A: contracts and shared core first

1. patch docs/README,
2. patch `contracts/schemas.py`,
3. patch `contracts/ids.py` only if new namespace helpers are needed,
4. patch `core/expressions.py`, `core/formula.py`, and `core/step_rules.py`,
5. patch `contracts/validator.py`,
6. update `tests/test_contracts.py` and `tests/test_step_rules.py` before touching phase engines.

Do not start large observation or deduction refactors before the contract layer is stable.

### Step B: observation and seed split

1. introduce private observation-analysis DTOs,
2. refactor `observation/analyzer.py` to emit private analysis,
3. move final public seed creation to `seeds/planner.py`,
4. reassemble public `ObservationOutput` only after seed planning,
5. add/expand `tests/test_observation.py`.

### Step C: candidate-plan split

1. introduce private candidate-plan DTOs,
2. make `candidates/planner.py` produce only `CandidatePlan`,
3. move public candidate DTO emission to evaluation,
4. add/expand `tests/test_candidates.py` for planning behavior first.

### Step D: candidate evaluation and local evidence

1. implement strict attachment rules,
2. implement candidate-local evidence records if retained,
3. emit public `CandidateOutput`,
4. emit private `CandidateFitAssessment`,
5. extend candidate tests to cover evaluation behavior.

### Step E: deduction refactor

1. update visible-trace comparator,
2. restore `distinct_intermediate`,
3. restore slot-based ambiguity policy,
4. emit deterministic materialization groups and symbolic justification,
5. add/expand `tests/test_deduction.py`.

### Step F: grounding and rewrite

1. audit whether current grounded DTOs are rewrite-sufficient,
2. enrich them only if required,
3. build new rewrite prompt scaffolding under `rewrite/`,
4. rebuild `rewrite/adapter.py`,
5. add/expand `tests/test_rewrite.py` and `tests/test_docs.py`.

### Step G: pipeline and end-to-end sweep

1. patch `pipeline.py` so it wires the restored boundaries correctly,
2. update `tests/test_e2e.py`,
3. run the full verification set from `references/tonghuikang/`.

## Decisions A Fresh Build Agent Must Not Reopen

To avoid another drift pass, the following questions are already decided:

1. Do not keep silent rewrite fallback as the default behavior.
2. Do not keep observation-created seeds consumable directly by the candidate layer.
3. Do not keep whitespace-only canonicalization.
4. Do not keep rewrite JSON as the new rewrite output target.
5. Do not keep old-package artifact roots.
6. Do not treat empty example arrays as acceptable final behavior.
7. Do not reinterpret ambiguity cap per slot as a global step cap.
8. Do not omit `distinct_intermediate`.
9. Do not let `P*`, `R*`, `CP*`, or `CR*` remain ref-only namespaces without payload DTOs if they stay in the contract.

## Phase 0: Documentation And Contract Clarification

This phase happens before major runtime edits. It exists to prevent implementation work from racing ahead of unresolved contract drift.

### 0.1 Update active package docs

Update `references/tonghuikang/procedural_cot_reasoner/README.md` so it states:

1. the correct package name,
2. current package purpose,
3. current runtime status,
4. rewrite status,
5. artifact-root policy for the new package,
6. verification commands that should be run from `references/tonghuikang/`.

### 0.2 Freeze rewrite target state in docs

The new docs must say clearly:

1. grounded summaries remain structured JSON-like records,
2. rewrite input is the grounded problem summary,
3. rewrite output for the new package is final CoT markdown,
4. rewrite is intended to run through Nemotron via Ollama-compatible client plumbing,
5. rewrite may be disabled explicitly,
6. rewrite-enabled-without-client must fail clearly or skip only under explicit caller-controlled policy.

Historical mentions of old rewrite JSON output should remain only as legacy-reference notes, never as active target behavior.

### 0.3 Resolve the public evidence contract holes

Before or alongside code, patch the source docs so the public schemas are self-consistent.

Required clarifications:

1. `ObservationOutput` must have explicit public fields for the emitted `P*` and `R*` records.
2. Candidate-local `CP*` / `CR*` refs must either:
   - gain explicit public record DTOs and container fields in `CandidateOutput`, or
   - be removed from the frozen public contract if they are not actually needed.

Preferred direction:

1. keep `P*` / `R*` as first-class public observation evidence,
2. keep `CP*` / `CR*` as first-class public candidate-local evidence,
3. make each namespace correspond to a concrete emitted record shape.

### 0.4 Mark the implementation report as non-authoritative

Do not delete `claude_oneshot_implementation_report.md`. Keep it as a historical report, but make sure the active docs and README do not let it read like a substitute source of truth.

## Phase 1: Shared Core And Validation Recovery

This phase restores the shared invariants that every later phase depends on.

### 1.1 Expression parsing and legality

Fix `core/expressions.py` and related validators so that:

1. fused unary families like `NOT_SHL_k`, `NOT_SHR_k`, and `NOT_ROTL_k` are parseable,
2. `ROTR_k` is normalized to `ROTL_{8-k}` in one shared path,
3. expression parsing and normalization do not fork across modules,
4. `validate_expression_for_step()` is actually enforced for seed expressions and candidate expressions where appropriate.

### 1.2 Canonicalization

Implement one shared canonicalization policy used everywhere public identities depend on expressions.

Required behavior:

1. canonicalize operand order for `XOR`, `AND`, `OR`, and `MAJ`,
2. preserve operand order for `CHOICE`,
3. normalize `ROTR_k` to `ROTL_{8-k}` before identity assignment,
4. preserve deterministic formatting of whitespace and commas,
5. prevent separate modules from reimplementing partial canonicalization.

### 1.3 Validator hardening

`contracts/validator.py` must enforce:

1. expression/operator consistency,
2. step-legal outer operator,
3. same-step existence of all attached observation refs,
4. same-step existence of all candidate-local refs if `CP*` / `CR*` remain public,
5. exact namespace restrictions from the companion spec,
6. public DTO completeness for any namespace that may be referenced.

### 1.4 Shared-core tests

Add behavior tests for:

1. fused negated unary parsing,
2. `ROTR_k -> ROTL_{8-k}` normalization,
3. commutative canonicalization,
4. `CHOICE` operand-order preservation,
5. validator rejection of illegal or non-canonical expressions.

## Phase 2: Observation And Seed Boundary Recovery

This is the most important structural refactor.

### 2.1 Reintroduce the private observation-analysis layer

Refactor observation into two stages:

1. `ObservationAnalysis` as the private grouped evidence surface,
2. seed planning that consumes that private analysis and emits the final public `ObservationOutput`.

Observation analysis owns:

1. public-leaning `P*`, `R*`, `C*`, `H*` candidates before emission,
2. grouping and suppression heuristics,
3. deterministic example selection inputs,
4. candidate blindness.

It must not own final public `S*` emission.

### 2.2 Finalize seed ownership

`seeds/planner.py` must become the sole owner of final public seeds.

Required behavior:

1. consume grouped observation analysis,
2. emit all `hypothesis_derived` seeds,
3. append `coverage` seeds when required,
4. finalize ordering and exhaustiveness before `ObservationOutput` is emitted,
5. guarantee that candidate planning reads only finalized `ObservationOutput.candidate_seeds`.

Explicit anti-pattern to remove:

1. observation code creating public seeds that the candidate layer can consume directly.

### 2.3 Step-1 unary recovery

Fix unary grouping so that it:

1. preserves materially different support stories,
2. applies proper merge/split gates,
3. recomputes grouped support and exclusion from the grouped mechanism story,
4. preserves the full public unary operator form in seeds,
5. populates deterministic matched and excluded examples.

### 2.4 Step-2 public evidence recovery

Fix Step-2 observation so that it:

1. emits all six frozen `P*` detector families,
2. adds `R*` relation evidence where the plan expects sharpening or qualification,
3. implements suppression and strengthening policy,
4. recomputes grouped claim support and exclusion from the grouped mechanism,
5. avoids heuristic truncation that changes mechanism meaning,
6. maintains candidate blindness.

### 2.5 Observation and seed tests

Add behavior tests for:

1. unary shift/rotation ambiguity becoming one claim with multiple hypotheses,
2. fused-negated unary support,
3. Step-2 XOR-like follow/invert grouping,
4. `R*` sharpening behavior,
5. coverage-only fallback honesty,
6. deterministic example selection,
7. observation blindness to shown candidates,
8. candidate planner receiving only finalized public seeds.

## Phase 3: Candidate Planning Recovery

### 3.1 Restore the private `CandidatePlan`

`candidates/planner.py` must stop emitting half-filled public `CandidateOutput` records.

Required shape:

1. private `CandidatePlan` owns candidate identity, canonical expression, merged seed lineage, shown order,
2. public `CandidateOutput` is emitted only after evaluation,
3. no public fit strings or placeholder fields appear during planning.

### 3.2 Merge behavior

Candidate planning must:

1. merge all seeds that canonicalize to the same concrete candidate,
2. preserve stable seed order inside merged lineage,
3. preserve deterministic shown order across runs,
4. never invent new public seeds,
5. never depend on evaluation-time fit outcomes.

### 3.3 Candidate-planning tests

Add behavior tests for:

1. multi-seed merge,
2. `ROTR` and commutative merge correctness,
3. stable candidate ids and labels across repeated runs,
4. no new-seed invention.

## Phase 4: Candidate Evaluation Recovery

### 4.1 Attachment policy

`candidates/attachment.py` must enforce the full seed-first attachment policy from the companion spec.

Required gates:

1. same-step availability,
2. row-overlap compatibility,
3. mechanism-family compatibility,
4. parameter compatibility,
5. claim/hypothesis chain gating for any added `P*` / `R*`,
6. bounded augmentation after the above gates, not before them.

### 4.2 Candidate-local evidence

If `CP*` / `CR*` remain in the public contract, implement them as real candidate-local records with deterministic selection and emitted payloads.

Candidate-local evidence may:

1. explain local plausibility,
2. support local comparison,
3. flow into deduction as candidate-local support.

Candidate-local evidence may not:

1. manufacture fake `C*` / `H*` / `P*` / `R*` lineage,
2. bypass seed-first public attachment.

### 4.3 Public explanation recovery

Public candidate output must stay role-blind and formula-blind where required.

Replace current explanation drift with behavior-grounded text that:

1. describes matched vs excluded behavior without exposing unnecessary formula-role semantics,
2. avoids raw exact-expression restatement where the plan wants mechanism-first grounding,
3. avoids leaking private score-like labels,
4. preserves deterministic example selection.

### 4.4 Candidate evaluation tests

Add behavior tests for:

1. seed-first attachment preserving anchor claims,
2. bounded augmentation only through already-public same-step lineage,
3. `coverage` seeds keeping `seed_refs` with honest empty `observation_refs`,
4. candidate-local ref determinism,
5. candidate evaluation remaining role-blind.

## Phase 5: Deduction Recovery

### 5.1 True visible-trace value

Replace the current matched-row surrogate with the plan’s actual visible-trace-value concept:

1. compare the behavioral next-step value exposed by a materialized candidate,
2. use that value for redundancy and ambiguity reasoning,
3. keep the comparator deterministic and shared.

### 5.2 Decision policy recovery

Deduction must restore the frozen policy, including:

1. `distinct_intermediate`,
2. ambiguity cap per slot rather than a global per-step shortcut,
3. redundancy handling before final materialization conclusions when required by the policy,
4. deterministic dominance comparison,
5. exact partition of every shown candidate into materialized or rejected.

### 5.3 Materialization groups and symbolic justification

Deduction must ensure:

1. every materialized candidate belongs to at least one materialization group,
2. group basis and ordering are deterministic,
3. symbolic justification carries real lineage refs instead of empty placeholders,
4. public deduction remains formula-blind.

### 5.4 Deduction tests

Add behavior tests for:

1. one strongest candidate plus one dominated alternative,
2. two non-dominated ambiguity candidates in the same slot,
3. redundant candidate with no distinct visible-trace value,
4. contradiction-heavy rejection,
5. deterministic group construction,
6. `distinct_intermediate` behavior.

## Phase 6: Grounding Recovery

Grounding must remain downstream and public-only, but it likely needs richer content than the current minimal summaries if rewrite is expected to produce high-quality final CoT without inventing facts.

### 6.1 Audit current grounded-summary sufficiency

Before prompt work, verify whether the current grounded DTOs give rewrite enough information to produce:

1. clear observation summaries,
2. candidate comparison summaries,
3. deduction rationale,
4. final formula assembly,
5. final answer text.

If not, enrich the public grounded DTOs before building the rewrite prompt. Do not rely on rewrite to fill semantic holes.

### 6.2 Grounding rules

Grounding may:

1. reorganize public artifacts into rewrite-ready summaries,
2. preserve ids and deterministic order,
3. carry grounded negative evidence when useful.

Grounding may not:

1. read private fit assessments,
2. re-decide deduction outcomes,
3. add facts not present in public phase outputs.

## Phase 7: Rewrite Rebuild

This phase must not be treated as a copy of the old rewrite prompt.

### 7.1 Rewrite target

The new rewrite stage should:

1. take grounded problem summary input,
2. optionally receive the original problem prompt as contextual framing,
3. produce the final CoT markdown file directly,
4. use Nemotron through Ollama-compatible client plumbing,
5. remain purely editorial and grounded.

It should not:

1. output intermediate rewrite JSON,
2. behave like the old prompt contract just because the old runtime did,
3. hide missing grounded structure.

### 7.2 New prompt scaffolding requirements

Create new rewrite prompt scaffolding under the new package. Do not reuse the old prompt text unchanged.

The prompt must teach Nemotron exactly how to transform grounded problem summary input into final markdown.

It must explain:

1. what type of problem is being solved,
2. what each top-level field in `GroundedProblemSummary` means,
3. what each step-level field means,
4. how each field should appear in the final CoT,
5. what must be preserved exactly,
6. what must never be invented,
7. how to present ambiguity, rejection, and final answer.

### 7.3 Required concrete rewrite example

Use problem id `05d58fb3` as the concrete explanation example in the rewrite prompt documentation and tests.

The currently available training-row text in this workspace is under `references/tonghuikang/train.csv` and reads:

> In Alice's Wonderland, a secret bit manipulation rule transforms 8-bit binary numbers. The transformation involves operations like bit shifts, rotations, XOR, AND, OR, NOT, and possibly majority or choice functions.
>
> Here are some examples of input -> output:
> 00110010 -> 10001000
> 11110000 -> 00001100
> 00110110 -> 10001001
> 10101001 -> 00101010
> 10011110 -> 00101001
> 11000000 -> 00000000
> 10001011 -> 00101000
> 01011100 -> 00010101
> 01111001 -> 01000110
>
> Now, determine the output for: 11110101

The rewrite prompt docs should use that real problem shape to show how the grounded summary becomes a final markdown proof.

### 7.4 Rewrite adapter behavior

`rewrite/adapter.py` must be rebuilt so that:

1. rewrite-disabled returns complete grounded non-rewrite output,
2. rewrite-enabled with a compatible client performs the real rewrite call,
3. rewrite-enabled without a compatible client fails clearly or skips only under explicit caller-controlled policy,
4. rewrite output is final markdown, not JSON,
5. the adapter never changes materialization decisions,
6. the adapter depends only on grounded summaries and rewrite config.

### 7.5 Rewrite tests

Add behavior tests for:

1. prompt-builder field coverage,
2. explicit rewrite-disabled path,
3. explicit rewrite-enabled-without-client failure or explicit skip policy,
4. rewrite input restricted to grounded summaries,
5. markdown output contract,
6. no dependency on old prompt wording or old rewrite JSON schema.

## Phase 8: Runtime Artifact And Tooling Cutover

If or when a dedicated runner is added for the new package, it must use new-package paths only.

### 8.1 Artifact-root policy

Freeze a new artifact root under the new package, for example:

1. `references/tonghuikang/procedural_cot_reasoner/.tmp/procedural-cot-reasoner/<timestamp>/`
2. `references/tonghuikang/procedural_cot_reasoner/.tmp/logs/`

The exact directory name can still be chosen, but it must:

1. live under `procedural_cot_reasoner/.tmp/`,
2. not reuse `procedural_reasoner/.tmp/`,
3. be documented and tested.

### 8.2 Artifact contents

Once a runner exists, persist enough structured outputs to debug both success and failure paths, including:

1. grounded problem summary,
2. final markdown CoT,
3. rewrite prompt and rewrite response artifacts when rewrite runs,
4. phase outputs and validation failures when helpful,
5. clear failure metadata.

### 8.3 Runtime-doc tests

Add tests that reject stale:

1. `procedural_reasoner/.tmp` paths in new-package docs,
2. `gemma` defaults in new-package rewrite/runtime docs,
3. wrong package naming in README and prompts.

## Phase 9: Test And Verification Hardening

Run all correction tests from `references/tonghuikang/`.

Required verification set:

1. `uv run --frozen pytest procedural_cot_reasoner/tests -q`
2. `uv run --frozen ruff format procedural_cot_reasoner`
3. `uv run --frozen ruff check procedural_cot_reasoner`

The test suite must cover:

1. contracts,
2. shared normalization,
3. observation and seed scenarios,
4. candidate planning,
5. candidate evaluation,
6. deduction,
7. grounding,
8. rewrite enabled and disabled pathways,
9. repeated-run determinism,
10. regression traps against layer leakage.

## Recommended Execution Order

Implement the correction pass in this order:

1. phase-0 doc and contract clarification,
2. phase-1 shared core and validators,
3. phase-2 observation and seed boundary refactor,
4. phase-3 candidate planning split,
5. phase-4 candidate evaluation and attachment,
6. phase-5 deduction recovery,
7. phase-6 grounding sufficiency audit and DTO enrichment,
8. phase-7 rewrite rebuild,
9. phase-8 runtime artifact cutover,
10. phase-9 full verification sweep.

## Phased Implementation Checklist

Use this as the execution checklist during the correction pass. Do not mark a phase complete until its gate is actually satisfied.

### Phase 0 checklist: docs and contract clarification

- [x] Update `README.md` to use `procedural_cot_reasoner` consistently.
- [x] Remove stale claims that no runtime modules have been copied.
- [x] Document the new rewrite target as grounded-summary-to-final-markdown.
- [x] Document Nemotron-through-Ollama-compatible rewrite intent.
- [x] Document new-package artifact-root policy.
- [x] Patch source docs or schema plan notes so `P*` / `R*` payloads are explicitly representable.
- [x] Decide and document the exact public direction for `CP*` / `CR*` payloads.
- [x] Make it explicit that the implementation report is historical only.

Gate:

- [x] A fresh agent can read the docs and know the active package name, rewrite target, artifact policy, and public evidence contract without relying on prior chat context.

### Phase 1 checklist: shared core and validators

- [x] Make fused negated unary forms parseable.
- [x] Normalize `ROTR_k` to `ROTL_{8-k}` in shared logic.
- [x] Implement shared commutative canonicalization for `XOR`, `AND`, `OR`, `MAJ`.
- [x] Preserve operand order for `CHOICE`.
- [x] Enforce expression/operator consistency in validators.
- [x] Enforce step legality from shared core validation.
- [x] Enforce same-step existence of attached public refs.
- [x] Add or update contract and shared-core tests before phase-engine refactors proceed.

Gate:

- [x] `tests/test_contracts.py` and `tests/test_step_rules.py` cover the corrected normalization and validation rules.

### Phase 2 checklist: observation and seed boundary

- [x] Introduce private `ObservationAnalysis` DTOs.
- [x] Refactor observation analyzer to emit private analysis rather than final public seeds.
- [x] Add explicit public `P*` payload emission.
- [x] Add explicit public `R*` payload emission.
- [x] Recompute grouped row support from grouped mechanism stories.
- [x] Restore deterministic observation example selection.
- [x] Move final `hypothesis_derived` seed creation to `seeds/planner.py`.
- [x] Keep `coverage` seed creation in `seeds/planner.py`.
- [x] Assemble final `ObservationOutput` only after seed planning completes.
- [x] Add observation/seed behavior tests.

Gate:

- [x] Candidate planning can only see finalized `ObservationOutput.candidate_seeds`, never observation-internal seed drafts.

### Phase 3 checklist: candidate planning

- [x] Introduce private `CandidatePlan` DTOs.
- [x] Make planning produce only canonical candidate identity, shown order, and merged lineage.
- [x] Remove public fit placeholders from planning output.
- [x] Merge equivalent seeds using shared canonicalization.
- [x] Preserve stable candidate ids and labels across repeated runs.
- [x] Add candidate-planning tests.

Gate:

- [x] Candidate planning no longer emits half-filled public `CandidateOutput` records.

### Phase 4 checklist: candidate evaluation

- [x] Implement strict seed-first attachment.
- [x] Enforce same-step, row-overlap, family-compatibility, parameter-compatibility, and chain gates.
- [x] Implement public `CP*` / `CR*` payloads if retained.
- [x] Emit deterministic candidate-local evidence selection.
- [x] Keep evaluator role-blind.
- [x] Replace formula-leaky or score-leaky public explanation text.
- [x] Add candidate evaluation tests.

Gate:

- [x] Public candidate outputs are role-blind, contract-valid, and lineage-correct.

### Phase 5 checklist: deduction

- [x] Replace matched-row surrogate logic with true visible-trace-value comparison.
- [x] Restore `distinct_intermediate`.
- [x] Restore ambiguity cap per slot.
- [x] Ensure deterministic dominance and redundancy behavior.
- [x] Ensure every shown candidate is partitioned exactly once.
- [x] Ensure every materialized candidate belongs to at least one materialization group.
- [x] Populate symbolic justification lineage refs.
- [x] Add deduction tests.

Gate:

- [x] Deduction is the first role-aware phase and matches the frozen policy in behavior tests.

### Phase 6 checklist: grounding

- [x] Audit whether grounded DTOs are rewrite-sufficient.
- [x] Enrich grounded DTOs only if needed for non-inventive final markdown rewrite.
- [x] Keep grounding public-only.
- [x] Add grounding-focused assertions in tests or end-to-end checks.

Gate:

- [x] Grounded summaries are semantically rich enough that rewrite is editorial, not compensatory.

### Phase 7 checklist: rewrite rebuild

- [x] Add new rewrite prompt scaffolding under `rewrite/`.
- [x] Make the prompt teach grounded-summary-to-markdown transformation directly.
- [x] Use problem `05d58fb3` in prompt docs/tests as the concrete example.
- [x] Implement real rewrite-client execution path.
- [x] Make rewrite-disabled return grounded output.
- [x] Make rewrite-enabled-without-client fail clearly or use explicit caller-controlled skip policy.
- [x] Make rewrite output final markdown, not rewrite JSON.
- [x] Add rewrite tests.

Gate:

- [x] Rewrite is grounded-summary-only, markdown-producing, and independent of old rewrite JSON assumptions.

### Phase 8 checklist: artifact and tooling cutover

- [x] Freeze and document a new-package artifact root under `procedural_cot_reasoner/.tmp/`.
- [x] Ensure no new-package runtime path writes to `procedural_reasoner/.tmp`.
- [x] Persist enough success/failure artifacts for debugging when a runner exists.
- [x] Add docs/runtime tests that reject stale paths and stale `gemma` defaults.

Gate:

- [x] New-package docs and runtime paths are free of old-package artifact-root drift.

### Phase 9 checklist: verification sweep

- [x] Run `uv run --frozen pytest procedural_cot_reasoner/tests -q` from `references/tonghuikang/`.
- [x] Run `uv run --frozen ruff format procedural_cot_reasoner`.
- [x] Run `uv run --frozen ruff check procedural_cot_reasoner`.
- [x] Confirm rewrite-disabled path coverage.
- [x] Confirm rewrite-enabled path coverage.
- [x] Confirm repeated-run determinism coverage.
- [x] Confirm regression traps against layer leakage.

Gate:

- [x] All required tests and checks pass with no unresolved contract drift.

## Per-Phase Files To Edit

Use this as the concrete file-target checklist. A fresh build agent should prefer editing these files in roughly this order rather than making broad opportunistic changes across the package.

### Phase 0 files

- `README.md`
- `plan/procedural_formula_blind_trace/companion_spec.md`
- `plan/procedural_formula_blind_trace/architecture.md`
- `plan/procedural_formula_blind_trace/implementation_strategy.md`
- `plan/procedural_formula_blind_trace/research.md`
- `plan/procedural_formula_blind_trace/full_correction_plan.md`

### Phase 1 files

- `contracts/schemas.py`
- `contracts/validator.py`
- `contracts/ids.py`
- `core/expressions.py`
- `core/formula.py`
- `core/step_rules.py`
- `tests/test_contracts.py`
- `tests/test_step_rules.py`

### Phase 2 files

- `observation/analyzer.py`
- `observation/analysis.py` if added
- `observation/unary_grouping.py`
- `observation/detectors.py`
- `observation/claim_builder.py`
- `observation/example_selection.py`
- `seeds/planner.py`
- `seeds/coverage.py`
- `tests/test_observation.py`
- `tests/test_e2e.py`

### Phase 3 files

- `candidates/planner.py`
- `candidates/plan.py` if added
- `tests/test_candidates.py`
- `tests/test_e2e.py`

### Phase 4 files

- `candidates/attachment.py`
- `candidates/evaluator.py`
- `candidates/local_evidence.py` if added
- `contracts/schemas.py` if candidate-local public payloads are introduced here rather than phase 1
- `contracts/validator.py`
- `tests/test_candidates.py`
- `tests/test_e2e.py`

### Phase 5 files

- `deduction/planner.py`
- `deduction/ambiguity.py`
- `deduction/trace_value.py`
- `contracts/schemas.py` if deduction output needs grounding-safe enrichment
- `tests/test_deduction.py`
- `tests/test_e2e.py`

### Phase 6 files

- `grounding/builder.py`
- `contracts/schemas.py` if grounded DTO enrichment is required
- `tests/test_rewrite.py`
- `tests/test_e2e.py`

### Phase 7 files

- `rewrite/adapter.py`
- `rewrite/prompts.py` if added
- `rewrite/client.py` if added
- `tests/test_rewrite.py`
- `tests/test_docs.py`
- `tests/test_e2e.py`

### Phase 8 files

- `README.md`
- any new runtime/runner file if added
- any new artifact-writing module if added
- `tests/test_docs.py`

### Phase 9 files

- `tests/test_contracts.py`
- `tests/test_step_rules.py`
- `tests/test_observation.py`
- `tests/test_candidates.py`
- `tests/test_deduction.py`
- `tests/test_rewrite.py`
- `tests/test_docs.py`
- `tests/test_e2e.py`

## Per-Phase Tests To Write First

Use a tests-first approach for each phase. The goal is not strict TDD purity; the goal is to lock the contract before broad refactors make drift harder to see.

### Phase 0 tests to write first

- `tests/test_docs.py`
  - assert README uses `procedural_cot_reasoner`
  - assert README does not claim the package is empty
  - assert new-package docs do not advertise `procedural_reasoner/.tmp`
  - assert new-package docs do not advertise `gemma` as the rewrite target default

### Phase 1 tests to write first

- `tests/test_contracts.py`
  - observation schema requires public `P*` / `R*` payload containers
  - candidate schema requires public `CP*` / `CR*` payload containers if retained
  - validator rejects unknown same-step refs
  - validator rejects operator/expression mismatch
- `tests/test_step_rules.py`
  - fused negated unary parses
  - `ROTR` normalization works
  - commutative canonicalization works
  - `CHOICE` preserves operand order

### Phase 2 tests to write first

- `tests/test_observation.py`
  - unary ambiguity groups into one claim with multiple hypotheses
  - unary grouped support is recomputed rather than unioned
  - Step-2 XOR-like mechanism emits expected `P*` families
  - compatible `R*` can sharpen grouped claims
  - examples are populated deterministically
  - observation remains blind to shown candidates
  - finalized seeds come from the seed-planning layer, not directly from observation builders

### Phase 3 tests to write first

- `tests/test_candidates.py`
  - multiple seeds with equivalent canonical expressions merge
  - commutative candidates merge correctly
  - `ROTR` and `ROTL` equivalents merge correctly
  - shown candidate order is stable across repeated runs
  - planning does not emit fit text

### Phase 4 tests to write first

- `tests/test_candidates.py`
  - seed-first attachment preserves anchor claims
  - attachment rejects public refs that do not exist in same-step observation output
  - family/parameter incompatibility blocks augmentation
  - `coverage` seeds may keep empty `observation_refs`
  - candidate evaluation remains role-blind
  - candidate explanations do not leak private score labels or role semantics

### Phase 5 tests to write first

- `tests/test_deduction.py`
  - strongest candidate beats dominated alternative
  - ambiguity cap is enforced per slot
  - redundant candidate with same visible-trace value is rejected deterministically
  - `distinct_intermediate` path exists and is testable
  - every materialized candidate belongs to at least one group
  - symbolic justification contains real lineage refs

### Phase 6 tests to write first

- `tests/test_rewrite.py`
  - grounded summaries contain enough fields for non-inventive markdown rewrite
  - grounding uses only public phase outputs

### Phase 7 tests to write first

- `tests/test_rewrite.py`
  - rewrite prompt explains each top-level grounded field
  - rewrite prompt explains each step-level grounded field
  - rewrite prompt uses problem `05d58fb3` in its documentation/example path
  - rewrite-disabled returns grounded output
  - rewrite-enabled-without-client fails clearly or requires explicit skip policy
  - rewrite output target is markdown, not JSON
  - rewrite consumes grounded summaries only

### Phase 8 tests to write first

- `tests/test_docs.py`
  - new-package runtime docs reject stale old-package artifact roots
  - new-package runtime docs reject stale model references

### Phase 9 tests to write first

- `tests/test_e2e.py`
  - minimal Step-1 path
  - minimal Step-2 path
  - rewrite-disabled path
  - rewrite-enabled path with grounded-summary-only input
  - repeated-run determinism

## Module Definition Of Done

Use this table as the final handoff checklist by module.

| Module / Area | Definition of done |
| --- | --- |
| `contracts/schemas.py` | Every public ref namespace that can be emitted has a concrete payload DTO and a parent container field. |
| `contracts/validator.py` | Same-step ref existence, namespace restrictions, legality, and cross-schema invariants are enforced with behavior tests. |
| `core/expressions.py` | Fused negated unary parsing and shared normalization work and are covered by tests. |
| `core/formula.py` | Shared canonicalization handles commutative operators correctly and preserves `CHOICE` order. |
| `core/step_rules.py` | One central legality path governs step/operator rules and is reused by validators and planners. |
| `observation/analyzer.py` | Emits private observation analysis only; does not own final public seeds. |
| `observation/unary_grouping.py` | Unary grouping preserves distinct mechanism stories and recomputes grouped support honestly. |
| `observation/detectors.py` | Step-2 public `P*` detector families and suppression rules match the frozen plan. |
| `observation/claim_builder.py` | Grouped claims and hypotheses are built from grouped mechanism stories, not naive row unions. |
| `observation/example_selection.py` | Deterministic example selection is wired into emitted observation artifacts. |
| `seeds/planner.py` | Sole owner of final public seeds, including both `hypothesis_derived` and `coverage`. |
| `candidates/planner.py` | Produces only private candidate-plan outputs with stable identity, order, and lineage. |
| `candidates/attachment.py` | Implements strict seed-first attachment with all required gates. |
| `candidates/evaluator.py` | Emits role-blind public candidate outputs plus private fit assessments, without formula/score leakage. |
| `deduction/planner.py` | First role-aware phase; restores frozen materialization policy including `distinct_intermediate`. |
| `deduction/ambiguity.py` | Ambiguity-slot behavior is deterministic and slot-based rather than global-step shortcut behavior. |
| `deduction/trace_value.py` | Visible-trace comparison uses actual behavioral next-step values, not matched-row surrogate logic. |
| `grounding/builder.py` | Uses only public outputs and produces rewrite-sufficient grounded summaries without private leakage. |
| `rewrite/adapter.py` | Supports explicit disabled mode, real enabled mode, and explicit missing-client policy while outputting final markdown. |
| `rewrite/prompts.py` | Teaches grounded-summary-to-markdown transformation for the new architecture and does not inherit old JSON-target assumptions. |
| `pipeline.py` | Wires restored boundaries correctly: observation analysis -> seed planning -> observation output -> candidate plan -> candidate evaluation -> deduction -> grounding -> rewrite. |
| `README.md` | Matches real package behavior, naming, rewrite direction, artifact policy, and verification commands. |
| `tests/` | Covers contracts, shared core, observation, candidates, deduction, rewrite, docs, and deterministic end-to-end behavior without overfitting implementation details. |

## Acceptance Gate For The Full Correction

The correction is complete only when all of the following are true.

1. Public `P*`, `R*`, `C*`, `H*`, `S*`, and any retained `CP*` / `CR*` refs have real emitted payloads and strict validators.
2. Observation no longer emits seeds directly to the candidate layer; seed planning owns final seed emission.
3. Shared normalization is implemented once and used everywhere.
4. Candidate planning and evaluation are cleanly separated.
5. Deduction matches the frozen role-aware policy, including true visible-trace semantics.
6. Grounding is rich enough that rewrite is editorial rather than compensatory.
7. Rewrite is Nemotron-oriented, grounded-summary-driven, and outputs final markdown rather than rewrite JSON.
8. No new-package runtime/doc path still points at `procedural_reasoner/.tmp`.
9. The new README matches real package behavior.
10. The test suite passes and includes repeated-run determinism coverage.

## Final Guidance

The correction pass should prefer small, contract-restoring steps inside each phase, but it should not stop at superficial patches when the real problem is a broken boundary.

In particular:

1. fix public-contract representation before polishing heuristics,
2. fix boundary ownership before adding more detectors or prompts,
3. enrich grounding before relying on rewrite quality,
4. keep old-solver files as reference material only,
5. reject any shortcut that lets one phase silently absorb another phase's job.
