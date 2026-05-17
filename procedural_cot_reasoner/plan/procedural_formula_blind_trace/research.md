# Procedural Formula-Blind Trace Research

This copy lives under `procedural_cot_reasoner/`.

References to old-solver files under `procedural_reasoner/` remain intentional in this research note while the new solver is still being bootstrapped from copied pieces.

## Status

This document is the current handoff note for the new-solver planning direction.

The solver is being treated as a standalone sibling package, not as a versioned extension of the old runtime.

That means:

- do not introduce `V2` or similar version suffixes into the new solver's contract names,
- treat the old solver as a historical reference implementation rather than the naming authority for the new package,
- keep the new solver's schemas and modules versionless until real multi-version pressure exists.

The current direction is stronger and cleaner:

1. build a separate solver pipeline rather than a mode inside the old orchestrator,
2. keep the original multi-phase architecture shape,
3. keep the phase-level formula-blind contracts,
4. retain the final rewrite module and grounded-summary-to-rewrite boundary,
5. replace the observation, candidate, and deduction LLM calls with deterministic procedural modules that play the same role as the LLMs,
6. copy any old-solver code that is worth reusing instead of directly referencing old solver modules/files from the new solver.

This is still a research and design note, not a phased implementation plan.

Document roles:

- `companion_spec.md` is the source of truth for public and publicly observable solver artifacts,
- `architecture.md` is the source of truth for internal architecture, ownership boundaries, private heuristics, and BDD-style implementation guidance,
- this note remains the architectural rationale, design history, and reuse record behind those documents.

## Objective

Add a new solver that behaves like the existing observation -> candidate -> deduction -> rewrite pipeline, but where the first three phase engines are procedural rather than LLM-backed.

The key idea is not to collapse the architecture into a single fallback path. The key idea is to preserve the original phase contracts and replace the phase implementations inside a new codebase that can evolve without being constrained by `generator_v2.py`.

The intended end state is:

- existing LLM solver remains intact,
- new procedural solver remains formula-blind in the same architectural sense as the LLM mode,
- rewrite to Nemotron remains implemented because it serves a separate objective: reducing the logprob of the generated CoT while staying grounded when enabled.


## Why The Direction Changed

The earlier idea was to allow the new solver to stay less blind internally and only keep the final public-facing outputs blind. That is no longer the preferred direction.

Reason:

- if the new solver itself stops respecting the formula-blind phase structure, its intermediate reasoning quality will likely degrade,
- the current architecture already contains useful blind boundaries,
- preserving those boundaries gives a better chance of producing strong CoT artifacts,
- it also keeps the new solver conceptually aligned with the existing prompt/validator design rather than collapsing into a special-case fallback runtime,
- and once the design started to require observation-guided candidate generation, step-aware composition evidence, and revised deduction roles, it became clear that a separate solver pipeline is cleaner than adding another large mode to the old orchestrator.

So the new goal is not:

- "skip LLM calls and fill in missing prose later"

The new goal is:

- "keep the same phase architecture and replace each phase LLM with a deterministic module that consumes the same phase input and emits the same style of phase output"

## Hard Constraints

1. Keep the current `procedural_reasoner` LLM solver intact.
2. Build a separate new solver rather than mutating the current solver in place.
3. Keep the observation phase candidate-blind.
4. Keep the candidate phase blind to eligible vs non-eligible role labels.
5. Keep deduction as the first phase that is allowed to see eligibility role labels.
6. Keep the rewrite module and grounded-summary-to-rewrite boundary.
7. Preserve the blind phase boundaries and grounded-proof objective, but allow a schema fork where the old contracts block real ambiguity-set materialization.
8. Allow the new solver to use broader evidence than the LLM prompt-compacted path when needed.
9. Do not turn the new solver into a direct oracle explanation of `chosen_formula`.
10. The new solver should remain useful as a path toward better formula-blind CoT generation, not just as a debug-only deterministic fallback.
11. The final new solver should not directly import or reference the old solver modules/files as runtime dependencies. Reusable code should be copied into the new solver and then evolved there.

## Non-Goals

This research direction does not yet attempt to solve:

1. removing `chosen_formula` from runtime step advancement,
2. building a fully standalone blind solver from raw I/O,
3. removing rewrite,
4. redesigning the entire evidence system,
5. writing phase-by-phase implementation docs yet,
6. preserving source-level coupling with the old solver.

## New Architectural Decision

The solver should not be implemented as another branch inside `generator_v2.py`.

The new design changes the core dependency graph, not just the implementation of three phase calls.

Old dependency shape:

- frontier/scheduler creates candidates first,
- observation explains the already-created visible evidence afterward,
- candidate phase evaluates a pre-existing shown set,
- deduction confirms the solver-owned eligible set.

New desired dependency shape:

- observation remains blind,
- observation produces grouped claims, claim-anchored hypotheses, and final public candidate seeds,
- candidate planning uses the emitted observation output to form the shown candidate space,
- later steps become binary/ternary-aware rather than remaining mostly unary,
- deduction materializes all mandatory frontier candidates plus all grounded ambiguity candidates that deserve exposure in the next visible trace.

That is too large a dependency shift to treat as a clean mode inside the old orchestrator.

## Copy-Not-Import Policy

The user explicitly wants the future solver to avoid referencing old solver modules/files directly.

That means:

- the old solver can continue to serve as a reference implementation,
- this research note may freely discuss old files for planning purposes,
- but when the new solver directory is created, reusable code should be copied into it,
- and the new solver should then evolve independently.

Practical implication:

- it is fine to use the current `procedural_reasoner` as the design source of truth,
- it is not fine for the final new solver package to depend on imports from the old package.

This matters because the new solver will likely diverge in:

- candidate-set generation,
- step-aware observation behavior,
- composition evidence,
- deduction role semantics,
- artifact and validation conventions.

## Current Runtime Architecture

## End-to-End Flow Today

The existing `generate_cot_v2(...)` pipeline does the following:

1. parse `row.chosen_formula`,
2. build a DAG from that formula,
3. compute the current visible frontier,
4. build solver-produced observation evidence,
5. build solver-produced candidate-local evidence,
6. construct phase inputs,
7. call LLMs for observation, candidate evaluation, and deduction,
8. validate those outputs,
9. materialize the eligible set,
10. build grounded summaries,
11. optionally run rewrite over the grounded problem summary,
12. render `cot.md`.

The important architectural point is that the runtime already separates:

- solver-produced evidence,
- phase-specific reasoning outputs,
- final rewrite.

That separation is what made a pluggable deterministic phase-engine design plausible. It remains a useful reference, but the orchestration itself is now better treated as baseline behavior to copy-and-modify in a new solver rather than extend in place.

## Existing Old-Solver Phase Input Schemas

The current strict schemas in `generator_v2.py` define the old solver's live contract surface.

These are documented here for two reasons:

- they are the concrete baseline the new solver is diverging from,
- they show which boundaries are already real versus which ones are new design decisions.

They are not, by themselves, the final normative schema for `procedural_cot_reasoner`.

### Observation input

`ObservationPhaseInput` contains:

- `step_id`
- `visible_columns`
- `rows`
- `pattern_definitions`
- `relation_evidence`

Important old-solver property:

- observation input is candidate-blind

### Candidate input

The old candidate-phase input DTO contains:

- `step_id`
- `observation_output`
- `candidates`

Each candidate contains:

- `candidate_id`
- `label`
- `expression`
- `source_column_ids`
- `rows`
- `observation_refs`
- `pattern_definitions`
- `relation_evidence`

Important old-solver property:

- candidate input does not expose eligible vs contrast roles

### Deduction input

`DeductionPhaseInput` contains:

- `step_id`
- `is_final_step`
- `observation_output`
- `candidate_output`
- `candidates`
- `eligible_candidate_ids`
- `non_eligible_contrast_candidate_id`

Important old-solver property:

- deduction is the first phase that sees the exact eligible set and contrast role

## Existing Old-Solver Phase Output Schemas

### Observation output

`ObservationResponse` contains `observations`, which contains:

- `pattern_claims`
- `operation_hypotheses`

Each `pattern_claim` contains:

- `claim_id`
- `evidence_refs`
- `matched_examples`
- `excluded_examples`
- `summary`
- `exception_analysis`
- `implication_for_search`

Each old `operation_hypothesis` contains:

- `hypothesis_id`
- `name`
- legacy operator-family metadata
- legacy parameter metadata
- `summary`
- `evidence_refs`
- `supported_rows`
- `excluded_rows`
- `matched_examples`
- `excluded_examples`
- `transformation_description`
- `exception_analysis`
- `implication_for_search`

### Candidate output

The old candidate output DTO contains `candidates`, where each entry contains:

- `candidate_id`
- `label`
- `expression`
- `summary`
- `observation_refs`
- `candidate_refs`
- `matched_examples`
- `excluded_examples`
- `exception_analysis`
- `implication_for_search`

### Deduction output

`DeductionResponse` contains:

- `summary`
- `matched_examples`
- `excluded_examples`
- `exception_analysis`
- `implication_for_search`
- `materialized_candidate_ids`

Validator requirement:

- `materialized_candidate_ids` must exactly equal the shown `eligible_candidate_ids` in the exact shown order

This exact contract is a key reason the old runtime behaves the way it does.

New-solver decision:

- keep the observation and candidate blind boundaries conceptually,
- fork the deduction contract where the old single-contrast / exact-eligible-order model blocks grounded ambiguity-set materialization.

## Current Pre-Phase Scheduler Seam

One of the most important findings from the planning discussion is that the old solver has a hidden pre-phase scheduler/oracle layer before the narrated phases.

That layer currently takes:

- `row.chosen_formula`
- current visible state
- evaluator state
- DAG state

and produces, before observation output exists:

- parsed DAG state
- visible frontier via `build_visible_frontier(...)`
- shown candidates via `build_phase06_shown_candidates(...)`
- `eligible_candidate_ids`
- `non_eligible_contrast_candidate_id`
- observation evidence bundle
- candidate-local evidence bundles

This means the current candidate set is scheduler-owned, not observation-owned.

In the old solver, the real dependency order is effectively:

`visible state -> scheduler chooses candidates -> observation explains visible evidence -> candidate phase evaluates pre-existing candidates -> deduction confirms scheduler-owned materialization`

This is the seam that must move in the new solver.

The key planning conclusion is:

- current candidate existence/order is independent of observation results,
- the new solver must make candidate-set building depend on observation output,
- so the new seam should become `visible state -> observation -> observation-guided candidate-set building -> candidate evaluation`.

This is the main architectural reason a separate solver is cleaner than another mode in the old orchestrator.

## Current Grounding And Rewrite Surfaces

The planning discussion also pinned down the exact post-phase surfaces that the new solver should keep conceptually compatible.

### Grounding stage today

The old solver builds grounded summaries through:

- `_build_grounded_observations(...)`
- `_build_grounded_candidate_summaries(...)`
- `_build_grounded_deduction_summary(...)`
- `_build_grounded_step_summary(...)`
- `_build_grounded_problem_summary(...)`

Important shapes today:

- `GroundedStepSummaryRecord` contains:
  - `step_id`
  - `observations`
  - `candidate_summaries`
  - `deduction_summary`
  - `materialized_columns`
- `GroundedProblemSummaryRecord` contains:
  - `problem_id`
  - `target_input`
  - `step_summaries`
  - `final_formula_summary`
  - `target_evaluation_summary`
  - `final_answer`

These structures are important because rewrite consumes the grounded problem summary rather than the raw phase artifacts.

### Rewrite stage today

Rewrite is built from `prompts.py:build_grounded_rewrite_prompt(...)` and consumes grounded problem summary JSON.

The rewrite output JSON shape is currently:

- `target_problem`
- `steps`
- `formula_assembly`
- `final_answer`

Each rewritten step contains:

- `step_id`
- `observations`
- `candidate_evaluation`
- `materialization_decision`

Nemotron rewrite remains desired in the new solver. It is not being removed.

This matters because the procedural observation/candidate/deduction engines must produce grounded content rich enough that rewrite still has something strong to compress and polish.

## What The Current LLM Path Actually Does

The observation, candidate, and deduction LLM calls are not merely writing prose.

They currently provide the semantic bridge between raw solver evidence and phase-to-phase reasoning state.

### Observation LLM role

It converts raw patterns and relations into grouped reusable structures:

- `pattern_claims`
- `operation_hypotheses`

This step is important because the candidate phase does not reason directly over raw pattern lists alone. It reasons over observation-level synthesis.

### Candidate LLM role

It converts candidate-local evidence plus observation synthesis into per-candidate structured evaluation records.

These records do at least three jobs:

1. explain why the candidate is plausible or weak,
2. connect candidate-local evidence to observation-level claims and hypotheses,
3. create a stable structured record that deduction and rewrite can consume.

### Deduction LLM role

It converts the joint candidate set into one materialization decision with explanation.

It does not search for a different eligible set. It audits and justifies the solver-owned eligible set.

That is an important distinction.

## Current Oracle Dependence

The runtime is still oracle-backed in its scheduler/materialization core.

It uses `row.chosen_formula` to:

- parse the formula,
- build the DAG,
- mark frontier candidates with `is_on_formula`,
- derive `eligible_candidate_ids`,
- distinguish the explicit contrast candidate,
- advance the trace by materializing the eligible frontier.

So even in the new solver, at least initially:

- selection may remain oracle-backed,
- but explanation generation should remain formula-blind.

This is acceptable as an intermediate architecture as long as the new procedural phase engines do not explain decisions using oracle-owned facts.

## Concrete Motivating Example

One concrete example that shaped the planning discussion was:

- `CHOICE(ROTL_1(IN),ROTL_7(IN),NOT(SHL_7(IN)))`

A second ambiguity-heavy composite example to keep in mind is an outer `XOR` combining:

- `CHOICE(ROTL_1(IN),ROTL_7(IN),NOT(SHL_7(IN)))`
- `XOR(NOT(IN),ROTL_7(IN))`

Why this example matters:

- if `Step_1` materializes unary operands such as `ROTL_1(IN)`, `ROTL_7(IN)`, and `NOT(SHL_7(IN))`,
- then `Step_2+` should not keep behaving like a mostly unary pattern-discovery stage,
- instead, later observation and candidate generation should become composition-aware and be able to recognize binary/ternary combinations over already materialized columns.

The composite `CHOICE + XOR` example is also useful because it forces the new solver to handle:

- real multi-family ambiguity,
- commutative vs order-sensitive composition identity,
- grounded non-formula alternatives that still deserve materialization,
- deduction outputs that justify a set of materializations without appealing to formula-role language.

Another important structural observation from the brute-force symbolic solver is:

- phase-1 search is unary transforms applied directly to `IN`,
- later search phases move into binary, ternary, nested-binary, and residual composition families,
- the search does not rely on unary wrappers over composite expressions such as `NOT(AND(...))` or `SHL_k(CHOICE(...))`.

This does not by itself prove the entire procedural trace must have exactly one unary step. The stronger planning takeaway is:

- `Step_2+` should be composition-only in the new solver,
- `Step_1` should be treated as unary-only in the new solver,
- but the main hard constraint from the brute-solver evidence is that later steps should not reopen unary wrapping over composite expressions.

An additional design conclusion now follows from the formula-blind CoT objective:

- public observation evidence should stay in the existing `P*` / `R*` style rather than introducing a public `CE*` namespace,
- the public `P*` records for `Step_2+` should not be exact candidate-fit facts such as "`XOR(Col_1,Col_2)` matches 5/7 rows",
- instead, `Step_2+` should introduce new pattern-recognition tools that emit human-readable interaction mechanisms over visible columns, and those mechanisms should then support composition-family hypotheses.

This example directly motivated the requirement that:

- `Step_1` observation should be unary-only,
- `Step_2+` observation should be composition-only and should reason about compositions such as `XOR`, `AND`, `OR`, `CHOICE`, and `MAJ` over visible columns,
- later-step candidate generation should therefore not be driven only by unary pattern families.

## Existing Blind Boundaries Worth Preserving

The current system already has useful information boundaries.

This section now distinguishes:

- what exists today in the old solver,
- what the new solver should preserve,
- what the new solver should change.

### Observation boundary

Old solver today:

Observation input is candidate-blind.

It can see:

- visible trace rows,
- visible columns,
- pattern definitions,
- relation evidence.

It cannot see:

- shown candidates,
- eligibility,
- contrast designation,
- ground-truth formula frontier.

New-solver decision:

- preserve this boundary,
- observation should remain blind not only to shown candidates, but also to any materialization-role labeling used later.

### Candidate boundary

Old solver today:

Candidate input can see:

- observation output,
- candidate-local evidence,
- candidate rows.

It cannot see:

- eligible vs contrast roles.

New-solver decision:

- preserve the candidate-phase blindness,
- reinterpret this for the new solver as blindness to all materialization roles, including mandatory frontier materializations, ambiguity-driven materializations, and grounded rejections.

### Deduction boundary

Old solver today:

Deduction is allowed to see:

- the candidates,
- the observation output,
- the candidate output,
- the exact eligible set,
- the contrast candidate,
- final-step status.

This is the first place where the architecture explicitly permits materialization-role reasoning.

New-solver decision:

- preserve deduction as the first role-aware phase,
- do not preserve the old single-contrast public contract,
- replace the old public deduction framing with a grounded ambiguity-set materialization contract.

These boundaries are valuable and should remain in the new solver.

## Revised New-Solver Architecture

## Core Decision

The new solver should preserve the old phase architecture at a high level, but it should not preserve the old candidate-generation dependency order.

That means the conceptual flow becomes:

`visible trace -> observation analysis -> seed planning -> ObservationOutput -> candidate planning -> procedural candidate engine -> procedural deduction engine -> optional rewrite`

not:

`solver evidence -> materialize directly -> fill in narrative later`

## Recommended Shape

Introduce a new solver that still constructs analogous phase inputs but routes them to deterministic engines instead of `client.chat(...)`.

Conceptually:

- `observation_engine.run(canonical_observation_context) -> observation_analysis`
- `seed_planner.run(observation_analysis, coverage_requirements) -> observation_output`
- `candidate_planner.run(observation_output, visible_state) -> shown_candidate_set`
- `candidate_engine.run(candidate_input) -> candidate_output`
- `deduction_engine.run(deduction_input) -> deduction_output`

The old LLM solver remains a useful historical reference, but the new solver intentionally changes the seam between observation, seed finalization, and candidate planning.

This makes the new solver a sibling architecture with similar phase contracts, not a mode branch inside the old runtime.

## Why This Is Better Than The Earlier Fallback Idea

1. It preserves formula-blind reasoning structure.
2. It preserves the current downstream grounded-summary path.
3. It preserves rewrite inputs at high semantic richness.
4. It avoids placeholder fallback text.
5. It keeps the new solver aligned with existing validators and tests where helpful.
6. It provides a clearer future path to mixing deterministic and learned reasoning components.
7. It avoids filling `generator_v2.py` with deep branching around old-vs-new candidate generation, old-vs-new deduction roles, and old-vs-new evidence assumptions.

## Proposed Engine Responsibilities

## 1. Procedural Observation Engine

### Input

Consume a canonical observation context derived from the old observation inputs, but owned locally by the new solver.

### Output

Emit the new standalone observation contract with explicit `pattern_claims`, `operation_hypotheses`, and finalized `candidate_seeds` sections.

### Job

Turn raw observation evidence into grouped formula-blind claims, hypotheses, and finalized public candidate seeds.

This is now a settled design decision:

- `candidate_seeds` should be an explicit observation output section,
- the public seed set should be exhaustive for the shown candidate set,
- every shown candidate should descend from at least one public seed,
- hypothesis-derived seeds should link back to hypotheses via stable ids,
- explicit coverage seeds are allowed when a must-show candidate still lacks honest hypothesis support,
- the same seed-planning boundary should own both hypothesis-derived and fallback coverage seeds,
- public seeds should be finalized before `ObservationOutput` is emitted,
- hypotheses remain explanatory and structured rather than being overloaded with execution intent.

### Why This Is The Hardest Early Bridge

The raw solver already gives many `pattern_definitions` and `relation_evidence` entries, but those are still low-level facts.

The observation engine must perform a synthesis step analogous to what the LLM currently does:

1. group related evidence,
2. summarize the grouped transformation signal,
3. preserve useful ambiguity,
4. preserve singleton high-signal clues,
5. emit reusable ids that later phases can cite,
6. finalize public seed lineage before later phases begin.

### Raw Materials Already Available

From `PatternDefinition` and `RelationEvidence`, the engine already has access to:

- `pattern_type`
- `short_pattern_name`
- `source_column`
- `target_column`
- `transform_kind`
- `relationship_text`
- `bit_mapping`
- `operation_hint`
- `supported_rows`
- `excluded_rows`
- `matched_examples`
- `excluded_examples`
- relation exact / near rows
- zero-diff block structure from relation analysis

### Suggested Deterministic Observation Algorithm

The engine should probably not emit one claim per raw pattern. That would be too literal and too weak.

A better shape is:

1. build evidence families,
2. score families,
3. emit claims from families,
4. emit one or more hypotheses per claim,
5. derive concrete candidate seeds from those hypotheses.

## Frozen Step-1 / Unary Claim-Grouping Policy

Scope:

- this policy applies to `Step_1` and to any future unary-only observation synthesis,
- it does not replace or weaken the frozen `Step_2+` mechanism-grouping policy.

Core rule:

- a unary claim should represent one coherent unary movement or polarity story, not one raw `P*` record,
- claim grouping should be deterministic and should suppress contained near-duplicate slice evidence before claim synthesis,
- ambiguity between closely related unary families should usually live at the hypothesis layer rather than forcing duplicate claims.

Recommended pre-grouping cleanup:

- first apply a usefulness-first containment pruning pass similar to the old `pattern_engine.select_patterns(...)`,
- prefer wider and sharper unary patterns over narrower contained duplicates,
- use that pruning pass only as cleanup, not as the final claim-construction rule.

Frozen unary clustering key:

- `source_column_ids`,
- `target_column_id`,
- `movement_direction_family`,
- `offset_bucket`,
- `polarity_family`.

Frozen meanings:

- `movement_direction_family`: `leftward`, `rightward`, `no_movement`, `constant`, or `invert_only`,
- `offset_bucket`: exact `k` when evidence strongly points to one offset, otherwise one shared same-direction ambiguity bucket,
- `polarity_family`: plain or negated.

Merge gates:

- merge raw unary `P*` records into one claim only when they share the same source-target pair,
- they must share the same coarse movement direction,
- they must share the same polarity family,
- they must tell a compatible offset story,
- they must have strong supported-row overlap or one pattern must be a wider / sharper version of the same bit-movement story.

Split gates:

- do not merge leftward with rightward movement,
- do not merge plain with negated families,
- do not merge movement claims with constant-only claims,
- do not merge claims whose support cores materially differ even if their slice language looks similar,
- keep distinct claims when ambiguity changes the offset rather than only the family label.

Claim-level recomputation rules:

- after grouping, recompute claim-level `supported_rows` and `excluded_rows` from the grouped unary story rather than taking a naive union,
- grouped `matched_examples` and `excluded_examples` should be selected from those recomputed row sets,
- grouped `evidence_refs` should contain the contributing unary `P*` records plus only the compatible `R*` refs that sharpen the same movement or polarity story.

Shift / rotation ambiguity rule:

- when evidence supports the same direction, same offset, same polarity, and same row-support core, merge the public observation into one claim,
- preserve shift-vs-rotation ambiguity at the hypothesis layer by attaching multiple hypotheses to that one claim,
- only split into separate claims when the ambiguity changes direction, offset, polarity, or support core,
- normalize `ROTR_k` into `ROTL_{8-k}` before grouping so clockwise-vs-counterclockwise naming does not create fake claim duplication.

Hypothesis-emission rule:

- unary observation may emit multiple hypotheses from one claim when they share the same public movement story but differ in family interpretation,
- this is the default mechanism for shift-vs-rotation ambiguity,
- exact candidate seeds remain concrete and downstream of those hypotheses.

Singleton rule:

- preserve isolated but strong unary clues as singleton claims when no broader coherent family survives,
- do not force unrelated weak patterns into one vague unary claim just to reduce count.

For `Step_2+`, claim grouping should now be treated as a frozen policy rather than an open heuristic.

### Frozen Step-2+ Claim-Grouping Policy

Core rule:

- a `Step_2+` claim should represent one coherent visible mechanism story, not merely one shared source-column tuple,
- merge detectors when they describe complementary branches of the same visible mechanism,
- keep detectors separate when they imply different mechanism stories even if they mention the same visible columns.

Normalized detector signatures:

- `conditional_follow_pattern`: `(condition_column_id, condition_value, reference_column_id)`,
- `conditional_invert_pattern`: `(condition_column_id, condition_value, reference_column_id)`,
- `conditional_force_zero_pattern`: `(condition_column_id, condition_value)`,
- `conditional_force_one_pattern`: `(condition_column_id, condition_value)`,
- `selector_split_pattern`: `(selector_column_id, true_source_column_id, false_source_column_id)`,
- `consensus_pattern`: sorted `consensus_column_ids`.

Construction priority:

1. build `selector_split_pattern` claims first,
2. build `consensus_pattern` claims second,
3. build two-branch conditional bundles third,
4. emit leftover single-branch conditional detectors as singleton claims only after higher-level bundles have been attempted.

Frozen merge templates:

- XOR-like controlled-flip claim:
  - `follow(cond=0, ref=A)` with `invert(cond=1, ref=A)`, or
  - `invert(cond=0, ref=A)` with `follow(cond=1, ref=A)`.
- AND-like gating claim:
  - `force_zero(cond=0)` with `follow(cond=1, ref=A)`, or
  - `follow(cond=0, ref=A)` with `force_zero(cond=1)`.
- OR-like gating claim:
  - `follow(cond=0, ref=A)` with `force_one(cond=1)`, or
  - `force_one(cond=0)` with `follow(cond=1, ref=A)`.
- CHOICE-like selection claim:
  - one surviving `selector_split_pattern` record stands as its own claim.
- MAJ-like agreement claim:
  - one surviving `consensus_pattern` record stands as its own claim.

Split rules:

- do not merge detectors merely because they share `source_column_ids`,
- do not merge detectors that disagree about control roles or reference roles,
- do not force a composite claim when only one branch survives thresholding,
- preserve singleton but high-signal branch clues when no coherent higher-level mechanism survives.

Claim-level recomputation:

- after grouping detectors into one claim, recompute claim-level `supported_rows` and `excluded_rows` from the grouped mechanism rather than taking a naive union of detector row sets,
- rows with too little grouped applicability should stay neutral,
- claim-level `matched_examples` and `excluded_examples` should be chosen from the recomputed claim row sets using the frozen strongest-example policy.

Suppression direction:

- if a stronger composite claim survives, suppress subsumed branch-fragment claims by default,
- suppress branch-only follow/invert/force claims when they merely restate the same mechanism already captured by a stronger XOR-like, AND-like, OR-like, or CHOICE-like grouped claim,
- preserve a fragment claim only when it carries materially different supported rows or ambiguity that the stronger composite claim does not already communicate.

Role of `relation_evidence` inside `Step_2+` grouping:

- use `P*` detector structure as the primary grouping key,
- let compatible `R*` evidence sharpen, weaken, or qualify the grouped claim,
- do not merge two claims only because they share the same `R*` support.

The current best planning rule is:

- one `operation_hypothesis` should be anchored to exactly one `pattern_claim`,
- one `pattern_claim` may aggregate many raw `pattern_definitions`,
- additional `relation_evidence` may sharpen, weaken, or qualify that claim-anchored hypothesis,
- `relation_evidence` should usually support a hypothesis rather than create one by itself.

This anchor is now explicit in the standalone public schema through `anchor_claim_id`.

### Observation Outputs Must Still Be Useful Downstream

The engine should emit claims and hypotheses that are helpful for candidate attachment later.

That means observation DTOs do not need to carry polished prose. Nemotron can write the final narrative later. The procedural solver should prioritize structured, grounded, and possibly lightly symbolic outputs such as:

- `primary_family`
- `qualifiers`
- `parameter_hint`
- grounded `evidence_refs`
- explicit supported / excluded row sets
- light symbolic relationships when useful

In addition, observation should end with concrete proposal intent, not just abstract families. At minimum the solver should be able to derive concrete candidate seeds immediately after observation without inventing a separate unguided search space.

### Three-Lane Seed Policy

The clean runtime policy is now:

1. emit direct observation-derived seeds when public `P*` / `R*` evidence already supports a claim and a claim-anchored hypothesis,
2. allow a private frontier probe to help uncover fringe structure only if that hidden computation can be translated back into a new public human-readable mechanism fact, and then emit a normal hypothesis-derived seed from that translated public fact,
3. emit an explicit coverage seed when a must-show candidate still cannot be supported honestly by public claims and hypotheses.

Ownership clarification:

- this is one seed-planning policy with two public seed outcomes,
- it is not a later public stage that adds or mutates seeds after observation output already exists.

Important boundary:

- the private probe is allowed to discover a mechanism,
- it is not allowed to leak exact candidate-fit facts such as "`XOR(Col_1,Col_2)` matches 6/8 rows" into the public observation contract,
- if the probe cannot be translated into a public human-readable mechanism, the solver should keep the candidate only as a coverage seed rather than inventing evidence.

Publicly this means:

- not every seed must be hypothesis-backed,
- every shown candidate must still trace back to a public seed,
- coverage seeds are honest placeholders for bounded search coverage or ambiguity preservation rather than fake explanatory support.

### Frozen Private-Probe Translation Policy

Probe eligibility:

- only probe when direct observation did not already produce an honest `hypothesis_derived` seed for the candidate,
- prioritize must-show frontier candidates and high-value unresolved ambiguity candidates,
- `Step_1` probing should be rare,
- `Step_2+` probing is expected and normal when later-step public mechanism clues are still incomplete.

Translation protocol:

- start from the hidden candidate only as a private teacher,
- erase candidate-shaped wording immediately and restate the discovered behavior only through the frozen public `P*` detector families over visible columns and `OUT`,
- rerun the active v1 `Step_2+` detector policy and claim-grouping policy on those translated public mechanism facts,
- only after that grouped public claim exists may the solver emit a normal claim-anchored hypothesis and a `hypothesis_derived` seed.

Acceptance gates:

- detector reproducibility gate: the translated public `P*` facts must be recomputable from visible truth-table behavior alone,
- non-leakage gate: public observation must not mention the hidden candidate expression, exact fit counts, probe status, or candidate-local evidence,
- family-consistency gate: the translated grouped claim must support a legal mechanism story under the frozen merge templates,
- seed-specificity gate: the concrete seed must be a fair downstream instantiation of the public claim and hypothesis rather than a hidden leap,
- candidate-erasure test: if the hidden candidate expression were erased after translation, the resulting public observation packet should still honestly justify the emitted claim, hypothesis, and seed.

Outcomes:

- full translation: emit public `P*` -> grouped `pattern_claim` -> `operation_hypothesis` -> `hypothesis_derived` seed,
- partial translation: keep any independently strong, teachable public fragment claim, but keep the concrete candidate itself as a `coverage` seed if the public chain does not honestly justify that exact seed,
- failed translation: emit no probe-shaped public evidence and keep the candidate only as a `coverage` seed.

Frozen family-specific translation direction:

- hidden `XOR(A,B)` may translate only through complementary follow / invert public branches,
- hidden `AND(A,B)` may translate only through force-zero plus follow public branches,
- hidden `OR(A,B)` may translate only through follow plus force-one public branches,
- hidden `CHOICE(S,T,F)` may translate only through a valid `selector_split_pattern`,
- hidden `MAJ(A,B,C)` may translate only through a valid `consensus_pattern`.

### Role Of `relation_evidence`

`relation_evidence` is not redundant with `pattern_definitions`.

Recommended use:

- `pattern_definitions` tell the solver what kind of transformation family is visible,
- `relation_evidence` tells the solver how broadly, strongly, and where that family fits.

Good uses of `relation_evidence` inside observation:

1. confidence weighting,
2. ambiguity preservation,
3. row and bit-region coverage summaries,
4. support for deciding whether a claim should remain tentative or dominant.

Current recommendation:

- do not let `relation_evidence` alone create a hypothesis in the initial standalone solver cut,
- allow it to strengthen, weaken, or qualify a hypothesis anchored in a pattern claim.

### Step-Aware Observation

Observation should not behave identically in every step.

#### Step 1

The first step should be treated as unary-only.

Observation should primarily discover:

- rotations,
- shifts,
- unary negated variants,
- parameter hints,
- concrete unary seeds.

Current planning assumption:

- `Step_1` is the place where direct unary transforms of `IN` are surfaced,
- if this assumption fails on real data, it should be revised explicitly rather than quietly weakened.

#### Step 2+

Later steps should be composition-only once the visible trace is populated by materialized unary operands.

Observation should become composition-aware and look for how visible columns combine to explain `OUT`.

That means the later observation steps should be able to support binary and ternary candidate seeds such as:

- `XOR(Col_i,Col_j)`
- `AND(Col_i,Col_j)`
- `OR(Col_i,Col_j)`
- `CHOICE(Col_i,Col_j,Col_k)`
- `MAJ(Col_i,Col_j,Col_k)`

This is one of the strongest reasons the new solver should be separate from the old one.

Important refinement for formula-blind CoT quality:

- `Step_2+` public observation evidence should still look like `P*`, not public candidate evidence,
- the new `Step_2+` `P*` records should describe local interaction laws that a human could plausibly notice after inspection,
- those laws should be mechanism-first rather than candidate-first.

The exact public `Step_2+` detector taxonomy is now frozen to six mechanism-first `P*` families:

- `conditional_follow_pattern`,
- `conditional_invert_pattern`,
- `conditional_force_zero_pattern`,
- `conditional_force_one_pattern`,
- `selector_split_pattern`,
- `consensus_pattern`.

Examples of the intended style:

- conditional follow behavior,
- conditional invert behavior,
- zero-force or one-force masking behavior,
- selector-split behavior,
- consensus behavior across three visible columns.

Examples of the wrong public style:

- exact candidate-fit claims such as "`XOR(Col_1,Col_2)` matches rows `0,1,3,5,6`",
- any public evidence record that already reads like a candidate-phase scorecard.

### Step-2+ Pattern Recognition Gap

Current unary-oriented `pattern_definitions` are useful, but they are not enough by themselves for later-step binary/ternary discovery.

The new solver therefore needs new `Step_2+` pattern-recognition tools over visible truth-table behavior.

The key design choice is that these later-step public patterns should play the same role that unary slice patterns already play in `Step_1`:

- expose a local, human-readable mechanism,
- support one or more composition-family hypotheses,
- avoid collapsing observation into exact candidate evaluation.

Recommended meaning of the frozen detector families:

- `conditional_follow_pattern`: when a condition column takes a specific bit value, `OUT` tends to follow a reference column,
- `conditional_invert_pattern`: when a condition column takes a specific bit value, `OUT` tends to invert relative to a reference column,
- `conditional_force_zero_pattern`: when a condition column takes a specific bit value, `OUT` tends to be forced to `0`,
- `conditional_force_one_pattern`: when a condition column takes a specific bit value, `OUT` tends to be forced to `1`,
- `selector_split_pattern`: one visible column behaves like a selector routing `OUT` toward one source when `1` and another source when `0`,
- `consensus_pattern`: when two of three visible columns agree, `OUT` tends to follow that consensus.

Recommended hypothesis-family linkage:

- XOR-like hypotheses are typically supported by a `conditional_follow_pattern` together with a complementary `conditional_invert_pattern`,
- AND-like hypotheses are typically supported by a `conditional_force_zero_pattern` together with a complementary `conditional_follow_pattern`,
- OR-like hypotheses are typically supported by a `conditional_follow_pattern` together with a complementary `conditional_force_one_pattern`,
- CHOICE-like hypotheses are typically supported by a `selector_split_pattern`,
- MAJ-like hypotheses are typically supported by a `consensus_pattern`.

Design choice:

- keep the taxonomy small and stable by carrying the controlling bit as data inside the record, rather than splitting public types into `follow_when_zero` vs `follow_when_one`,
- keep public detector names mechanism-first and do not introduce public candidate-shaped types such as `xor_match_pattern` or `choice_match_pattern`.

Frozen emission-threshold direction:

- a public `Step_2+` detector should only emit when it has at least 12 applicable bit positions overall,
- an applicable row should mean a row with at least 2 applicable bit positions for that detector,
- it should have at least 3 applicable rows,
- it should have at least 1 exact-support row,
- its public `supported_rows` should reach at least `max(3, applicable_row_count - 1)`,
- its public `excluded_rows` should contain at most 1 strong contradiction row,
- rows with fewer than 2 applicable bit positions for the detector should stay neutral rather than being forced into either support or exclusion.

Detector-specific strengthening:

- `selector_split_pattern` should only emit when both selector branches contribute meaningful evidence, not when one branch is effectively absent,
- `selector_split_pattern` should be suppressed if both routed sources collapse to the same column,
- `consensus_pattern` should use three distinct visible source columns,
- `conditional_follow_pattern` or `conditional_invert_pattern` should be suppressed in favor of a force detector when the reference behavior is effectively constant on the supported region.

Examples of the intended public `P*` style for `Step_2+`:

- when `Col_i = 0`, `OUT` tends to follow `Col_j`,
- when `Col_i = 1`, `OUT` tends to invert relative to `Col_j`,
- when `Col_i = 0`, `OUT` is often forced to `0`,
- when selector-like `Col_i` is `1`, `OUT` tends to follow `Col_j`, but when it is `0`, `OUT` tends to follow `Col_k`,
- when two of three visible columns agree, `OUT` tends to follow that consensus.

These public patterns are deliberately weaker and more teachable than exact expression testing. They are meant to justify hypotheses such as XOR-like, AND-like, OR-like, CHOICE-like, and MAJ-like behavior without already performing the candidate phase in public.

## Frozen V1 Minimal Evidence-Expansion Policy

Decision:

- the initial standalone solver should start with minimal evidence expansion,
- it is allowed to feel architecturally different from the old solver, but v1 should still keep its private analysis surface compact,
- richer private analysis should be documented as an explicit later expansion path rather than folded into v1 by default.

What minimal means for `Step_1`:

- extract unary `P*` and `R*` evidence from the visible trace,
- prune contained and weak near-duplicate unary evidence early,
- apply the frozen unary claim-grouping policy,
- emit one or more hypotheses per surviving unary claim,
- derive concrete unary `candidate_seeds` from those hypotheses,
- do not retain a rich persistent hidden unary evidence layer after seed construction.

What minimal means for `Step_2+`:

- run the six frozen public mechanism-first detector families,
- allow only the bounded internal scoring needed to threshold those detectors, group them into claims, derive hypotheses, and build concrete seeds,
- keep exact composed-expression checks internal and compact,
- do not introduce a large persistent pair/triple analysis store in v1.

Allowed compact internal stats in minimal `Step_2+`:

- exact-support row count,
- supported-row count,
- excluded-row count,
- applicable-row count,
- lightweight bit-region or applicability summaries needed for detector thresholding,
- a small number of example rows needed to build deterministic matched / excluded examples.

### Frozen Minimal `Step_2+` Internal Compact Analysis Surface

V1 should use one compact internal record shape for bounded pair/triple checks rather than a large family of hidden analysis DTOs.

Suggested internal record shape:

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

Frozen field meanings:

- `analysis_id` is internal-only and stable only within one step run,
- `source_column_ids`, `target_column_id`, `operator_family`, and `arity` identify the bounded composition hypothesis being checked,
- `applicable_rows` are rows where the mechanism meaningfully applies,
- `supported_rows` are rows that satisfy the compact support rule for that mechanism check,
- `excluded_rows` are rows with strong contradiction,
- `exact_rows` are a strict subset capturing rows with exact full-row agreement,
- `applicable_bit_count`, `supported_bit_count`, and `exact_support_bit_count` are compact numeric summaries over the applicable region,
- `strongest_agreement_span` is an optional compact region summary rather than a full bitwise map,
- `matched_example_rows` and `excluded_example_rows` are row ids only and should stay small.

Frozen usage rules:

- these records may support detector thresholding, detector suppression, claim grouping, hypothesis derivation, seed generation, and later candidate-local evaluation,
- these records should not be rendered directly into public observation output,
- these records should stay ephemeral or at least phase-local rather than becoming a large persistent cross-phase store.

Frozen exclusions:

- no persistent near-row score vectors,
- no full per-bit truth tables attached to every internal record,
- no operator-by-operator scoreboards over a wide synthetic candidate inventory,
- no separate internal namespace that behaves like public `P*` but with richer hidden prose.

Recommended v1 coverage:

- instantiate this compact record only for frozen composition families from the active vocabulary,
- keep operand tuples bounded to visible pairs and visible triples only,
- prefer family-level records such as `xor`, `and`, `or`, `choice`, and `maj` rather than storing many redundant operator-shaped variants.

What minimal does not keep:

- broad persistent near-fit maps across many overlapping compositions,
- rich per-bit diagnostic traces that survive across phases,
- family-level internal evidence objects that materially outgrow the public observation contract,
- hidden candidate-ranking surfaces that dominate seed generation or deduction decisions.

Boundary rule:

- internal evidence may help seed-building and candidate evaluation,
- but public observation should still be explainable mainly through the frozen `P*`, `R*`, claim, hypothesis, and seed contracts,
- private analysis must not create a de facto second public evidence system.

Future expansion path:

- later versions may add broader unary ambiguity retention before pruning,
- later versions may add bounded pair/triple analysis DTOs with exact / near / contradiction summaries,
- later versions may add stronger internal mechanism-to-candidate fit summaries,
- later versions may add a richer ambiguity materialization policy in deduction,
- those upgrades should be captured as explicit expansions rather than silently widening the v1 contract.

Internally, the solver may still need an additional bounded composition-analysis layer even under this minimal policy.

For each visible pair/triple of columns, the solver can internally evaluate bounded compositions against `OUT` using the compact record above and keep only:

- applicable rows,
- supported rows,
- excluded rows,
- exact rows,
- compact bit-count summaries,
- one lightweight strongest-region summary,
- a very small number of example rows.

But those exact computed composition checks should stay internal to seed-building and candidate evaluation rather than becoming a new public evidence namespace.

Planning consequence:

- keep one public observation evidence namespace built around `P*` and `R*`,
- let `Step_1` `P*` remain unary-transformation-focused,
- let `Step_2+` `P*` become binary/ternary interaction-pattern-focused,
- keep exact composed-expression testing internal.

Planning consequence:

- later steps should not generate new unary wrappers over composite expressions,
- expressions like `NOT(AND(...))` or `SHL_k(CHOICE(...))` should not be part of the main candidate-growth vocabulary.

### Important Observation-Phase Rule

Do not leak candidate knowledge into observation synthesis.

The observation engine should never inspect:

- shown candidates,
- `is_on_formula`,
- eligible ids,
- materialization-role ids,
- candidate-local pattern bundles.

## 2. Procedural Candidate Engine

### Input

Consume a canonical candidate input object owned locally by the new solver. It should preserve the old role-blind candidate-phase boundary while targeting the standalone candidate contract frozen in `companion_spec.md`.

### Output

Emit the standalone candidate contract frozen in `companion_spec.md`.

### Job

Take observation synthesis plus candidate-local evidence and produce one structured evaluation for each shown candidate, preserving the shown candidate order.

### Existing Bridge Logic Already Present

The current code already contains part of the needed logic in `_attach_observation_refs_to_candidate(...)`.

That function already knows how to:

- look at candidate-local row support,
- map candidate base operators into the public `primary_family` / qualifier vocabulary,
- attach claim refs when evidence overlaps,
- attach hypothesis refs when family meaning and `parameter_hint` alignment support them.

This is a strong hint that the procedural candidate engine should not start from zero. It should likely extend this existing bridge logic into a fuller deterministic candidate evaluator.

### Suggested Deterministic Candidate Algorithm

For each shown candidate:

1. start from solver-produced `seed_refs`,
2. build a seed-closure observation set from those seeds rather than starting from free-floating public refs,
3. compute candidate-local support from `CP*` and `CR*`,
4. run bounded augmentation against already-public same-step claims and hypotheses,
5. keep extra `P*` and `R*` refs only when they belong to an attached public claim / hypothesis chain,
6. emit deterministic `observation_refs` and `candidate_refs`,
7. build matched and excluded examples,
8. write deterministic symbolic candidate fields.

### Frozen Candidate Attachment Policy

Core rule:

- candidate attachment should be seed-first, not candidate-first,
- candidate phase may strengthen already-public observation lineage,
- candidate phase may not invent brand-new public lineage that observation never exposed.

Frozen attachment ladder:

1. `seed_refs` are the primary lineage for every shown candidate.
2. Start candidate attachment from the union of those seeds' public `observation_refs`.
3. If a referenced seed carries a hypothesis, keep the anchor claim in the attachment closure as well.
4. Compute candidate-local `CP*` / `CR*` support and row behavior separately from public observation lineage.
5. Only then allow bounded augmentation against already-public same-step claims and hypotheses.

Bounded augmentation gates:

- same-step availability gate: a newly attached `C*`, `H*`, `P*`, or `R*` must already exist in the public observation output for that step,
- row-overlap gate: the claim or hypothesis must overlap the candidate's matched or excluded row behavior in a meaningful way,
- family-compatibility gate: attached hypotheses must remain compatible with the candidate's operator family,
- parameter-compatibility gate: attached hypotheses must remain compatible with any non-null `parameter_hint`,
- chain gate: additional `P*` / `R*` refs may only enter the candidate record through an attached claim / hypothesis chain rather than as free-floating public evidence.

Coverage-seed behavior:

- a coverage-seeded candidate still must keep non-empty `seed_refs`,
- it may legitimately end with empty `observation_refs` if no honest public attachment survives,
- candidate-local `CP*` / `CR*` refs may explain why the candidate stays plausible locally, but they must not be used to launder fake public `C*` / `H*` support.

Role of the old helper:

- `_attach_observation_refs_to_candidate(...)` is still the right conceptual seam to copy from,
- keep its row-overlap, operator-family, and parameter-compatibility ideas,
- do not keep any assumption that the candidate phase may create public observation lineage from scratch,
- do not keep any dependence on old eligible / contrast role language.

Deterministic emission direction:

- `seed_refs` should preserve the stable seed order from observation output,
- `observation_refs` should be deduped and rendered in stable grounded-id order,
- `candidate_refs` should remain local-only and be chosen by strongest local support with a stable id tie-break.

### Candidate Planning After Observation Finalization

The new solver should insert a candidate-planning stage between observation finalization and candidate evaluation.

Current target behavior:

1. start from the finalized public `candidate_seeds` already emitted in `ObservationOutput`,
2. canonicalize concrete seed expressions under the active v1 step rule set,
3. merge multiple seeds that descend to the same concrete shown candidate,
4. assign deterministic `candidate_id`, `label`, and shown order,
5. preserve stable seed lineage for every shown candidate,
6. feed that final shown set to the candidate evaluator.

This is the biggest architecture change relative to the old solver.

Important clarification:

- this is not a return to a wide synthetic negative vocabulary,
- it is a deterministic canonicalization and lineage-preserving planning stage over already-finalized public seeds,
- abstract hypotheses should not be materialized unless they become concrete expressions with non-trivial support.

### Unary Normalization And Search Vocabulary

The current planning direction is to normalize unary search to:

- `SHL_k`
- `SHR_k`
- `ROTL_k`
- `NOT`
- fused negated unary forms such as `NOT_SHL_k`, `NOT_SHR_k`, `NOT_ROTL_k`

`ROTR_k` should not be a separate primary family in the new solver. It can be normalized via `ROTR_k == ROTL_{8-k}` where useful.

### Binary/Ternary Candidate Growth

Observation can justify unary structure directly much better than exact binary/ternary formulas.

So the intended later-step flow is:

- observation extracts unary or composition-level mechanism clues from the visible trace,
- observation emits an exhaustive public seed set for the candidates that will be shown,
- private probing is allowed only as a hidden helper for discovering additional public mechanism facts,
- any still-unexplained must-show candidates should already have become explicit coverage seeds before `ObservationOutput` is emitted,
- candidate planning canonicalizes and merges those emitted seeds into the shown set,
- the candidate phase evaluates that planned set and does not introduce brand-new concrete candidates.

This avoids pretending that the public observation layer must either stay unary-only forever or jump straight to exact binary/ternary candidate-fit facts.

Best formula-blind CoT direction:

- keep `Step_2+` observation public evidence mechanism-first rather than operator-first when possible,
- use those mechanism-level `P*` records to support operator-family hypotheses,
- keep exact expression testing and ranking downstream.

Additional structural rule from the brute-force solver:

- unary search should not reopen after `Step_1`,
- `Step_2+` candidate growth should stay inside composition families rather than wrapping new unary transforms around composed expressions.

Canonicalization rule:

- preserve operand order for `CHOICE`,
- canonicalize operand order for commutative operators such as `XOR`, `AND`, `OR`, and `MAJ`.

### Candidate Engine Should Stay Role-Blind

The candidate engine should not know which candidates are mandatory frontier materializations, ambiguity materializations, or grounded rejections.

It should evaluate every shown candidate from the same perspective:

- what observation families it supports,
- where it matches strongly,
- where it fails or stays ambiguous,
- what kind of intermediate column it would expose if materialized.

### Candidate Summary Style

The deterministic outputs should probably mirror the current LLM contract semantically, even if the actual DTOs stay more symbolic and lighter on prose.

Good candidate summary ingredients:

- dominant supported observation family,
- best supporting local refs,
- main row matches,
- main exception rows,
- whether the candidate preserves a useful family or exposes a useful ambiguity-bearing intermediate.

### Critical Invariant

Candidate output must preserve the exact shown candidate order and identities.

This already matters because validator logic requires the candidate list to preserve the exact `(candidate_id, label, expression)` sequence.

## 3. Procedural Deduction Engine

### Current Old-Solver State vs New-Solver Decision

Old solver today:

- deduction input explicitly carries `eligible_candidate_ids`,
- deduction input may carry `non_eligible_contrast_candidate_id`,
- deduction output must return `materialized_candidate_ids` equal to the eligible ids in the same order,
- the public contract therefore expresses one materialized set plus at most one explicit contrast.

New-solver decision:

- deduction remains the first phase allowed to reason over materialization roles,
- the old single-contrast public contract should be removed,
- the new public deduction contract should express mandatory frontier materializations, grounded ambiguity materializations, and grounded rejections without leaking formula-role language.

### Input

Consume a canonical deduction input object owned locally by the new solver. It should preserve only the conceptual boundary that deduction is the first role-aware phase.

### Output

Emit the standalone grounded deduction contract frozen in `companion_spec.md`.

### Job

Explain the solver-owned materialization set in grounded terms while preserving the exact materialization contract required by the new solver.

### What Deduction Is And Is Not Doing

Deduction should not search for an unrelated set of materialized candidates.

In the old architecture it audits the shown set and returns the same eligible set. In the new solver, the broader idea remains the same, but the old single-contrast framing should likely be removed.

### Suggested Deterministic Deduction Algorithm

1. read the exact shown candidate set in shown order,
2. compute one per-candidate decision first,
3. materialize candidates that are mandatory for visible-trace coverage,
4. then materialize additional candidates only when they add distinct visible-trace value or preserve a still-grounded ambiguity set,
5. reject the remainder as row-failing, redundant, or weaker-than-alternatives,
6. build one or more materialization groups over the chosen candidates,
7. generate one joint symbolic justification explaining the chosen set together,
8. return the exact required `materialized_candidate_ids` and `rejected_candidate_ids`.

### Frozen Deduction Aggregation Policy

Core rule:

- deduction is still an audit of the shown candidate set rather than a fresh search step,
- the new solver should decide each shown candidate first, then explain the chosen materialization set as a grouped grounded decision,
- public deduction must stay formula-blind even if internal control flow still distinguishes mandatory coverage from exploratory ambiguity materialization.

Recommended decision order:

1. materialize a candidate if it is mandatory for visible-trace coverage,
2. otherwise materialize it if it exposes distinct visible-trace value not already provided by a stronger chosen candidate,
3. otherwise materialize it if it belongs to a real unresolved ambiguity set that still deserves exposure,
4. otherwise reject it.

Frozen public decision-basis interpretation:

- `strong_fit`: the candidate has the strongest grounded fit and low contradiction,
- `distinct_intermediate`: the candidate exposes a materially different useful next-step column,
- `useful_ambiguity`: the candidate remains a real unresolved alternative worth exposing,
- `row_failures`: the candidate loses because its contradictions are too strong,
- `redundant`: the candidate adds no meaningful new visible-trace value beyond stronger chosen candidates,
- `weaker_than_alternatives`: the candidate competes in the same local mechanism slot but is worse supported than another shown option.

Frozen dominance / redundancy direction:

- reject a candidate as `redundant` or `weaker_than_alternatives` when it expresses the same broad mechanism story or downstream role as a stronger chosen candidate,
- do not materialize an additional candidate merely because it is another plausible expression if it adds no new supported rows, no distinct visible-trace value, and no ambiguity worth preserving,
- preserve an additional candidate as `useful_ambiguity` when it still carries a distinct plausible mechanism story, materially different supported rows, or a distinct next-step comparison value.

### Frozen V1 Grounded Ambiguity Materialization Policy

Decision:

- the initial standalone solver should treat ambiguity materialization conservatively,
- preserve ambiguity only when it remains grounded after candidate evaluation,
- avoid flooding the visible trace with many near-duplicate alternatives in v1.

V1 ambiguity gates:

- a candidate may be materialized with `decision_basis = useful_ambiguity` only after failing the earlier mandatory-coverage and distinct-visible-trace checks,
- it must not be clearly contradicted or a clear row-failure case,
- it must belong to an unresolved ambiguity slot with at least one other non-rejected candidate,
- it must be non-dominated within that slot,
- it must still contribute either a distinct plausible mechanism story, materially different supported rows, or distinct next-step comparison value relative to the already chosen stronger candidate.

Frozen ambiguity-slot meaning:

- an ambiguity slot is a local competition among shown candidates trying to explain the same step target from substantially the same visible source tuple or downstream role,
- slot membership should be judged by overlapping source columns, overlapping matched-row core, and comparable public / candidate-local mechanism story,
- do not create a shared ambiguity slot merely because two candidates are both plausible in the same step.

Frozen dominance rule inside an ambiguity slot:

- candidate `A` dominates `B` when `A` has at least as strong grounded support, has a supported-row set that covers `B`'s supported-row core, has no worse excluded-row behavior, and tells the same broad mechanism story or downstream role,
- dominated candidates should be rejected as `redundant` or `weaker_than_alternatives` rather than preserved as ambiguity.

Frozen v1 cap:

- preserve at most two materialized candidates per unresolved ambiguity slot in the initial standalone cut,
- if more than two non-dominated candidates survive, keep the strongest two by grounded support, then by contradiction behavior, then by stable shown order.

Frozen public interpretation:

- the first surviving candidate in a slot should normally be materialized as `strong_fit` or `distinct_intermediate`,
- the second surviving candidate, if kept, should use `useful_ambiguity`,
- do not materialize a third near-duplicate alternative in v1 merely to document that several formulas remain possible.

Frozen meaning of distinct visible-trace value:

- a candidate has distinct visible-trace value when materializing it would expose a next-step column that is not behaviorally redundant with the already chosen materializations,
- behavioral redundancy here should be judged by visible truth-table behavior, grounded mechanism story, and next-step comparison usefulness rather than by symbolic expression difference alone.

Frozen materialization-group direction:

- build groups only after per-candidate decisions are fixed,
- prefer this deterministic group-construction order:
  1. singleton strongest-path groups,
  2. ambiguity-set groups,
  3. shared-mechanism-family groups,
  4. shared-visible-trace-value groups,
- every materialized candidate should belong to at least one group in the initial standalone cut,
- avoid groups that say nothing beyond the per-candidate decisions.

Frozen public justification direction:

- `candidate_decisions` should explain each candidate locally,
- `materialization_groups` should explain why subsets deserve to be kept together,
- the final `symbolic_justification` should explain the set as a whole rather than repeating every local decision.

### Revised Deduction Roles

The previous binary role model of just `eligible` vs `non_eligible_contrast` is too narrow for the new solver.

The cleaner planning direction is:

- `mandatory_coverage`
- `exploratory_materialize`
- `rejected`

These are internal solver roles only.

Important clarification:

- these internal roles are allowed for control flow inside the deterministic solver,
- they are not the desired public-facing proof vocabulary,
- Nemotron rewrite should receive grounded facts and relationships, not formula-role labels.

Reason:

- it preserves the conceptual difference between mandatory frontier coverage and ambiguity-driven exploratory materialization,
- it keeps deduction decisions cleaner internally,
- it avoids forcing the public-facing proof contract to talk in formula-role language.

### Good Deduction Explanation Content

The explanation can still be formula-blind even though deduction sees roles internally.

Important boundary:

- internal deduction may use eligibility-like concepts for control flow,
- the external grounded proof contract sent downstream to rewrite should not rely on formula-language labels,
- it should justify materialization only through truth-table behavior, public pattern evidence, internal candidate evidence, and resulting visible-trace value.

Example reasoning shape:

- the mandatory-coverage candidates jointly preserve the strongest visible transformation families,
- grounded ambiguity candidates expose useful alternative structure that may sharpen the next-step comparison,
- materializing all chosen candidates exposes new columns that the next step can compare directly,
- rejected candidates are weaker because their row failures or weaker evidence break the shared pattern story.

### Avoid This Style

The deduction engine should not say things like:

- "these are the on-formula candidates"
- "the oracle frontier requires materializing them"
- "the true formula needs both expressions"

It also does not need to emit polished prose. Lightweight symbolic or semi-symbolic justification is acceptable as long as the grounding is explicit and Nemotron can rewrite it into a teachable proof later.

## Phase-to-Phase Linkage Problem

The user explicitly highlighted the real hard part: how the new solver links the input and output of each phase.

That is correct. This is the core design problem.

## Required Link 1: Observation Input -> Observation Output

Need a deterministic method to convert raw pattern / relation evidence into reusable grouped claims, hypotheses, and concrete candidate seeds.

This requires:

- evidence grouping,
- ambiguity handling,
- singleton clue preservation,
- stable id generation,
- grounded example selection,
- step-aware seed production,
- later-step composition detection.

## Required Link 2: Observation Output -> Candidate Input/Output

Need a deterministic method to use observation output to shape the candidate set and then attach observation claims/hypotheses to each candidate without leaking role information.

This likely builds on:

- observation-generated concrete seeds,
- existing raw `observation_refs`,
- row-support overlap,
- operator-family compatibility,
- parameter-hint matching,
- candidate-local evidence selection.

The current `_attach_observation_refs_to_candidate(...)` function is already a partial implementation of the attachment part of this link, but not of the earlier candidate-set generation part.

## Required Link 3: Candidate Output -> Deduction Output

Need a deterministic method to transform individual candidate evaluations into one joint materialization explanation across mandatory frontier candidates, grounded ambiguity candidates, and grounded rejections.

This likely requires:

- extracting strongest evidence across eligible candidates,
- avoiding repetition,
- selecting concrete matched/excluded examples that justify the joint decision,
- explicitly separating materialized ambiguity candidates from grounded but weaker rejections.

## Required Link 4: Deduction Output -> Rewrite

Need the deterministic phase outputs to be rich enough that Nemotron rewrite still has good grounded content to compress and polish.

If the deterministic outputs are too shallow, rewrite quality will likely collapse even if the final rewrite call remains enabled.

## Where The Existing Runtime Already Helps

Several components already make this design easier.

### Full canonical evidence already exists

The old solver already demonstrates how to build full-fidelity canonical phase inputs before prompt compaction.

### Candidate-local evidence already exists

The old solver already demonstrates how candidate-local evidence bundles can include:

- candidate-local patterns,
- candidate-local relations,
- deterministic initial observation refs.

### Family-tag bridge already exists

The old solver already demonstrates helper logic for:

- operator-family normalization,
- parameter compatibility,
- row-based evidence overlap logic.

### Validators already define the target shapes

This is useful because the new solver can validate itself against the same contract surface, even if the copied implementation later diverges.

## Where The Existing Runtime Is Still Too Weak For The New Goal

The old `client=None` path is not enough.

It currently:

- skips the phase calls,
- leaves phase payloads empty,
- falls back to placeholder text,
- materializes eligible candidates deterministically,
- skips rewrite because rewrite currently depends on `client is not None`.

This is mechanically useful but architecturally too thin.

For the new solver we need the opposite:

- full phase payloads,
- full formula-blind phase logic,
- retained rewrite,
- step-aware candidate generation,
- composition-aware later-step observation,
- phase parity where useful and deliberate divergence where necessary.

## Candidate And Pattern Expansion Ideas

The user also raised a possible need to expand the number of candidates or patterns generated in the new solver.

That is plausible.

The LLM path needs prompt budgets, so it tolerates aggressive prompt-surface filtering. The procedural path does not have the same token-budget pressure in the first three phases.

## Observation-side expansion ideas

The procedural observation engine may benefit from using more evidence than the LLM prompt path currently shows.

Examples:

- more than the prompt-facing capped count of `same_position_slice_equality`
- more than the prompt-facing capped count of `inverted_shifted_slice_equality`
- all relevant `constant_region` entries when useful
- richer relation evidence than the compact prompt path includes

The canonical DTO path already preserves this information.

## Candidate-side expansion ideas

The procedural candidate engine may benefit from a wider internal set of candidate-local refs than the prompt-compacted LLM path currently presents.

That could include:

- more `CR2+` relation evidence during deterministic evaluation,
- additional candidate-local patterns that were previously hidden only for token reasons,
- potentially more detailed matched/excluded example selection.

## Frontier-side expansion ideas

The more delicate question is whether the new solver should widen the shown candidate set itself.

Possible options:

1. keep the same shown frontier shape as LLM mode,
2. keep the mandatory frontier but add grounded ambiguity candidates,
3. widen shown candidates further inside the new solver beyond the grounded ambiguity set,
4. widen only internal analysis while keeping emitted candidate lists unchanged.

The current direction is option 2.

Reason:

- it exposes the real ambiguity set that the final CoT should teach,
- it removes dependence on the old single-contrast abstraction,
- it stays bounded by concrete evidence rather than drifting into a synthetic wide negative vocabulary,
- it still avoids an uncontrolled explosion in shown candidates.

## Important Separation: Internal Analysis Width vs Emitted Contract Width

It is useful to distinguish two axes:

1. how much evidence the procedural engines inspect internally,
2. how much structured output they emit into the existing contract.

The earlier recommendation was to widen axis 1 first and keep axis 2 close to the old contract.

Current recommendation:

- widen axis 1 substantially,
- allow axis 2 to fork where the old deduction schema blocks grounded ambiguity-set materialization,
- keep DTOs structured and possibly symbolic rather than forcing them to carry polished prose.

## Rewrite Must Stay Implemented

The rewrite module to Nemotron should remain implemented in the new solver.

That means the intended pipeline is not:

- fully deterministic end to end

It is:

- deterministic phase reasoning for observation / candidate / deduction
- followed by optional rewrite for logprob reduction and final narrative polishing

### Frozen Rewrite Toggle Policy

Decision:

- rewrite should require an explicit toggle rather than running only because a client exists,
- the rewrite toggle should default to enabled,
- disabling rewrite is a supported normal mode for local procedural-only batch runs.

Operational rule:

- if rewrite is enabled and a compatible client exists, run rewrite,
- if rewrite is disabled, return the grounded procedural output without attempting rewrite,
- if rewrite is enabled but no compatible client exists, fail clearly or skip only under explicit caller-controlled policy rather than silently changing pipeline behavior.

Why this is the right default:

- local workflows may need to run the procedural reasoner over all examples without paying rewrite cost,
- cloud or submission workflows may still want rewrite on top of grounded procedural output,
- a real toggle is cleaner than treating `client is not None` as hidden policy.

This matters because the deterministic engines should optimize not only for local correctness, but also for producing grounded summaries that rewrite can improve effectively.

## Architectural Recommendation

The cleanest long-term architecture appears to be a separate solver package with phase-engine abstractions rather than a collection of `if client is None` fallbacks.

Conceptually:

- a shared pipeline builds phase inputs,
- seed planning finalizes public seeds before `ObservationOutput`,
- candidate planning sits between observation finalization and candidate evaluation,
- the chosen engine implementation produces phase outputs,
- validators or internal sanity checks confirm structure,
- grounded summaries and rewrite remain downstream and shared.

Possible high-level split:

- `pipeline.py`
- `observation_analyzer.py`
- `seed_planner.py`
- `candidate_planner.py`
- `candidate_evaluator.py`
- `deduction_planner.py`
- `composition_evidence.py`
- `grounding_builder.py`
- `rewrite_adapter.py`
- copied low-level utilities as needed

The exact filenames can be decided later. The key idea is the separation of responsibilities inside the new solver directory, with copied code rather than imports from the old package.

## Optional Architecture-Cleanup Split

One possible architecture-cleanup direction is to classify the old solver into durable domain layers versus orchestration layers that mainly encode historical solving strategy.

This is not a settled structure yet. It is an option to consider while designing the new solver package.

### Possible durable layers to preserve conceptually

These are the parts that still look like real problem-domain layers rather than artifacts of the current orchestration order.

1. expression and runtime core
   - parsing, normalization, canonicalization, operator semantics, and evaluation
   - likely source material: `expressions.py`, `formula.py`, `bit_ops.py`, `evaluator.py`
2. visible trace and state model
   - visible columns, materialized columns, step identity, grounded step/problem summaries
   - likely source material: parts of `step_state.py`
3. evidence extraction
   - unary pattern extraction, relation evidence, and later-step interaction-pattern extraction for binary/ternary behavior
   - likely source material: parts of `pattern_engine.py` and `evidence.py`
4. phase contracts
   - explicit observation / candidate / deduction / grounding / rewrite boundaries
   - likely source material: current schema and validator expectations, but with a likely deduction-schema fork in the new solver
5. grounding and rewrite surfaces
   - grounded step summaries, grounded problem summaries, rewrite input/output boundaries
   - likely source material: parts of grounding logic, `cot_renderer.py`, and rewrite prompt scaffolding
6. artifact persistence and replay
   - stable artifacts for debugging, comparison, and iteration

### Possible layers to redesign from scratch

These are the parts most tied to the current dependency order and most likely to carry opposite historical ideas into the new solver if preserved too literally.

1. main pipeline orchestrator
   - the old runtime is still built around `scheduler first, observation later`
2. candidate planning / shown-candidate shaping
   - the old candidate builder is heavily shaped by oracle frontier ownership and old negative-vocabulary assumptions
3. observation-to-candidate bridge
   - this should likely become an explicit first-class layer rather than a partially hidden attachment step
4. deduction role model
   - the old `eligible` / `non_eligible_contrast` framing is too narrow for the new solver goals
5. observation/candidate/deduction prompt-era plumbing
   - useful as reference, but likely the wrong backbone for a deterministic solver
6. no-LLM fallback behavior
   - the current `client=None` behavior is mechanically useful but should not define the new architecture

### Possible middle category: copy then refactor heavily

Some pieces may be worth copying because the underlying concepts are useful, while still expecting meaningful restructuring.

1. `step_state.py`
   - keep the idea, but split pure domain records from old scheduler-shaped records
2. `evidence.py`
   - keep useful dataclasses and builders, but likely separate unary observation evidence, later-step interaction-pattern evidence, candidate-local evidence, internal composition analysis, and cross-phase linking more clearly
3. `pattern_engine.py`
   - keep useful unary pattern logic, but avoid forcing all later-step reasoning through unary-style abstractions
4. `cot_renderer.py`
   - keep the grounded-summary-to-CoT idea, but remove degraded fallback wording assumptions
5. rewrite-related prompt code
   - keep the rewrite boundary, but do not let prompt-era design shape the deterministic phase engines

## Frozen V1 Copy/Promote Seams From The Old Solver

Decision:

- the old package should be treated as a source of reusable infrastructure rather than as an implementation to import wholesale,
- copy low-level and boundary-layer code into the new package, then adapt it locally,
- do not preserve old scheduler-owned candidate selection or old deduction-role semantics as architectural defaults.

Best direct copy candidates:

1. expression/runtime core
   - copy or closely mirror parsing, normalization, canonicalization, operator semantics, and evaluation helpers
   - strongest source material: `expressions.py`, `formula.py`, `bit_ops.py`, `evaluator.py`
2. stable step/candidate identity machinery
   - copy the useful parts of `step_state.py`, especially step identity and candidate/operator/source tracking
   - split pure domain records from old scheduler-shaped records after copying
3. prompt/rewrite scaffolding
   - copy `prompts.py` and adapt prompt payload builders to the new DTOs
   - preserve the rewrite boundary while decoupling it from old phase prompt assumptions
4. final rendering surface
   - copy `cot_renderer.py` almost as-is conceptually, then retarget it to the new grounded summary DTOs
5. validator structure
   - copy validator organization and invariant style, but fork the actual observation/candidate/deduction schemas

Best selective helper seams:

1. unary pattern extraction and pruning
   - copy ideas from `pattern_engine.py`, especially usefulness-first selection and contained-pattern suppression
   - keep this only for unary observation support; do not force later-step reasoning through the same representation
2. prompt projection / compaction helpers
   - copy the non-mutating prompt-projection / renderer helpers that reduce prompt size while preserving ids and grounding
3. grounded summary builders
   - copy the grounded-summary construction boundary from `generator_v2.py`, but retarget it to the new public contracts and grouped deduction output

Copy only as conceptual seam, not as code backbone:

1. `_attach_observation_refs_to_candidate(...)`
   - copy the overlap/family/parameter matching ideas,
   - do not preserve its old surrounding ownership assumptions,
   - promote only the reusable matching helpers into explicit shared utilities.
2. `generate_cot_v2(...)`
   - keep it as a reference map for phase boundaries, artifacts, and rewrite flow,
   - do not reuse its scheduler-first orchestration or its `client is None` fallback structure.

Do not preserve as defaults:

- `candidates.py` scheduler/frontier ownership,
- pre-observation shown-candidate construction,
- exact eligible-set deduction assumptions,
- prompt-era observation/candidate/deduction orchestration,
- old synthetic negative-vocabulary behavior as the primary ambiguity mechanism.

Concrete implementation takeaway:

- the new package should copy infrastructure for ids, expressions, validation style, prompt scaffolding, grounded summaries, and final rendering,
- the new package should implement observation-owned seeds, mechanism-first `Step_2+` evidence, seed-first candidate attachment, and grouped deduction materialization as genuinely new code.

### Possible cleaner package split

If this option is followed, one clean structure to evaluate would be:

- `core/`
- `state/`
- `evidence/`
- `observation/`
- `candidates/`
- `deduction/`
- `grounding/`
- `rewrite/`
- `artifacts/`

That package split is only a candidate architecture. The important idea is the separation between durable domain layers and disposable orchestration strategy.

## Suggested Self-Checks For Procedural Engines

Even if the new solver does not literally call the old JSON validators at every stage, its outputs should still satisfy similarly strict contract expectations.

Useful checks:

1. observation outputs always contain either at least one claim/hypothesis pair or an explicit coverage-only fallback with non-empty `candidate_seeds`,
2. every hypothesis is anchored to exactly one valid claim,
3. every claim and hypothesis only cites valid refs,
4. observation outputs produce or deterministically imply concrete candidate seeds,
5. candidate output preserves exact shown candidate order,
6. candidate output only cites allowed observation refs and candidate refs,
7. deduction returns exactly the required materialization ids in the exact required order,
8. no phase output references ids that were not available from its own inputs.

Additional contract direction:

- the new solver's standalone contracts should remain mostly structured and symbolic,
- polished narrative prose is optional in phase DTOs,
- Nemotron rewrite remains responsible for converting grounded symbolic records into a teachable final CoT.

## Main Risks

1. The procedural observation engine may end up too literal and emit weak one-pattern-per-claim outputs.
2. The observation engine may fail to produce strong later-step binary/ternary seeds unless the new interaction-pattern detectors are strong enough.
3. The candidate engine may fail to create convincing links between observation synthesis and candidate-local evidence.
4. The deduction engine may become repetitive or shallow if it just restates role groups without extracting a strong joint explanation.
5. If phase outputs are too shallow, rewrite quality will suffer even though rewrite stays enabled.
6. If the procedural engines accidentally use oracle-owned facts in summaries, the formula-blind goal is broken.
7. If the new solver tries to stay too tightly coupled to old files, architecture drift will become painful.

## Planning Status

- none of the major contract-shaping questions remain open in this planning note,
- the standalone public contracts, unary grouping, minimal evidence expansion, compact `Step_2+` internal surface, grounded ambiguity materialization policy, rewrite toggle policy, and v1 copy/promote seams are now all frozen at the planning level.

## Practical Next-Step Planning Direction

With the standalone public schemas and active v1 step rule set frozen in `companion_spec.md`, the next planning discussion should likely focus on implementation-facing internals rather than contract shape.

That discussion should probably settle:

1. exact module/file layout for the new standalone package,
2. the first code extraction sequence from the old repo,
3. the first validator and test slice to bring up.

## Copy Candidate files/modules From The Old Solver

The current best plan is to copy, then modify, the parts of the old solver that are structurally useful.

Likely copy candidates:

- formula parsing utilities,
- DAG representation helpers,
- evaluator / bit-operator execution helpers,
- unary pattern extraction logic,
- evidence dataclasses and rendering foundations,
- step-state dataclasses,
- grounded-summary and rewrite scaffolding,
- useful validation ideas.

Most concrete v1 copy list after code comparison:

- `step_state.py` pieces for step identity and candidate record identity,
- expression/runtime helpers from `expressions.py`, `formula.py`, `bit_ops.py`, and `evaluator.py`,
- unary-selection ideas from `pattern_engine.py`,
- prompt scaffolding from `prompts.py`,
- prompt projection/compaction helpers from `renderer.py`,
- final grounded CoT rendering ideas from `cot_renderer.py`,
- validator structure and invariant patterns from `validator.py`.

Likely redesign rather than preserve as-is:

- `generate_cot_v2(...)` orchestration,
- `candidates.py` frontier/shown-candidate ownership,
- candidate planning,
- later-step observation behavior,
- synthetic negative-vocabulary generation as the primary ambiguity mechanism,
- deduction role handling,
- any path that assumes observation only explains a pre-existing frontier.

## Working Conclusion

The new solver should be treated as a formula-blind phase-engine replacement architecture, not as a no-LLM fallback and not as a mode inside the old orchestrator.

The strongest current formulation is:

1. keep the current LLM solver unchanged,
2. keep the rewrite module implemented but toggleable,
3. build a separate solver rather than another mode,
4. copy useful old-solver code instead of importing old modules directly,
5. preserve the observation / candidate / deduction architecture at a high level,
6. preserve blind boundaries,
7. make observation step-aware and allow it to end with concrete candidate seeds,
8. let seed planning finalize both hypothesis-derived and fallback coverage seeds before `ObservationOutput`, then let candidate planning canonicalize those emitted seeds into the shown set,
9. add `Step_2+` interaction-pattern detectors for later binary/ternary-heavy steps,
10. revise deduction to materialize mandatory frontier candidates plus grounded ambiguity candidates under a forked grounded-proof schema,
11. keep phase DTOs structured and possibly symbolic rather than prose-heavy,
12. use rewrite afterward to reduce logprob and polish the grounded CoT.

That is currently the cleanest path toward a higher-quality formula-blind procedural solver.
