# Procedural Formula-Blind Trace Architecture

## Purpose

This document defines the internal architecture for the standalone solver under `procedural_cot_reasoner/`.

`companion_spec.md` is the source of truth for public and publicly observable solver artifacts.

`research.md` is the source of truth for rationale, historical comparison with the old solver, and broader design context.

This file is the source of truth for:

1. internal stage boundaries,
2. internal ownership rules,
3. private heuristics and compact analysis surfaces,
4. changeability rules that keep the implementation decoupled,
5. BDD-style test strategy.

## Public Vs Private

Public artifacts are solver-generated records that should read like human pattern detection, human comparison, and human-proof structure.

Public artifacts include:

- `P*` detector records,
- `R*` relation evidence,
- `C*` grouped claims,
- `H*` grouped hypotheses,
- `S*` candidate seeds,
- public candidate evaluation records, including `candidate_pattern_records` and `candidate_relation_records` when retained,
- public deduction and grounding records.

Private artifacts are solver-generated heuristics, scores, probes, compact comparisons, and hidden analyses used only to discover, rank, or validate public artifacts.

Private artifacts include:

- fit scores and fit classes,
- compact composition-analysis DTOs,
- detector thresholding and suppression math,
- ambiguity-slot comparators,
- hidden probe outputs,
- any ranking logic a human would not naturally state as part of the proof.

Boundary rule:

- private machinery may help surface or rank public facts,
- but the final teachable reasoning should depend on public pattern facts and grounded comparisons rather than on private deep calculation.

## Design Principles

- one owner per decision boundary,
- no phase mutates a prior public artifact after it has been emitted,
- public DTOs stay smaller and more stable than private implementation state,
- explanatory strings are output-only and must never drive control flow,
- step legality lives in exactly one internal rule owner,
- candidate planning and candidate evaluation stay separate,
- rewrite is a downstream adapter, not a hidden reasoning dependency.

## High-Level Flow

The intended internal flow is:

`visible trace -> observation analysis -> seed planning -> ObservationOutput -> candidate planning -> candidate evaluation -> deduction planning -> DeductionOutput -> grounding -> optional rewrite`

More explicitly:

1. build a canonical visible trace and step context,
2. analyze visible evidence into grouped public mechanism candidates,
3. finalize the public seed set,
4. emit `ObservationOutput`,
5. canonicalize the shown candidate set from the emitted public seeds,
6. evaluate shown candidates without role labels,
7. decide materialization and rejection with role-aware deduction,
8. build grounded summaries,
9. optionally run rewrite.

## Internal Stages

### 1. Observation Analyzer

Input:

- canonical visible trace,
- visible columns,
- raw unary evidence,
- raw relation evidence,
- step context.

Output:

- `ObservationAnalysis`

Job:

- group raw evidence into coherent public mechanism stories,
- emit public-leaning claim and hypothesis candidates,
- stay blind to shown candidates and materialization roles.

### 2. Seed Planner

Input:

- `ObservationAnalysis`,
- step context,
- `CoverageRequirement` set.

Output:

- `SeedPlan`

Job:

- decide `hypothesis_derived` seeds,
- add fallback `coverage` seeds when required,
- finalize the complete public seed set before `ObservationOutput` is emitted.

Important boundary:

- seed planning is the only internal owner of final public `candidate_seeds`.

### 3. Candidate Planner

Input:

- `ObservationOutput`,
- visible trace,
- step context.

Output:

- `CandidatePlan`

Job:

- canonicalize expressions,
- merge multiple seeds that descend to the same concrete candidate,
- assign `candidate_id`, `label`, and shown order,
- preserve public seed lineage,
- never invent new public seeds.

### 4. Candidate Evaluator

Input:

- `CandidatePlan`,
- `ObservationOutput`,
- candidate-local evidence bundles,
- visible trace.

Output:

- public `CandidateOutput`,
- private `CandidateFitAssessment` records.

Job:

- evaluate each shown candidate role-blindly,
- attach public observation lineage seed-first,
- compute private fit signals,
- emit public candidate records with grounded row behavior and human-readable explanations.

### 5. Deduction Planner

Input:

- `CandidatePlan`,
- `CandidateOutput`,
- private candidate fit assessments,
- visible trace,
- materialization-role inputs.

Output:

- public `DeductionOutput`,
- private `MaterializationPlan`.

Job:

- decide materialize vs reject per shown candidate,
- preserve mandatory coverage and useful ambiguity when warranted,
- keep public deduction formula-blind.

### 6. Grounding Builder

Input:

- public observation, candidate, and deduction outputs.

Output:

- grounded step and problem summaries.

Job:

- prepare rewrite-ready grounded content,
- never depend on private analysis DTOs.

### 7. Rewrite Adapter

Input:

- grounded summaries,
- rewrite config and client.

Output:

- final polished CoT or grounded non-rewrite output.

Job:

- perform narrative polishing only,
- never change phase decisions,
- be toggleable without changing earlier phase behavior.

Default runtime policy:

- rewrite defaults to enabled,
- enabled rewrite targets final markdown through a compatible Ollama-style client,
- enabled rewrite without a client may fail or skip only through explicit caller policy.

### 8. Artifact-Writing Runner

Input:

- problem-level run request,
- `StepInput` sequence,
- rewrite config and optional rewrite client.

Output:

- per-run artifacts under `procedural_cot_reasoner/.tmp/procedural-cot-reasoner/`,
- run logs under `procedural_cot_reasoner/.tmp/logs/`.

Job:

- persist request metadata, per-step public phase outputs, grounded summaries, validation failures, and final markdown,
- persist rewrite prompt and response artifacts when rewrite executes,
- persist clear failure metadata when rewrite or later runner logic fails,
- never write under the legacy `procedural_reasoner` artifact tree.

## Ownership And Immutability

Observation analyzer owns:

- public `P*`, `R*`, `C*`, `H*` content before emission.

Seed planner owns:

- public `S*` content,
- `CoverageRequirement` resolution,
- the final `candidate_seeds` emitted in `ObservationOutput`.

Candidate planner owns:

- shown candidate identity,
- canonical shown order,
- multi-seed-to-one-candidate merging.

Candidate evaluator owns:

- seed-first public attachment,
- private candidate-local fit analysis,
- public candidate explanations.

Deduction planner owns:

- role-aware materialization decisions,
- ambiguity-slot resolution,
- public grouped justification.

Immutability rules:

- once `ObservationOutput` is emitted, no later stage may add or remove public seeds,
- once shown candidates are planned, no later stage may alter `(candidate_id, label, expression)` identity,
- later stages may derive private state from earlier public artifacts, but may not retroactively rewrite them.

## Core Private Models

### `VisibleTrace`

Canonical step-local view of visible columns, row values, target behavior, and materialized intermediates.

### `CoverageRequirement`

A private requirement that a concrete candidate must remain representable in the shown set for frontier completeness, even if honest public mechanism support is incomplete.

This is the explicit owner of the old implicit "must-show frontier" concept.

### `ObservationAnalysis`

Private grouped analysis of visible evidence before public seed finalization.

Contains:

- grouped unary or composition evidence,
- candidate public claim/hypothesis proposals,
- links to raw visible evidence,
- deferred coverage gaps.

### `SeedPlan`

Private plan that finalizes:

- public `candidate_seeds`,
- seed-to-coverage-requirement satisfaction,
- seed lineage,
- any hidden probe-to-public translation results.

### `CandidatePlan`

Private shown-candidate set built from final public seeds.

Contains:

- `ShownCandidate` records,
- merged seed lineage,
- stable display order,
- private inclusion metadata.

### `CandidateFitAssessment`

Private candidate-evaluation record.

Contains:

- fit score,
- fit class,
- support profile,
- contradiction profile,
- mechanism signature,
- visible-trace value summary.

None of these fit fields are public DTO fields.

### `SupportProfile`

Private normalized comparison object over row and bit behavior.

Suggested fields:

- `supported_rows`,
- `excluded_rows`,
- `exact_rows` when available,
- compact contradiction counts,
- compact applicability counts,
- deterministic witness rows.

### `MechanismSignature`

Private normalized descriptor used for comparison across observation, candidate evaluation, and deduction.

Suggested fields:

- `primary_family`,
- `qualifiers`,
- parameter mode,
- source-role layout,
- target column,
- control/reference structure where applicable.

### `VisibleTraceValue`

Private representation of the next-step behavioral value a materialized candidate would expose.

Used to decide distinctness and redundancy without relying on expression difference alone.

### `AmbiguitySlot`

Private set of candidates competing for the same explanatory role under similar mechanism signature and overlapping support core.

### `MaterializationPlan`

Private role-aware decision bundle containing:

- materialize vs reject decisions,
- ambiguity-slot comparisons,
- dominance outcomes,
- group construction inputs.

## Active V1 Policy Modules

### `StepRuleSet`

Single owner of step legality.

Current v1 defaults:

- `Step_1` is unary-only,
- `Step_2+` is composition-only,
- unary search does not reopen after `Step_1`,
- unary wrappers over composite expressions are forbidden in `Step_2+`.

If those defaults change later, only `StepRuleSet` should need semantic extension. Public validators and engines should call into it rather than reimplementing step legality separately.

### `ObservationGroupingPolicy`

Owns:

- unary grouping,
- `Step_2+` grouped-mechanism synthesis,
- grouped example selection inputs.

Does not own:

- public DTO validation,
- candidate planning,
- deduction.

### `SeedPlanningPolicy`

Owns:

- when a seed is `hypothesis_derived` vs `coverage`,
- how `CoverageRequirement` records are satisfied,
- private probe translation acceptance.

### `AttachmentPolicy`

Owns:

- seed-first candidate attachment,
- bounded augmentation,
- row-overlap and parameter-compatibility comparators.

### `MaterializationPolicy`

Owns:

- ambiguity-slot creation,
- dominance comparison,
- distinct visible-trace value decisions,
- v1 ambiguity cap behavior.

### `ExampleSelectionPolicy`

Owns:

- deterministic witness ranking,
- strongest-example tie-breaks,
- example-count trimming.

## Explicit Private Definitions For Fuzzy Terms

### Meaningful row overlap

A deterministic overlap test over `SupportProfile`, not prose.

Suggested v1 interpretation:

- overlap of supported-row cores, or
- overlap of contradiction rows when qualifying exclusions, or
- wider/sharper containment under the same mechanism signature.

### Same broad mechanism story

Two records tell the same broad mechanism story when they share:

- the same normalized `primary_family`,
- compatible qualifiers,
- compatible source-role layout,
- the same step target,
- compatible parameter mode.

### Support core

Rows that provide affirmative support rather than neutral applicability.

### Distinct visible-trace value

A candidate has distinct visible-trace value when materializing it exposes a next-step column whose behavior is not redundant with already chosen materializations under the active private comparator.

### Stronger candidate

A candidate is stronger when it wins under the private materialization comparator, which should consider:

1. grounded support,
2. contradiction behavior,
3. visible-trace value,
4. stable deterministic tie-breaks.

## Private Probe Translation Policy

The user explicitly wants private computation to be used mainly to surface hidden public facts.

That means:

- a private probe may teach the solver something,
- but the public trace may only contain translated human-like mechanism facts,
- if translation fails, fallback public lineage must use a `coverage` seed instead of invented support.

Eligibility defaults:

- only probe when direct observation did not already produce an honest `hypothesis_derived` seed,
- prioritize `CoverageRequirement` cases and high-value ambiguity candidates,
- probing in `Step_1` should stay rare,
- probing in `Step_2+` is normal when public mechanism clues are incomplete.

Translation protocol:

1. start from the hidden candidate only as a private teacher,
2. erase candidate-shaped wording immediately,
3. restate the discovered behavior only through public `P*` detector families over visible columns and `OUT`,
4. rerun active public detector policy and grouping policy on that translated behavior,
5. emit `hypothesis_derived` seeds only if the resulting public claim/hypothesis chain honestly supports them,
6. otherwise keep the candidate as a `coverage` seed.

Acceptance gates:

- detector reproducibility,
- non-leakage,
- family consistency,
- seed specificity,
- candidate erasure.

## Private V1 Step-2+ Detector Policy

Exact detector thresholding is private v1 policy even though its outputs become public `P*` facts.

### Internal classification terms

- `applicable_bits`: bit positions where the detector precondition is active,
- `applicable_rows`: rows containing at least 2 applicable bit positions,
- `exact_rows`: applicable rows with zero applicable-bit mismatches,
- `near_rows_1`: applicable rows with exactly one applicable-bit mismatch,
- `excluded_rows`: applicable rows with two or more applicable-bit mismatches.

### Current v1 detector thresholds

Apply the following defaults for all six frozen `Step_2+` detector families:

1. `applicable_bit_count >= 12`
2. `applicable_row_count >= 3`
3. `exact_row_count >= 1`
4. `supported_row_count >= max(3, applicable_row_count - 1)`
5. `excluded_row_count <= 1`

### Current v1 suppression rules

- if two records have the same `pattern_type` and the same normalized controlling fields, keep only the stronger record,
- stronger means higher `supported_row_count`, then lower `excluded_row_count`, then lower first-supported row index,
- detector records must not emit from trivial single-row or otherwise tiny accidental matches.

### Current v1 detector-specific strengthening

- `conditional_follow_pattern` and `conditional_invert_pattern` require `reference_column_id != condition_column_id`,
- `conditional_follow_pattern` or `conditional_invert_pattern` should be suppressed in favor of force detectors when the supported behavior is effectively constant,
- `conditional_force_zero_pattern` and `conditional_force_one_pattern` should be suppressed when a stronger non-constant branch split explains the same support,
- `selector_split_pattern` requires pairwise distinct selector and routed sources,
- `selector_split_pattern` requires both selector branches to contribute meaningful evidence,
- `consensus_pattern` requires three distinct source columns.

## Private V1 Compact Composition Analysis Surface

The current v1 implementation should use one compact internal record shape for bounded pair/triple checks rather than a wide persistent hidden evidence system.

Suggested record shape:

```jsonc
{
  "analysis_id": "IA12",
  "source_column_ids": ["Col_1", "Col_2"],
  "target_column_id": "OUT",
  "operator_family": "xor",
  "arity": 2,
  "applicable_rows": ["Row_0", "Row_1", "Row_2"],
  "supported_rows": ["Row_0", "Row_1", "Row_2"],
  "excluded_rows": ["Row_3"],
  "exact_rows": ["Row_1"],
  "applicable_bit_count": 20,
  "supported_bit_count": 18,
  "exact_support_bit_count": 8,
  "strongest_agreement_span": "b7..b3",
  "matched_example_rows": ["Row_1", "Row_0"],
  "excluded_example_rows": ["Row_3"]
}
```

Usage rules:

- instantiate only for bounded visible pairs and triples,
- use for detector thresholding, detector suppression, grouping, seed generation, candidate-local evaluation, and deduction comparators,
- never expose this DTO directly as public `P*`, `R*`, `C*`, `H*`, or `S*`,
- keep it phase-local or ephemeral.

Not part of v1:

- broad persistent near-fit maps,
- rich per-bit traces that survive across phases,
- a hidden second evidence namespace,
- private scoring that becomes the public explanation surface.

## Candidate Planning And Evaluation Boundaries

### Candidate planner must not add new public seeds

Candidate planning may:

- canonicalize,
- dedupe,
- merge lineage,
- assign candidate ids and labels.

Candidate planning must not:

- invent new public seeds,
- fabricate public support,
- reopen observation.

### Candidate evaluator stays role-blind

Candidate evaluation may see:

- shown candidates,
- observation output,
- candidate-local evidence,
- row behavior.

Candidate evaluation must not see:

- materialization-role labels,
- private deduction outcomes,
- frontier ownership concepts.

### Attachment policy details

The current public attachment contract is seed-first. Private helpers should therefore be factored as reusable comparators:

- family compatibility,
- parameter compatibility,
- row overlap,
- chain validation.

Do not hide these rules inside a monolithic candidate evaluator.

## Materialization Planning Boundaries

Deduction is the first role-aware phase.

Internal role categories are allowed, but must stay private. Suggested v1 internal roles:

- `mandatory_coverage`,
- `exploratory_materialize`,
- `rejected`.

Those names must not appear in public DTOs.

Ambiguity handling should be implemented through explicit private structures:

- `AmbiguitySlot`,
- `DominanceComparator`,
- `VisibleTraceValue` comparator.

This prevents the same heuristics from being reimplemented in multiple modules.

## Grounding And Rewrite Boundary

Rewrite must consume grounded summaries only.

Grounded-summary sufficiency audit outcome:

- the current grounded DTOs are sufficient for editorial rewrite because they expose public evidence refs, hypothesis summaries, seed ids, candidate matched/excluded rows, candidate-local refs, decision basis, grounded materialization-group objects, materialized columns, optional `original_prompt`, final formula summary, target evaluation summary, and final answer,
- no private-fit or private-policy fields need to be added to grounding for the current rewrite target,
- if rewrite quality later depends on facts that are not already carried by those public grounded fields, grounding should be enriched before rewrite rather than teaching rewrite to invent missing structure.

Rewrite must not consume:

- private fit scores,
- compact analysis records,
- hidden probe outputs,
- internal control-flow labels.

This keeps rewrite optional and keeps earlier phases fully useful without rewrite.

## BDD-Style Test Strategy

Primary testing rule:

- drive implementation from Given/When/Then scenarios at phase boundaries,
- assert public artifacts and stable invariants,
- avoid coupling tests to helper names, private DTOs, or exact score values.

### Contract test suite

Given minimal valid or invalid public payloads,
When validators run,
Then ids, refs, step legality, field presence, and cross-schema invariants should be enforced.

### Observation suite

Scenario shapes:

- Given unary shift/rotation ambiguity, when observation runs, then one claim may anchor multiple hypotheses and final public seeds remain concrete.
- Given later-step interaction evidence, when observation runs, then public `P*` output remains mechanism-first and formula-blind.
- Given incomplete honest public evidence but an explicit `CoverageRequirement`, when seed planning runs, then fallback `coverage` seeds are emitted without fake support.

### Candidate planning suite

Scenario shapes:

- Given final public seeds, when candidate planning runs, then shown candidates are canonicalized, deduped, and fully traceable to public seed lineage.
- Given multiple seeds descending to the same concrete expression, when candidate planning runs, then lineage merges without changing public seed ownership.

### Candidate evaluation suite

Scenario shapes:

- Given hypothesis-backed seeds, when evaluation runs, then attachment starts from `seed_refs` and may only strengthen existing public lineage.
- Given coverage-only seeds, when evaluation runs, then `seed_refs` stay non-empty and `observation_refs` may legitimately remain empty.
- Given multiple shown candidates, when evaluation runs, then order and identity are preserved exactly.

### Deduction suite

Scenario shapes:

- Given one clearly strongest candidate, when deduction runs, then it materializes and weaker same-slot candidates are rejected.
- Given two non-dominated ambiguity candidates, when deduction runs, then at most two materialize in the slot.
- Given dominated alternatives, when deduction runs, then they are rejected as `redundant` or `weaker_than_alternatives`.

### Rewrite-toggle suite

Scenario shapes:

- Given rewrite disabled, when the pipeline runs, then grounding is still complete and no rewrite call is attempted.
- Given rewrite enabled with a compatible client, when the pipeline runs, then rewrite consumes grounded summaries only.
- Given rewrite enabled with `OllamaRewriteClient`, when the adapter runs, then it issues a real Ollama `/api/generate` request and returns markdown.

### End-to-end acceptance suite

Scenario shapes:

- `Step_1` emits only unary seeds and candidates under the active v1 step rule set.
- `Step_2+` emits only composition seeds and candidates under the active v1 step rule set.
- every shown candidate has public seed lineage.
- explanatory public strings are never parsed back into control flow.

## Changeability Rules

- if step legality changes, update `StepRuleSet` first,
- if candidate-frontier completeness rules change, update `CoverageRequirement` and `SeedPlanningPolicy` first,
- if ambiguity logic changes, update `AmbiguitySlot` and `DominanceComparator` first,
- public DTO changes must be made in `companion_spec.md` before implementation changes,
- internal heuristic changes belong here, not in the public spec.
