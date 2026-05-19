# Procedural CoT Reasoner Implementation Plan

## Purpose

This plan turns `diagnosis.md` into an implementation sequence for restoring the
old reasoner's pattern-discovery capacity inside the new
`procedural_cot_reasoner` architecture.

The key correction is not to add a second public target. The key correction is
to restore one public target invariant:

```text
Every public StepInput.columns["OUT"] is examples[*].output_value + ["?"].
```

Private-solver formula replay may compute intermediate values, choose a frontier,
and create coverage requirements. It must not expose private intermediate values
as public `OUT`, and it must not leak private formula-node labels such as `U1`,
`U2`, or `C1` into public phase inputs.

The starting problem contract is:

```text
examples[*].input_value  -> public IN rows
examples[*].output_value -> public OUT rows
target                   -> public target IN row
gold_answer              -> private target OUT / answer
chosen_formula           -> private solver artifact
```

The proof should be built step by step from the initial public `IN -> OUT`
trace. Private replay may suggest which candidates need extra attention, but
public reasoning must be based on direct public observations, candidate evidence,
and deductions over visible columns.

The evidence-first chain is a per-step public reasoning contract, not the whole
solver runtime:

```text
one public step:
visible trace
-> observation: public P*/R* evidence -> pattern claims -> hypotheses -> seeds
-> candidates: seeded expressions -> visible-trace candidate evidence
-> deduction: candidate evidence -> materialize / reject / defer
```

This document uses `R*` for the relation/evidence records named in the current
schema. If the implementation later renames these to `E*`, the same rule applies:
they are public evidence records, not private replay facts.

Private formula replay lives inside the private solver. The private solver is a
teacher, auditor, and fringe-pattern prober. It may point the public observation
layer toward a missed human-visible pattern, but that pattern must be translated
into recomputable public evidence before it can support a claim, hypothesis, or
non-coverage seed. If no honest public evidence can be found, the candidate
remains an explicit sparse coverage seed or is dropped when it is not required
for bounded frontier coverage.

## Target Architecture

Separate responsibilities by authority, not just by file name:

```text
runtime
  job lifecycle: load data, parse DTOs, configure the run, call the private solver,
  persist artifacts, and launch grounding/rewrite/reporting.

private_solver
  proof-construction loop: initialize/update the visible trace, replay the
  formula privately, audit the frontier, probe for missed public evidence,
  prepare public phase input DTOs, call each public layer, apply deduction
  outputs, and decide when to stop.

public observation layer
  DTO-in/DTO-out public evidence extraction. It sees only public visible-trace
  facts and emits P*/R* evidence, claims, hypotheses, and seeds.

public candidate layer
  DTO-in/DTO-out public candidate evidence collection. It sees finalized public
  seeds, the public observation context behind those seeds, public candidate
  expressions over visible columns, and the visible trace.

public deduction layer
  DTO-in/DTO-out public decision layer. It consumes candidate evidence and emits
  materialize/reject/defer decisions with public justifications.
```

There should be exactly one owner of this loop:

```text
observation -> candidates -> deduction -> update visible trace -> next step
```

That owner is the private solver, not the public layers and not a second step-loop
orchestrator. Runtime calls the private solver once for a problem/run; it should
not directly orchestrate individual observation/candidate/deduction phases.

## Non-Negotiable Invariants

1. Public `OUT` always means `examples[*].output_value + ["?"]`.
2. Observation always detects patterns against observed `OUT`.
3. Candidate evaluation always anchors candidate behavior to observed `OUT`, and may also compare candidates against visible `Col_N` and `Diff_Col_N_X_OUT` columns to collect complementarity, residual, slice-coverage, row-coverage, redundancy, and ambiguity evidence.
4. Deduction always explains materialization using observed-`OUT` evidence or honest coverage lineage.
5. Formula replay remains private-solver-only scaffolding.
6. Intermediate values may become visible only as old-style `Col_N` columns, never as private formula-replay aliases such as `U1`, `U2`, `C1`, or `C2`; public observation claim ids in the `C*` namespace remain valid.
7. Coverage seeds may be private in origin, but public outputs must not invent observation support for them.
8. Grounding and rewrite consume only public outputs.
9. No new `procedural_cot_reasoner` runtime, private-solver, or public-layer code should import or write through legacy `procedural_reasoner` paths.
10. Every visible `Col_N` should have a visible `Diff_Col_N_X_OUT` column computed against observed `OUT`.
11. The private solver is the only component that sequences public observation, candidate, and deduction phases inside the step loop.
12. Public layers never call the private solver, runtime, formula replay, grounding, rewrite, or each other.
13. Candidate input includes the public observation context behind finalized seeds: P*/R* evidence, claims, hypotheses, and seed lineage.
14. Grounding and rewrite run once per problem after the private solver finishes the step loop, not after each step.

## Source Documents

Use these documents in this order for this correction pass:

1. `plan/alignment_with_old_reasoner/implementation_plan.md`
2. `plan/alignment_with_old_reasoner/technical_implementation_checklist.md`
3. `plan/alignment_with_old_reasoner/diagnosis.md`
4. `plan/procedural_formula_blind_trace/companion_spec.md`
5. `plan/procedural_formula_blind_trace/architecture.md`
6. `plan/procedural_formula_blind_trace/full_correction_plan.md`
7. `plan/procedural_formula_blind_trace/investigation_runtime_plan.md`

This implementation plan intentionally overrides any older wording that permits
step-local intermediate `OUT` values in public phase inputs.

For build execution, use `technical_implementation_checklist.md` as the concrete
task checklist. It resolves the implementation-detail choices left implicit here,
including detector types, bit indexing, seed fallback policy, candidate evidence
features, private-solver loop behavior, grounding, rewrite, and regression tests.

## Layer Decoupling Requirements

Keep the package layers completely decoupled so each one can improve without
forcing changes in the others:

```text
runtime/*
  input: raw investigation rows, run config, model/client config, artifact paths
  output: loaded private problem DTOs, initialized run context, persisted artifacts,
          call into private_solver.solve(...)

private_solver/*
  input: private problem DTO, run context, public layer implementations/config
  output: public proof trace, public StepInput/phase DTO artifacts,
          private diagnostics, final visible trace

observation/*
  input: ObservationInputPublic containing current visible trace, public row
         metadata, public pattern/probe tasks, and honest coverage/probe context
         only when expressible as observable search instructions
  output: ObservationOutput with public P*/R* evidence, claims, hypotheses,
          and proposed seeds

seeds/*
  input: ObservationOutput draft plus honest coverage fallback requests prepared
         by the private solver
  output: ObservationOutput with finalized public candidate_seeds and preserved
          seed lineage

candidates/*
  input: CandidateInputPublic containing current visible trace, finalized public
         seeds, public observation context (P*/R* evidence, claims,
         hypotheses, and seed lineage), and candidate expressions over public
         columns only
  output: CandidateOutput plus candidate evidence assessments over observed OUT,
          visible Col_N columns, and Diff_Col_N_X_OUT columns

deduction/*
  input: DeductionInputPublic containing current visible trace, CandidateOutput,
         candidate evidence assessments, and seed lineage
  output: DeductionOutput with materialize/reject/defer decisions and public
          justifications

grounding/*
  input: complete public proof trace for one problem: all visible-trace
         snapshots, all ObservationOutput objects, all CandidateOutput objects,
         all DeductionOutput objects, and public run metadata
  output: one GroundedProblemSummary for the whole problem, containing ordered
          GroundedStepSummary entries from public outputs only

rewrite/*
  input: one GroundedProblemSummary, rewrite config, optional public prompt context
  output: one final text proof for the whole problem
```

Boundary rules:

1. Runtime may read raw data, `chosen_formula`, and `gold_answer`, but it should delegate formula-guided proof construction to the private solver.
2. Private solver may read `chosen_formula` and `gold_answer`; public phases must not.
3. Private solver emits only public phase input DTOs: public columns, example count, public pattern/probe tasks, public seeds, candidate records, candidate evidence, and honest coverage fallback lineage.
4. Observation must not inspect candidate plans, deductions, grounded summaries, rewrite output, private formula replay, or private frontier roles.
5. Candidate planning/evaluation must not inspect `chosen_formula`, `gold_answer`, private solver context, or private formula-node aliases.
6. Candidate evaluation may consume public observation context to preserve seed lineage and attach `P*`/`R*`/claim/hypothesis refs, but it must not mutate observation outputs or invent new observation evidence.
7. Candidate evaluation is a role-blind evidence collection layer. It may compare candidates to observed `OUT`, visible `Col_N` columns, and visible diff columns, but it must not consume hidden formula-role labels.
8. Deduction must consume candidate records, seed lineage, and candidate evidence only; it must not call back into runtime, private solver, or formula replay.
9. Public layers must not call each other. The private solver is the only phase orchestrator.
10. Grounding runs once per problem after the private solver finishes the step loop; it must summarize public proof outputs only and must not reconstruct hidden evidence or read private diagnostics.
11. Rewrite runs once per problem after grounding; it must consume the single grounded problem summary only and must not influence earlier trace construction.
12. No layer should import legacy `procedural_reasoner` modules; deterministic ideas must be ported into package-local modules behind stable contracts.

When improving a layer, preserve its public DTO contract or add a schema-versioned
field with tests. Do not reach across layers to compensate for missing evidence;
fix the producer layer that owns that evidence.

## Observation Public Pattern Recognition Contract

The main missing observation-layer capability is public pattern recognition. The
private solver may know the formula frontier, but public CoT cannot cite that
private knowledge. Observation must independently find or construct
human-readable, recomputable evidence from the current visible trace.

Observation owns this per-step subpipeline:

```text
visible trace -> public P*/R* evidence -> pattern claims -> hypotheses -> proposed seeds
```

This is not candidate evaluation and not deduction. Observation should not score
exact candidate expressions against `OUT`, decide materialization, compare to
`gold_answer`, or inspect private formula roles. It should only produce public
evidence, public claims, public hypotheses, and public seed proposals.

There are two distinct public recognizers. They must not be collapsed into one
generic recognizer.

### Step 1 Unary Public Recognizer

Step 1 starts from the raw public problem evidence:

```text
IN  = examples[*].input_value + [target]
OUT = examples[*].output_value + [?]
```

The Step 1 recognizer inspects only public `IN -> OUT` visible example rows. It
does not inspect private formula replay values, private formula-node aliases,
already-materialized `Col_N` columns, diff columns, candidate expressions, or the
hidden `gold_answer`.

Its job is to expose unary evidence that a human could notice from the original
examples, including:

```text
same-position slice equality
shifted slice equality
inverted shifted slice equality
constant or near-constant bit regions
support rows
excluded rows
source bit ranges
target bit ranges
slice width
transform kind
operation hint
usefulness score
```

Step 1 recognizer mechanics must be explicit and deterministic:

```text
for each visible example row only:
  read source bits from IN
  read target bits from observed OUT

for each slice width, preferably 5 down to 1:
  for each source bit range in IN with that width:
    for each target bit range in OUT with that width:
      test same-slice equality:
        IN[source_range] == OUT[target_range]
      test inverted-slice equality:
        NOT(IN[source_range]) == OUT[target_range]
      record support rows and excluded rows for each transform kind

for same-position evidence:
  source_range and target_range have the same bit positions

for shifted-slice evidence:
  source_range and target_range differ by a stable offset

for inverted shifted-slice evidence:
  NOT(source_range) matches a shifted target_range

for constant-region evidence:
  target bits are always or nearly always 0/1 on supported rows

emit a public P*/R* record when support and usefulness thresholds pass
```

Concrete Step 1 detector outputs should look like public observations, not
candidate scorecards:

```text
P1 same_slice_equality:
  source_column_ids = ["IN"]
  target_column_id = "OUT"
  source_range = b7..b4
  target_range = b7..b4
  supported_rows = [...]
  excluded_rows = [...]

P2 shifted_slice_equality:
  source_column_ids = ["IN"]
  target_column_id = "OUT"
  source_range = b7..b4
  target_range = b3..b0
  supported_rows = [...]
  excluded_rows = [...]

P3 inverted_shifted_slice_equality:
  source_column_ids = ["IN"]
  target_column_id = "OUT"
  source_range = b3..b1
  target_range = b6..b4
  supported_rows = [...]
  excluded_rows = [...]
```

The Step 1 recognizer should then rank and select records by:

```text
support row count
slice width
target priority for OUT
low excluded-row count
whether the pattern implies a recognizable unary family
whether a wider selected pattern contains a narrower weaker pattern
deterministic source/target/range tie-breakers
```

The recognizer may infer operation hints from the public slice evidence, but the
hint is not a private formula assertion:

```text
right-shift-like if high IN bits repeatedly appear in low OUT bits
left-shift-like if low IN bits repeatedly appear in high OUT bits
rotate-like if multiple shifted slices suggest wraparound movement
invert-like if NOT(source bits) repeatedly matches OUT bits
constant-like if OUT regions are stably 0 or 1
```

For `01e395d0`, Step 1 public recognition should be able to expose evidence like:

```text
NOT(IN b3..b1) maps to OUT b6..b4 on all visible examples
IN b7..b4 maps to OUT b3..b0 on a supported subset of rows
other shifted/inverted slice regularities with explicit support and exclusions
```

That evidence should then become public `P*`/`R*` records, pattern claims,
operation hypotheses, and proposed seeds. The goal is that unary frontier
candidates are supported by public evidence whenever possible:

```text
SHR_4(IN)
ROTL_3(IN)
NOT_SHL_7(IN)
NOT_ROTL_3(IN) or similar contrasts when public evidence supports them
```

Private formula replay may ask the private solver to probe for obscure unary
patterns, but the probe result must be translated into public recomputable
`P*`/`R*` evidence before it supports a claim, hypothesis, or hypothesis-derived
seed. If no honest public evidence is found, the candidate may only enter as an
explicit sparse coverage fallback seed, with no invented observation support.

Implementation ownership:

```text
observation/slice_patterns.py      # Step 1 unary public recognizer
observation/analyzer.py            # invokes Step 1 recognizer for unary steps
observation/unary_grouping.py      # groups compatible unary P*/R* evidence
observation/claim_builder.py       # converts unary evidence into claims/hypotheses/seeds
seeds/planner.py                   # finalizes seeds and appends honest coverage fallback
```

Step 1 recognizer tests must prove:

```text
input DTO contains only IN and observed OUT
recognizer emits public unary P*/R* evidence from IN -> OUT
support/exclusion rows are stable and deterministic
evidence can produce claims, hypotheses, and seeds before candidate evaluation
coverage fallback is not needed for every interesting unary candidate
no private formula alias, hidden intermediate target, or gold_answer appears
```

### Step 2+ Composition Public Recognizer

Step 2+ starts from an expanded public visible trace:

```text
IN
OUT = examples[*].output_value + [?]
Col_N columns materialized by earlier deduction
Diff_Col_N_X_OUT columns for every visible Col_N
```

The Step 2+ recognizer is composition-only and mechanism-first. It should not use
the broad Step 1 unary slice recognizer as its main evidence mechanism. Later
steps reason over interactions among visible columns and observed `OUT`.

The frozen Step 2+ public detector families are:

```text
conditional_follow_pattern
conditional_invert_pattern
conditional_force_zero_pattern
conditional_force_one_pattern
selector_split_pattern
consensus_pattern
```

Step 2+ detector mechanics must also be explicit and deterministic. Each detector
operates only over visible example rows, public source columns, public bit
positions, and observed `OUT`:

```text
allowed source columns:
  Col_N columns materialized by previous deduction
  Diff_Col_N_X_OUT columns when the detector is explicitly residual-aware
  IN only when a configured detector family allows returning to the raw input

target column:
  OUT = examples[*].output_value + [?]

for each visible row:
  ignore the target row because OUT is ? there

for each bit position b0..b7:
  compare source-column bits and OUT bit
  accumulate support rows, excluded rows, matched examples, excluded examples

emit a public DetectorRecord / RelationRecord when the detector passes support,
applicability, and exclusion thresholds
```

The intended detector families work as follows:

```text
conditional_follow_pattern
  Inputs: condition column Col_i, reference column Col_j, condition bit value 0 or 1.
  Test: on rows/bits where Col_i bit equals the condition value, OUT bit tends to equal Col_j bit.
  Public meaning: under this visible condition, OUT follows another visible column.
  Example text: when Col_i is 0, OUT tends to follow Col_j.

conditional_invert_pattern
  Inputs: condition column Col_i, reference column Col_j, condition bit value 0 or 1.
  Test: on rows/bits where Col_i bit equals the condition value, OUT bit tends to equal NOT(Col_j bit).
  Public meaning: under this visible condition, OUT inverts another visible column.
  Example text: when Col_i is 1, OUT tends to invert Col_j.

conditional_force_zero_pattern
  Inputs: condition column Col_i, condition bit value 0 or 1.
  Test: on rows/bits where Col_i bit equals the condition value, OUT bit tends to be 0.
  Public meaning: the condition suppresses or masks OUT bits to zero.
  Example text: when Col_i is 1, OUT is frequently forced to 0.

conditional_force_one_pattern
  Inputs: condition column Col_i, condition bit value 0 or 1.
  Test: on rows/bits where Col_i bit equals the condition value, OUT bit tends to be 1.
  Public meaning: the condition forces or fills OUT bits to one.
  Example text: when Col_i is 0, OUT is frequently forced to 1.

selector_split_pattern
  Inputs: selector column Col_s, true-source column Col_t, false-source column Col_f.
  Test: when selector bit is 1, OUT follows Col_t; when selector bit is 0, OUT follows Col_f.
  Public meaning: one visible column appears to choose between two other visible columns.
  Example text: Col_s behaves like a selector between Col_t and Col_f.

consensus_pattern
  Inputs: two or three visible source columns.
  Test: on rows/bits where a majority or agreement exists among the sources, OUT follows that agreed bit.
  Public meaning: OUT tends to follow visible agreement between sources.
  Example text: when Col_i and Col_j agree, OUT tends to follow their consensus.
```

Each Step 2+ detector record must include enough public evidence for the next
subpipeline stage:

```text
pattern_id
pattern_type
source_column_ids
target_column_id = "OUT"
condition_column_id / selector_column_id when applicable
reference_column_id or branch source ids when applicable
supported_rows
excluded_rows
matched_examples
excluded_examples
relationship_text
mechanism_hint
```

Step 2+ detector bundles then become interaction claims and operation hypotheses:

```text
conditional follow + conditional invert over the same two columns
  -> xor-like hypothesis
  -> seed XOR(Col_i,Col_j)

conditional force-one / force-zero with source preservation
  -> or-like or and-like masking hypothesis
  -> seed OR(Col_i,Col_j) or AND(Col_i,Col_j)

selector split
  -> choice-like hypothesis
  -> seed CHOICE(Col_s,Col_t,Col_f)

consensus pattern
  -> majority-like hypothesis
  -> seed MAJ(Col_i,Col_j,Col_k)
```

Those hypotheses and seeds must cite the public detector records. They must not
cite private formula replay, private node ids, or hidden intermediate targets.

These detectors should emit public `P*`/`R*` evidence such as:

```text
when Col_i = 0, OUT tends to follow Col_j
when Col_i = 1, OUT tends to invert relative to Col_j
when Col_i controls a selector split, OUT follows Col_j on one branch and Col_k on the other
when two visible columns agree, OUT tends to follow their consensus
when one visible column is fixed, another visible column explains the remaining OUT behavior
```

For `01e395d0`, after Step 1 has materialized public unary components, Step 2+
recognition should find mechanism evidence over columns such as:

```text
Col_2 = NOT_SHL_7(IN)
Col_3 = ROTL_3(IN)
OUT = observed problem output
```

and use that evidence to support composition hypotheses and seeds such as:

```text
XOR-like interaction between Col_3 and Col_2
Seed: XOR(Col_3,Col_2)
```

Step 2+ observation must not emit candidate-fit scorecards. These are candidate
layer facts, not observation facts:

```text
forbidden in observation: XOR(Col_3,Col_2) matches Row_1 and Row_5 exactly
allowed in candidates: XOR(Col_3,Col_2) matches Row_1 and Row_5 exactly and leaves lower-bit residuals
```

Implementation ownership:

```text
observation/detectors.py           # frozen Step 2+ mechanism detector families
observation/claim_builder.py       # detector bundles -> interaction claims/hypotheses/seeds
observation/analyzer.py            # invokes Step 2+ recognizer for composition steps
seeds/planner.py                   # finalizes seeds and appends honest coverage fallback
```

Step 2+ recognizer tests must prove:

```text
input DTO contains observed OUT plus public Col_N/diff columns only
detectors operate against observed OUT, not hidden intermediate targets
detectors emit mechanism-first P*/R* evidence
composition claims/hypotheses/seeds can be produced from detector evidence
observation artifacts do not contain candidate-shaped exact-fit scorecards
candidate seeds descend from public hypotheses when possible
coverage seeds remain honest sparse fallback when public mechanisms are weak
```

### Public Recognizer Failure Modes To Guard Against

The implementation is wrong if any of these happen:

```text
Step 1 evidence comes from private unary formula replay instead of public IN -> OUT
Step 1 uses step-local intermediate OUT as target
Step 2+ uses broad unary slice extraction as its main composition recognizer
Step 2+ observation says exact candidate-fit facts that belong to candidates
candidate planning invents seeds that did not come from observation or coverage fallback
coverage fallback seeds are presented as if public observation supported them
public layers see U*/private C* aliases, hidden intermediate targets, chosen_formula, or gold_answer
```

## Current Code Hotspots

The current code does not yet have the target `private_solver/` boundary. Today,
some private-solver responsibilities are spread across runtime and pipeline code.
The correction can be staged: first fix the public DTO semantics where the code
currently constructs them, then move phase orchestration and private audit into a
dedicated private solver boundary.

Target private-solver modules can be introduced incrementally:

```text
private_solver/solver.py              # solve() and the only step loop
private_solver/formula_replay.py      # private formula execution
private_solver/frontier_audit.py      # expected frontier, probes, coverage fallback
private_solver/public_input_builder.py
private_solver/trace_updater.py
private_solver/stop_conditions.py
```

The minimal target-semantics correction should touch current runtime construction
and tests first:

```text
runtime/visible_trace.py
pipeline.py
tests/test_runtime_adapter.py
tests/test_runtime_executor.py
tests/test_e2e.py
```

The following modules are downstream consumers. They are not required to fix the
public `OUT` invariant, but they become relevant for later old-reasoner quality
alignment after the private solver exposes observed `OUT`, `Col_N`, and
`Diff_Col_N_X_OUT` correctly through public DTOs:

```text
observation/analyzer.py
observation/unary_grouping.py
observation/detectors.py
observation/claim_builder.py
candidates/planner.py
candidates/evaluator.py
candidates/local_evidence.py
candidates/plan.py
deduction/planner.py
grounding/builder.py
contracts/schemas.py
```

Useful legacy reference modules:

```text
references/tonghuikang/procedural_reasoner/pattern_engine.py
references/tonghuikang/procedural_reasoner/candidates.py
references/tonghuikang/procedural_reasoner/generator_v2.py
```

Do not import legacy modules from the new package runtime, private solver, or
public layers. Reuse by porting or rewriting the relevant deterministic ideas
into package-local modules.

## Phase 0: Add Guardrail Tests For The Public OUT Invariant

### Objective

Lock down the intended behavior before touching current runtime/private-solver
construction.

### Files

```text
tests/test_runtime_adapter.py
tests/test_runtime_executor.py
tests/test_e2e.py
```

### Required Tests

Add tests that build public step inputs for problem `01e395d0` or an equivalent
small fixture and assert:

```text
Step_1.columns["OUT"] == examples[*].output_value + ["?"]
Step_2.columns["OUT"] == examples[*].output_value + ["?"]
Step_3.columns["OUT"] == examples[*].output_value + ["?"]
```

For `01e395d0`, Step 1 and Step 2 must no longer have:

```text
Step_1 OUT = SHR_4(IN)
Step_2 OUT = XOR(U2,U3)
```

Add an assertion that any materialized intermediate values appear only under
old-style public columns such as `Col_1`, `Col_2`, and `Col_3`, never under
private formula-node labels such as `U1`, `U2`, `U3`, or `C1`.

Add an assertion that each visible `Col_N` has a corresponding
`Diff_Col_N_X_OUT` column whose value is `XOR(Col_N, OUT)` on every visible
example row.

### Acceptance Criteria

The new tests fail against current code for the right reason: public `OUT` is
being overwritten by intermediate values.

## Phase 1: Fix Private-Solver Visible Trace Construction

### Objective

Make private-solver formula replay stop overwriting public `OUT`.

### Primary File

```text
runtime/visible_trace.py
```

### Current Problem

`build_visible_trace` currently does this:

```text
Step_1 OUT = first unary materialization if unary materializations exist
Step_2+ OUT = current composition-node result
```

That is the regression source.

### Required Change

Compute the observed output column once:

```python
observed_out_values = outputs + ["?"]
```

Pass `observed_out_values` into every step builder.

Public columns must follow this shape:

```python
columns = {
    "IN": inputs,
    "OUT": observed_out_values,
    # old-style public materialized columns
    "Col_1": col_1_values,
    "Diff_Col_1_X_OUT": diff_col_1_values,
}
```

### Step 1 Construction

Step 1 should expose:

```text
IN
OUT = observed problem output
```

It may add no intermediate columns initially, unless a later implementation
needs a public source column that is already legitimately visible.

Coverage requirements should still include all formula-frontier unary
expressions needed for later steps:

```text
SHR_4(IN)
ROTL_3(IN)
NOT_SHL_7(IN)
```

The first unary materialization must not receive special target status.

### Step 2+ Construction

Step 2+ should expose:

```text
IN
OUT = observed problem output
already materialized Col_N source columns needed by this composition
Diff_Col_N_X_OUT for each visible Col_N
```

For `01e395d0`, once Step 1 has materialized the unary components, Step 2 should
be shaped like the old public trace model:

```text
IN
OUT = observed problem output
Col_1 = SHR_4(IN)
Diff_Col_1_X_OUT = XOR(Col_1,OUT)
Col_2 = NOT_SHL_7(IN)
Diff_Col_2_X_OUT = XOR(Col_2,OUT)
Col_3 = ROTL_3(IN)
Diff_Col_3_X_OUT = XOR(Col_3,OUT)
```

and Step 3 should be shaped like:

```text
IN
OUT = observed problem output
Col_1 = SHR_4(IN)
Diff_Col_1_X_OUT = XOR(Col_1,OUT)
Col_2 = NOT_SHL_7(IN)
Diff_Col_2_X_OUT = XOR(Col_2,OUT)
Col_3 = ROTL_3(IN)
Diff_Col_3_X_OUT = XOR(Col_3,OUT)
Col_4 = XOR(Col_3,Col_2)
Diff_Col_4_X_OUT = XOR(Col_4,OUT)
```

The current `U*` / `C*` labels may remain in private-solver maps, but they must
not appear in public `StepInput.columns`, public candidate expressions, or
grounded summaries. Public candidate expressions should use `Col_N`, for
example `XOR(Col_3,Col_2)` rather than `XOR(U2,U3)`.

If the current static request construction cannot know actual future deduction
outputs yet, the private solver may use private formula replay to create a
provisional old-style materialization order for trace construction. That
provisional mapping must still cross the public boundary only as `Col_N` and
`Diff_Col_N_X_OUT`.

This is a compatibility compromise, not the desired long-term ownership model.
The cleaner implementation is an incremental trace driver owned by the private
solver:

```text
build Step_1 from IN/OUT
run observation/candidate/deduction
append only the Col_N values that deduction materialized
build Step_2 from IN/OUT plus those public Col_N/diff columns
repeat until the trace reaches the answer step
```

The incremental driver belongs inside the private solver. It must not let
observation, candidates, deduction, grounding, or rewrite call into formula
replay. Those public phases should continue to consume only their declared DTO
inputs.

### Private Frontier Audit And Coverage Fallback

The desired normal path is that all current on-formula frontier candidates are
already supported by public evidence before candidate planning:

```text
P*/R* evidence -> pattern_claims -> operation_hypotheses -> hypothesis_derived seeds
```

Coverage requirements remain valid only as fallback private-to-public frontier
hints:

```text
expression
operator
arity
source_column_ids
```

They should represent candidates that still need to be shown when the public
evidence layer could not honestly support them. They are not primary evidence,
not public targets, and not facts the CoT may explain as if they were observed.

Before emitting a coverage seed, private replay may probe for obscure or fringe
patterns that are still human-visible in the current public trace. Any such
pattern must be translated into public `P*` / `R*` records and rerun through the
normal observation-to-seed path. If that translation fails, keep the candidate as
an honest sparse coverage seed or omit it if it is not required for bounded
frontier coverage.

### Pattern Records

Stop building Step 1 unary pattern records from the first unary materialization
as if it were a target mapping to `OUT`.

Until old-style pattern extraction is implemented, Step 1 should either:

```text
emit no synthetic pattern_records
```

or:

```text
emit only pattern_records that were actually computed against observed OUT
```

Do not emit `right-by-4 slice movement` as public evidence unless it is evidence
from `IN` to observed `OUT`.

There is currently no runtime `_composition_pattern_record()` equivalent for
binary or ternary operators. Do not add a formula-replay-based composition
pattern record as part of the runtime invariant fix. Composition evidence should
remain public and mechanism-detector-derived. Do not use old unary slice-pattern
extraction as the Step 2+ observation strategy.

### Acceptance Criteria

The Phase 0 guardrail tests pass.

The run artifact `steps/Step_1/input.json` for `01e395d0` shows observed `OUT`, not
`SHR_4(IN)`.

The run artifact `steps/Step_2/input.json` shows observed `OUT`, not `XOR(U2,U3)`.

No run artifact uses `U*` or `C*` as public column ids. Public intermediate
columns are `Col_N`, with matching `Diff_Col_N_X_OUT` columns.

## Phase 2: Implement Step-1 Observed-OUT Unary Pattern Extraction

### Objective

Restore the old reasoner's Step-1 ability to expose unary bit-slice evidence
against observed `OUT`, without leaking private formula replay.

This phase is Step-1/unary-only. It does not define the Step 2+ evidence system.
Step 2+ remains composition-only and mechanism-first under the frozen detector
families from `research.md`.

### New File

Prefer adding:

```text
observation/slice_patterns.py
```

### Legacy Reference

Port the deterministic concepts from:

```text
references/tonghuikang/procedural_reasoner/pattern_engine.py
```

### Required Step-1 Extractor Behavior

The extractor should inspect the public `IN` column and observed `OUT` over
visible example rows. It should produce unary `P*` / `R*` evidence records for:

```text
same-position slice equality
shifted slice equality
inverted shifted slice equality
support rows
excluded rows
source bit range
target bit range
width
transform kind
operation hint
score
```

It should run over:

```text
IN -> OUT
```

It should not target intermediate values, materialized `Col_N` columns, or
candidate expressions in this phase. Later-step `Col_N` columns are handled by
the Step 2+ composition detector system, not by broad unary-style slice
extraction.

### Selection Policy

Use deterministic filtering similar to the old engine:

```text
minimum support: at least 2 visible rows
width priority: wider slices before narrower slices
target priority: patterns targeting OUT are always eligible
deduplicate contained weaker patterns when a stronger pattern covers them
sort by score, then deterministic source/target/range keys
```

Keep the first implementation conservative. The goal is to restore signal, not
to exactly clone every old heuristic.

This is a copy/adapt seam from the old `pattern_engine.py`, not a runtime import.
Port the useful unary extraction, usefulness scoring, and contained-pattern
suppression ideas into the new package so the layers remain decoupled.

### Public Record Translation

Translate selected slice patterns into existing `DetectorRecord` payloads or add
a new allowed detector pattern type if needed.

Current `DetectorPatternType` does not include explicit slice-equality names.
Two implementation options are acceptable:

```text
Option A: extend DetectorPatternType with slice record kinds.
Option B: represent them as DetectorRecord records with existing type only if the text is honest and tests confirm no semantic confusion.
```

Preferred Option A:

```python
DetectorPatternType = Literal[
    ...,
    "same_slice_equality",
    "shifted_slice_equality",
    "inverted_shifted_slice_equality",
]
```

### Tests

Add tests that assert `01e395d0` Step 1 observation can emit evidence equivalent
to:

```text
NOT(IN b3..b1) -> OUT b6..b4, supported by all visible rows
IN b7..b4 -> OUT b3..b0, supported by a subset of rows
```

Do not require exact old ids. Require stable content and support/exclusion row
sets.

### Acceptance Criteria

Step 1 observation no longer depends on formula-frontier coverage to produce all
interesting seeds.

Step 1 observation output contains observed-`OUT` unary slice evidence before
candidate evaluation runs.

## Phase 3: Convert Step-1 Unary Evidence Into Claims, Hypotheses, And Seeds

### Objective

Make Step-1 observation produce useful unary hypotheses and candidate seeds from
observed-`OUT` unary slice evidence.

### Files

```text
observation/analyzer.py
observation/unary_grouping.py
observation/claim_builder.py
seeds/planner.py
```

### Step 1 Behavior

Step 1 should combine two sources of candidate seeds:

```text
public slice-derived hypotheses against observed OUT
honest coverage fallback seeds from private formula frontier, only when public evidence fails
```

For `01e395d0`, Step 1 should be able to emit or retain:

```text
SHR_4(IN)
ROTL_3(IN)
NOT_SHL_7(IN)
NOT_ROTL_3(IN) as contrast when supported by observed-OUT evidence
```

The target behavior is that every on-formula unary frontier candidate is backed
by public pattern evidence, pattern claims, and hypotheses. Coverage seeds are
allowed, but they are a last-resort fallback, not the normal way to include the
formula frontier.

The observation layer should also emit genuine ambiguous or contrast seeds when
they arise from public evidence, even if they are not on the private formula.
Those contrast seeds should be hypothesis-derived when supported by public
claims, not added later by candidate planning.

### Step 2+ Boundary

Step 2+ is not driven by this unary slice-evidence path. It should use
composition detectors against observed `OUT`. Because source columns are visible
intermediates and `OUT` is the observed problem output, detectors should describe
mechanism-first interaction evidence rather than exact intermediate equality.

Public Step 2+ observation may say things like:

```text
when Col_i = 0, OUT tends to follow Col_j
when Col_i = 1, OUT tends to invert relative to Col_j
when selector-like Col_i is 1, OUT tends to follow Col_j, otherwise Col_k
```

Public Step 2+ observation must not say candidate-fit scorecard facts such as
`XOR(Col_3,Col_2) matches rows 1 and 5 exactly`. Exact expression checks and
partial match summaries belong in candidate evaluation, not observation.

### Seed Rules

Maintain existing ownership:

```text
observation/analyzer.py returns ObservationAnalysis with proposed seeds
seeds/planner.py is the only owner of final ObservationOutput.candidate_seeds
```

Do not let candidate planning add public seeds after observation finalization.

### Acceptance Criteria

Step 1 observation for `01e395d0` contains observed-`OUT` claims with matched and
excluded examples.

Step 1 candidate seeds include all private frontier unary components required by
the formula. The preferred route is public hypothesis-derived support for each
one; coverage-only support is acceptable only as an honest fallback and must not
pretend to have public evidence.

## Phase 4: Add Visible-Trace Candidate Evidence Features

### Objective

Make candidate evaluation explain useful partial candidates instead of reducing
them to full-row pass/fail. Candidate evaluation is its own role-blind evidence
collection layer: it should gather evidence for deduction from observed `OUT`,
already materialized `Col_N` columns, and `Diff_Col_N_X_OUT` residual columns.

### Files

```text
candidates/evaluator.py
candidates/local_evidence.py
candidates/plan.py
contracts/schemas.py
```

### CandidateFitAssessment Changes

Extend candidate evidence assessments with observed-`OUT` and visible-trace
evidence features. These assessments are public evidence products: deduction uses
them for decisions and grounding preserves the useful summaries. They may be
stored inside `CandidateOutput` or as a separate `CandidateEvidenceOutput`, but
they should not be a private-only sidecar that grounding cannot see.

```python
exact_rows: tuple[str, ...]
near_rows: tuple[str, ...]
excluded_rows: tuple[str, ...]
matching_bit_count: int
total_bit_count: int
best_contiguous_match_width: int
summed_contiguous_match_width: int
row_diff_values: tuple[str, ...]
stable_matching_slices: tuple[...]
complements_columns: tuple[str, ...]
redundant_with_columns: tuple[str, ...]
residual_reduction_summary: str | None
observed_out_target_marker: str | None
candidate_target_value: str | None
```

Do not compare `candidate_target_value` to `gold_answer` inside the public
candidate layer. It is the candidate's value on the public target input row, not
proof of correctness by itself.

### Public CandidateRecord Changes

Current `CandidateRecord` already has:

```text
matched_rows
excluded_rows
matched_examples
excluded_examples
symbolic_relation
fit_explanation
materialization_value
```

Use these fields better before adding schema. Public explanations should mention
partial structure, for example:

```text
matches OUT exactly on Row_1 and Row_5 and preserves OUT b7..b4 on all rows
```

If existing fields are insufficient, add conservative fields:

```python
near_rows: list[str]
partial_match_summary: str
residual_summary: str
```

Only add fields if grounding and validators are updated in the same phase.

### Feature Computation

Against observed `OUT`, compute for each visible row:

```text
candidate_value
out_value
xor diff
exact row match
hamming distance
longest contiguous equal-bit block
total equal bits
matching bit ranges
```

Across rows, compute:

```text
stable bit ranges that match observed OUT frequently or universally
rows with distance <= 1
rows with distance <= 2
largest and summed zero-diff blocks
```

Against visible `Col_N` and `Diff_Col_N_X_OUT` columns, compute compact evidence
for:

```text
whether the candidate complements an existing column by covering rows or bits it misses
whether the candidate duplicates an existing column and adds little value
whether the candidate explains one slice while a materialized column explains another
whether the candidate solves examples where an existing materialized column fails
whether the candidate reduces a visible residual diff against OUT
whether the candidate creates a distinct useful visible-trace value for deduction
```

### Fit Classification

Replace the current exact-row-only classification with a richer private class:

```text
strong_fit: exact all visible rows
useful_partial: stable observed-OUT bit evidence or exact/near row evidence
weak_partial: some evidence but dominated by alternatives
contrast: retained as useful comparison
row_failures: no meaningful observed-OUT evidence and no honest coverage fallback lineage
```

Public `DecisionBasis` may need extension later, but do not leak private class
names directly unless they are part of public deduction language.

### Acceptance Criteria

For `01e395d0`, candidate evaluation should not describe `ROTL_3(IN)`,
`SHR_4(IN)`, or `XOR(Col_3,Col_2)` only as full-row failures when they explain
stable parts of observed `OUT`, complement already visible columns, or reduce
visible residuals.

Candidate output should contain matched examples, excluded examples, and partial
fit explanations with concrete row or bit evidence.

## Phase 5: Broaden Candidate Planning Without Breaking Seed Ownership

### Objective

Show a richer but bounded candidate frontier.

### Files

```text
candidates/planner.py
seeds/planner.py
observation/claim_builder.py
```

### Constraint

Candidate planning must still consume finalized public seeds. It should not
invent public seeds after `ObservationOutput` is emitted.

Therefore broadening belongs mostly in observation and seed planning, not in
candidate planning.

### Candidate Set Policy

For each step, include:

```text
all on-formula frontier candidates, preferably as hypothesis-derived seeds
all hypothesis-derived seeds above evidence threshold
at most one or two deterministic contrast seeds per mechanism slot
coverage seeds only for still-unsupported required frontier candidates
```

Contrast seeds must be represented honestly:

```text
seed_kind = "hypothesis_derived" if supported by public evidence
seed_kind = "coverage" only if required by coverage
observation_refs = [] or minimal honest refs when no public support exists
```

Private formula replay may audit this seed set and ask whether each current
on-formula frontier candidate has public seed lineage. It should not be the
normal source of public explanation. If replay surfaces an obscure visible
pattern that public detectors missed, translate that pattern into public evidence
before creating a hypothesis-derived seed; otherwise use coverage fallback.

### Ordering Policy

Candidate order should be deterministic:

```text
public evidence strength first
honest sparse coverage fallbacks next
contrast candidates last
tie-break by normalized expression
```

If existing `candidate_id` ordering depends on seed id order, assign seed ids in
that deterministic order during seed planning.

### Acceptance Criteria

Step 2 for `01e395d0` no longer emits only one candidate when there is useful
contrast evidence.

Candidate count remains bounded and deterministic.

## Phase 6: Update Deduction To Materialize Useful Components

### Objective

Make deduction preserve useful partials while keeping observed-`OUT` explanations
honest.

### Files

```text
deduction/planner.py
deduction/ambiguity.py
deduction/trace_value.py
contracts/schemas.py
contracts/validator.py
```

### Decision Policy

Deduction should materialize a candidate if any of these hold:

```text
it exactly matches observed OUT
it has strong stable observed-OUT partial evidence
it reduces residual complexity relative to already materialized columns
it is a bounded useful ambiguity or contrast needed for a truthful explanation
it is an honest coverage fallback that must remain visible despite limited public support
```

Deduction should reject a candidate if:

```text
it is redundant with a stronger materialized candidate
it has no meaningful observed-OUT evidence and has no honest coverage fallback lineage
it exceeds the ambiguity cap for its slot
it is weaker than same-slot alternatives under deterministic dominance
```

### DecisionBasis Updates

Current public basis values are:

```text
strong_fit
distinct_intermediate
useful_ambiguity
row_failures
redundant
weaker_than_alternatives
```

Consider adding only if the public schema needs them:

```text
sparse_coverage_fallback
useful_observed_out_partial
residual_reduction
contrast_evidence
```

Do not expose `on_formula`, `eligible`, or private formula-node roles in public
deduction records. If a coverage-only candidate is materialized, the public
explanation should say it is retained as sparse bounded coverage, not that it is
part of the hidden formula.

If new basis values are added, update:

```text
contracts/schemas.py
contracts/validator.py
tests/test_contracts.py
tests/test_deduction.py
grounding/builder.py
rewrite/prompts.py if it enumerates basis meanings
```

### Public Justification Rules

Materialization justifications should say whether a candidate is:

```text
an observed-output match
a useful component explaining stable bits or rows of observed OUT
a sparse coverage fallback retained for later comparison
a contrast candidate retained to show why an alternative is weaker
```

Avoid generic text like:

```text
needed to preserve visible-trace coverage
```

unless the candidate really has only coverage lineage.

### Acceptance Criteria

For `01e395d0`, Step 1 deduction can materialize useful components such as:

```text
SHR_4(IN)
ROTL_3(IN)
NOT_SHL_7(IN)
```

with honest explanations that they are components, not exact final answers.

Step 2 deduction can explain why:

```text
XOR(Col_3,Col_2)
```

is useful relative to observed `OUT`, including exact rows, stable bit regions, and
remaining residuals.

## Phase 7: Build One Problem-Level Grounded Summary

### Objective

Ensure rewrite receives the evidence needed to produce good reasoning without
inventing facts. Grounding runs once after the private solver completes the full
step loop for one problem; it is not a per-step phase and it must not feed back
into observation, candidates, or deduction.

### Files

```text
contracts/schemas.py
grounding/builder.py
rewrite/prompts.py
tests/test_grounding.py
tests/test_rewrite.py
```

### Grounding Input

Grounding should consume one complete public proof trace:

```text
all visible-trace snapshots
all ObservationOutputFinal objects
all CandidateOutput objects
all public candidate evidence assessments
all DeductionOutput objects
public problem/run metadata
public final answer record derived from the materialized public proof path
```

It must not consume private solver diagnostics, `gold_answer` comparisons,
private formula-node ids, private probe failures, or hidden intermediate targets.

### Required Grounded Content

The single `GroundedProblemSummary` should preserve ordered step entries with:

```text
matched examples
excluded examples
near examples if added
exception analysis
implication for search or next composition
candidate partial-match summaries
residual summaries
materialized column ids or expressions
coverage lineage for coverage-only candidates
contrast candidates and why they were weaker
public final answer path
```

### Minimal Schema Strategy

Before adding many new dataclasses, first enrich existing grounded strings using
public fields already present on observation, candidate, and deduction outputs.

If new fields are required, add them conservatively:

```python
GroundedObservation.matched_examples_summary
GroundedObservation.excluded_examples_summary
GroundedCandidateSummary.partial_match_summary
GroundedCandidateSummary.residual_summary
GroundedCandidateSummary.materialization_value
```

Update validators and tests in the same phase.

### Acceptance Criteria

`grounded_problem_summary.json` for `01e395d0` is produced once for the whole
problem and should no longer read like a list of exact intermediate
verifications.

It should include concrete evidence such as:

```text
which rows match
which rows fail
which bit regions are stable
what residual remains
why a materialized candidate is useful for later composition
```

## Phase 8: Problem-Level Rewrite Prompt Alignment

### Objective

Make the optional rewrite consume the single problem-level grounded summary
without changing phase decisions. Rewrite runs once per problem after grounding;
it is not part of the private solver step loop.

### Files

```text
rewrite/prompts.py
rewrite/adapter.py
tests/test_rewrite.py
```

### Prompt Rules

The prompt should instruct the rewriter to:

```text
use only grounded public facts
preserve all ids and candidate decisions
explain candidates as components when they are components
mention exceptions and residuals honestly
never claim intermediate values were public targets
preserve final answer exactly
do not add evidence that is absent from GroundedProblemSummary
```

### Acceptance Criteria

Rewrite output for `01e395d0` mentions observed `OUT` reasoning throughout and does
not say Step 1 solved `SHR_4(IN)` as its target.

## Phase 9: Artifact-Level Regression Run

### Objective

Verify the whole pipeline on the concrete regression case.

### Inputs

Use the same problem and run shape as the diagnosis:

```text
problem id: 01e395d0
target input: 11010100
final answer: 01011101
formula: OR(SHR4(IN),XOR(ROTL3(IN),NOT(SHL7(IN))))
```

### Artifact Assertions

Inspect generated artifacts under:

```text
references/tonghuikang/procedural_cot_reasoner/.tmp/procedural-cot-reasoner/
```

Required artifact properties:

```text
steps/Step_1/input.json has OUT equal examples[*].output_value + [?]
steps/Step_2/input.json has OUT equal examples[*].output_value + [?]
steps/Step_3/input.json has OUT equal examples[*].output_value + [?]
steps/Step_1/observation.json contains observed-OUT unary slice evidence
steps/Step_2/observation.json contains mechanism-first detector evidence, not exact candidate-fit scorecards
steps/Step_1/candidate_output.json contains partial evidence, not only failures
steps/Step_1/deduction.json materializes useful components honestly
steps/Step_2/candidate_output.json has more than a single exact intermediate verification when contrast evidence exists
grounded_problem_summary.json preserves examples, exceptions, and residuals
final answer remains 01011101
```

## Phase 10: Broader Regression Tests

### Objective

Make sure the fix generalizes beyond `01e395d0`.

### Test Categories

Add or update tests for:

```text
pure unary final formulas
multi-unary plus composition formulas
composition-only formulas
formulas with repeated equivalent subexpressions
formulas where a coverage seed has no public support
cases with no useful slice evidence
cases with multiple same-slot candidates
rewrite disabled
rewrite enabled with fake client
```

### Expected Behavior

Pure unary formulas still have public `OUT` as observed output and may exact-match
the unary candidate because the unary candidate is actually the learned example transformation.

Multi-step formulas never expose non-final intermediates as `OUT`.

Coverage-only candidates are allowed, but their public records remain honest
about limited evidence.

## Implementation Order Summary

Use this order to protect the core invariant first while moving toward the clean
architecture:

1. Add failing public-`OUT` guardrail tests.
2. Establish a private-solver boundary for the step loop, even if it initially wraps existing runtime/pipeline functions.
3. Patch current visible-trace construction so every public `OUT` is observed `OUT`.
4. Remove or disable synthetic intermediate-target pattern records.
5. Move phase sequencing toward the private solver: public layers receive DTOs and never call each other.
6. Implement the Step 1 unary public recognizer by porting observed-`OUT` unary slice pattern extraction into `observation/slice_patterns.py`.
7. Wire Step-1 unary slice patterns into observation claims, hypotheses, and seeds.
8. Implement the Step 2+ composition public recognizer by ensuring mechanism detectors operate against observed `OUT` with visible intermediate source columns.
9. Add candidate observed-`OUT`, visible-column complementarity, redundancy, ambiguity, and residual evidence features.
10. Keep seed planning observation-owned: finalized public seeds include hypothesis-derived seeds plus honest coverage fallback seeds before candidate planning.
11. Update deduction materialization policy for useful components, residual reducers, honest coverage fallbacks, and bounded ambiguity/contrast components.
12. Build one problem-level grounded summary from the complete public proof trace.
13. Align the problem-level rewrite prompt.
14. Run focused artifact regression on `01e395d0`.
15. Add broader regression tests.

## Suggested Test Commands

From the repository root, use package-local test targets first:

```text
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_runtime_adapter.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_observation.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_candidates.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_deduction.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_grounding.py
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests/test_e2e.py
```

Then run the package test suite:

```text
uv run --frozen pytest references/tonghuikang/procedural_cot_reasoner/tests
```

Run formatting and linting only on touched Python files:

```text
uv run --frozen ruff format <touched files>
uv run --frozen ruff check <touched files>
```

## Risk Register

### Risk: Step 1 Emits Too Many Slice Patterns

Mitigation:

```text
cap selected slice patterns per source/target pair
prefer wider and higher-support patterns
deduplicate contained patterns
```

### Risk: Step 2+ Observation Reverts To Candidate-Fit Claims

Mitigation:

```text
keep Step 2+ public P* records mechanism-first
use only conditional follow/invert/force, selector, and consensus detector families
put exact expression matches, near rows, and residual summaries in candidate evaluation
add tests that observation artifacts do not contain candidate-shaped scorecards
```

### Risk: Coverage Seeds Look Like Invented Evidence

Mitigation:

```text
preserve seed_kind="coverage"
allow empty observation_refs
make candidate and deduction text explicitly say coverage lineage when needed
```

### Risk: Deduction Materializes Too Many Partials

Mitigation:

```text
keep MAX_AMBIGUITY_PER_SLOT
rank by observed-OUT evidence strength
require either coverage or stable partial evidence
reject dominated same-slot candidates
```

### Risk: Grounded Summaries Become Too Large

Mitigation:

```text
keep full row sets as ids
select only small deterministic witness examples
summarize residuals compactly
```

### Risk: Rewrite Reintroduces Unsupported Claims

Mitigation:

```text
prompt explicitly forbids invention
tests use fake client output checks where practical
fallback renderer should expose grounded evidence directly
```

## Definition Of Done

The correction is complete when all of these are true:

1. Every generated public `StepInput.columns["OUT"]` is `examples[*].output_value + ["?"]`.
2. Private-solver formula replay never exposes an intermediate target as public `OUT`.
3. `01e395d0` Step 1 observation contains observed-`OUT` unary slice evidence.
4. `01e395d0` Step 1 candidate and deduction phases preserve useful components instead of rejecting them only as row failures.
5. `01e395d0` Step 2 observation contains mechanism-first interaction evidence, while candidate output contains observed-`OUT` partial/residual evidence for `XOR(Col_3,Col_2)`.
6. Grounded summaries include examples, exceptions, residuals, and component-use explanations.
7. The final answer for `01e395d0` remains `01011101`.
8. Package tests pass with the targeted commands above.
9. No public artifact describes an intermediate value as `OUT`; even single-step formulas use the observed example output column as `OUT`.
10. No public artifact exposes private `U*` or `C*` formula-node labels.
11. Every visible public `Col_N` has a corresponding `Diff_Col_N_X_OUT` column.
12. Runtime owns job lifecycle, while the private solver owns the only observation/candidate/deduction step loop.
13. Public observation, candidate, and deduction layers can run from their public input DTOs without private solver context.
14. Candidate inputs include public observation context and seed lineage, not just seeds.
15. Grounding and rewrite each run once per problem after the private solver completes the step loop.
16. Step 1 and Step 2+ public pattern recognizers have focused tests proving they emit public P*/R* evidence before candidate evaluation.
