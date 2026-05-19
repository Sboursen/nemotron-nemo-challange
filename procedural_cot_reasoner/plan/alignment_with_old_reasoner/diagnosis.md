# Procedural CoT Reasoner Regression Diagnosis

## Scope

This diagnosis compares the new `procedural_cot_reasoner` against the old
`procedural_reasoner` on problem `01e395d0`, focusing only on the visible
inputs and outputs of the observation, candidate, and deduction phases.

The old run has a step 3 validation error. That error is ignored here by design;
the useful comparison is old steps 1 and 2 versus the new three-step trace.

## Compared Artifacts

New run:

```text
references/tonghuikang/procedural_cot_reasoner/.tmp/procedural-cot-reasoner/ollama-nemotron-20260518T230537Z-01e395d0
```

Old run:

```text
references/tonghuikang/procedural_reasoner/.tmp/procedural-reasoner-v2/20260519_105100
```

Important new-run files:

```text
request.json
grounded_problem_summary.json
steps/Step_1/input.json
steps/Step_1/observation.json
steps/Step_1/candidate_output.json
steps/Step_1/deduction.json
steps/Step_2/input.json
steps/Step_2/observation.json
steps/Step_2/candidate_output.json
steps/Step_2/deduction.json
steps/Step_3/input.json
steps/Step_3/observation.json
steps/Step_3/candidate_output.json
steps/Step_3/deduction.json
```

Important old-run files:

```text
01e395d0/result.json
01e395d0/error.json
01e395d0/step_01_Step_1/semantic_state.json
01e395d0/step_01_Step_1/observation_response.json
01e395d0/step_01_Step_1/candidate_response.json
01e395d0/step_01_Step_1/deduction_response.json
01e395d0/step_02_Step_2/semantic_state.json
01e395d0/step_02_Step_2/observation_response.json
01e395d0/step_02_Step_2/candidate_response.json
01e395d0/step_02_Step_2/deduction_response.json
```

## Executive Diagnosis

The new reasoner regressed because it changed the reasoning objective and the
evidence surface.

The old `procedural_reasoner` keeps comparing intermediate candidates against
the original observed problem `OUT` column. This exposes partial matches,
slice-level structure, residuals, near rows, exceptions, and useful contrast
candidates. The old system can therefore explain why a candidate is useful even
when it is not yet the final answer for the target row.

The new `procedural_cot_reasoner` currently lets private trace construction
replace public `OUT` with a pre-solved step-local intermediate target.
That makes the intended subexpression an exact 8/8 row match and makes most
other candidates look like complete failures. As a result, observation,
candidate evaluation, deduction, and grounded summaries collapse into generic
exact-fit statements such as "visible-trace coverage" and "strong_fit".

The corrected invariant is stricter than merely adding another evidence channel:
public `OUT` must always mean the original observed example outputs from the
problem input, with `?` on the target row. Intermediate formula values may be
computed privately to construct the trace and frontier, but they must not become
public `OUT`.

This is not primarily an LLM quality regression. It is a pipeline and evidence
model regression.

## Ground Truth Formula

Both systems converge around the same final formula:

```text
OR(SHR4(IN),XOR(ROTL3(IN),NOT(SHL7(IN))))
```

For the target input:

```text
IN = 11010100
answer = 01011101
```

The old run fails later because of a step 3 validation issue, not because its
steps 1 and 2 lack useful reasoning evidence.

## Source Problem Contract

The entry point for the runtime is a row from:

```text
references/tonghuikang/investigations/bit_manipulation/problems.jsonl
```

Each investigation row separates observed examples, target input, hidden answer,
and solver-owned formula metadata:

```text
examples[*].input_value  -> public IN rows
examples[*].output_value -> public OUT rows
target                   -> public target IN row
gold_answer              -> private target OUT / answer
chosen_formula           -> private solver artifact
```

Therefore every public trace step should start from the same problem evidence:

```text
IN  = examples[*].input_value + [target]
OUT = examples[*].output_value + [?]
```

The purpose of `procedural_cot_reasoner` is not to expose formula replay. The
purpose is to construct a step-by-step visible proof from this initial `IN ->
OUT` evidence surface by adding public `Col_N` and `Diff_Col_N_X_OUT` columns
only after they have been selected for materialization.

The desired reasoning flow is evidence-first for each public reasoning step, not
for the whole solver runtime:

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

Private formula replay is allowed only inside the private solver. The private
solver acts as teacher, auditor, and fringe-pattern prober. It may point the
system toward an obscure on-formula candidate or a missed human-visible pattern,
but that discovery must be translated into public, recomputable evidence before
it can support a claim, hypothesis, or hypothesis-derived seed. If no honest
public evidence can be found, the candidate must remain an explicit sparse
coverage seed or be dropped when it is not needed for bounded frontier coverage.

## Missing Public Pattern Recognition

The central missing capability is not just better candidate ranking or better
rewrite. The public observation layer is missing the pattern-recognition work
needed to produce strong `P*`/`R*` evidence before candidates and deduction run.

The private solver may know the formula frontier, but public CoT can only cite
human-readable evidence from the visible trace. Therefore observation must own:

```text
visible trace -> public P*/R* evidence -> pattern claims -> hypotheses -> proposed seeds
```

There are two different public recognition problems, and they should not be
implemented as one generic recognizer.

### Step 1 Missing Recognizer: Unary `IN -> OUT` Evidence

Step 1 should start with only:

```text
IN  = examples[*].input_value + [target]
OUT = examples[*].output_value + [?]
```

The missing Step 1 recognizer must inspect public `IN -> OUT` visible examples
and extract unary evidence such as:

```text
same-position slice equality
shifted slice equality
inverted shifted slice equality
constant or near-constant bit regions
support rows
excluded rows
source bit ranges
target bit ranges
operation hints
usefulness scores
```

Mechanically, the Step 1 recognizer should scan public bits like this:

```text
for each visible example row:
  compare IN bits to observed OUT bits

for each slice width:
  for each IN source bit range:
    for each OUT target bit range:
      test IN[source_range] == OUT[target_range]
      test NOT(IN[source_range]) == OUT[target_range]
      collect supported rows and excluded rows

classify records as:
  same-position slice equality when source and target ranges align
  shifted slice equality when ranges differ by a stable offset
  inverted shifted slice equality when NOT(source range) matches target range
  constant-region evidence when OUT bits are stably 0 or 1

score and select records by support, width, low exclusions, target priority,
operation usefulness, and deterministic tie-breakers
```

The output should be public `P*`/`R*` evidence records with:

```text
source_column_ids = ["IN"]
target_column_id = "OUT"
source bit range
target bit range
supported_rows
excluded_rows
matched_examples
excluded_examples
relationship_text
operation_hint
```

On `01e395d0`, this is the evidence family the old reasoner used to notice facts
like:

```text
NOT(IN b3..b1) maps to OUT b6..b4 on all visible rows
IN b7..b4 maps to OUT b3..b0 on a supported subset of rows
```

Those public patterns are what should lead to claims, hypotheses, and seeds for
unary candidates such as:

```text
SHR_4(IN)
ROTL_3(IN)
NOT_SHL_7(IN)
NOT_ROTL_3(IN) as a supported contrast when appropriate
```

The current new reasoner instead gives Step 1 a synthetic or formula-derived
hint around the first unary materialization. That is not enough: it makes
`SHR_4(IN)` look exact against a private intermediate target and leaves the other
important unary components with little or no public evidence.

Private formula replay may ask the private solver to probe for obscure unary
patterns, but any result must become public `P*`/`R*` evidence over `IN -> OUT`
before it can support a claim, hypothesis, or hypothesis-derived seed. Otherwise
the candidate must stay an honest sparse coverage fallback or be omitted if not
required.

### Step 2+ Missing Recognizer: Composition Mechanism Evidence

Step 2+ should start from an expanded public visible trace:

```text
IN
OUT = examples[*].output_value + [?]
Col_N materialized by earlier deduction
Diff_Col_N_X_OUT for each visible Col_N
```

The missing Step 2+ recognizer is not broad unary slice extraction. It is
composition-aware mechanism recognition over visible columns and observed `OUT`.
The intended detector families are:

```text
conditional_follow_pattern
conditional_invert_pattern
conditional_force_zero_pattern
conditional_force_one_pattern
selector_split_pattern
consensus_pattern
```

Mechanically, Step 2+ detectors should scan only public visible columns and
observed `OUT`:

```text
for each visible example row:
  ignore target row because OUT is ?

for each bit position b0..b7:
  read public source bits from Col_N and allowed Diff_Col_N_X_OUT columns
  read target bit from observed OUT
  evaluate each mechanism family
  collect supported rows, excluded rows, matched examples, and excluded examples
```

The detector families mean:

```text
conditional_follow_pattern
  when condition column bit has value 0/1, OUT tends to equal a reference column bit

conditional_invert_pattern
  when condition column bit has value 0/1, OUT tends to equal NOT(reference column bit)

conditional_force_zero_pattern
  when condition column bit has value 0/1, OUT tends to be 0

conditional_force_one_pattern
  when condition column bit has value 0/1, OUT tends to be 1

selector_split_pattern
  selector bit chooses whether OUT follows one visible source or another

consensus_pattern
  when visible source columns agree or form a majority, OUT tends to follow that agreed bit
```

Each Step 2+ detector should emit public records with:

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

Detector bundles then become composition claims and hypotheses:

```text
conditional follow + conditional invert -> xor-like hypothesis -> XOR seed
force-one / force-zero with preservation -> or-like or and-like hypothesis -> OR/AND seed
selector split -> choice-like hypothesis -> CHOICE seed
consensus -> majority-like hypothesis -> MAJ seed
```

These detectors should emit public facts like:

```text
when Col_i = 0, OUT tends to follow Col_j
when Col_i = 1, OUT tends to invert relative to Col_j
when Col_i selects a branch, OUT follows Col_j on one branch and Col_k on the other
when two visible columns agree, OUT tends to follow their consensus
```

For `01e395d0`, once Step 1 has materialized public unary columns, this recognizer
should produce mechanism evidence that can support an interaction hypothesis and
seed such as:

```text
XOR-like interaction between Col_3 and Col_2
Seed: XOR(Col_3,Col_2)
```

Observation must not report candidate-fit scorecards such as:

```text
XOR(Col_3,Col_2) matches Row_1 and Row_5 exactly.
```

That belongs to candidate evaluation. Observation should report mechanism
evidence; candidate evaluation should evaluate exact rows, partial matches,
residuals, complementarity, and redundancy.

### Why This Matters

Without these public recognizers, the private solver can still surface the right
formula-frontier candidates, but the public layers will not have honest evidence
to explain them. The result is the current failure mode:

```text
coverage seeds with sparse or empty observation refs
candidate evaluation dominated by exact intermediate-target checks
deduction justifications like visible-trace coverage / strong_fit
grounded summaries that read like private formula verification
```

With these recognizers, the normal path becomes:

```text
public pattern recognition -> P*/R* evidence -> claims -> hypotheses -> seeds
```

Coverage fallback remains available, but it is no longer the normal mechanism for
getting important formula-frontier candidates into the public proof.

## New Reasoner Trace

### Request Shape

The new `request.json` already contains the solver-owned decomposition:

```text
final_formula = OR(SHR4(IN),XOR(ROTL3(IN),NOT(SHL7(IN))))
final_answer = 01011101
target_input = 11010100
target_value = 01011101
rewrite_config.enabled = true
```

The important point is that each step is not asked to reason directly against
the observed `examples[*].output_value` problem column. Instead, early steps
receive formula-replay intermediate targets.

### New Step 1

Step 1 columns use `OUT = SHR_4(IN)`, not the observed problem `OUT` from the
examples.

The input contains:

```text
columns: IN, OUT
OUT: exact SHR_4(IN) values on visible rows
coverage_requirements: ROTL_3(IN), NOT_SHL_7(IN)
pattern_records: one right-by-4 slice movement record
```

Observation emits four seeds:

```text
S1 = SHR_4(IN)
S2 = ROTL_4(IN)
S3 = ROTL_3(IN)
S4 = NOT_SHL_7(IN)
```

Candidate evaluation then compares those expressions against the step-local
`OUT`, which is already `SHR_4(IN)`:

```text
SHR_4(IN): exact match on all visible rows
ROTL_4(IN): row failures
ROTL_3(IN): row failures
NOT_SHL_7(IN): row failures
```

Deduction materializes only `SHR_4(IN)` and rejects the others as row failures.
The result is technically correct for the intermediate step but weak as
reasoning evidence for the final task.

### New Step 2

Step 2 columns use `OUT = XOR(U2,U3)`, with:

```text
U2 = ROTL3(IN)
U3 = NOT(SHL7(IN))
```

These `U2` and `U3` names are current runtime formula-replay aliases. They are
part of the observed regression, not the desired public trace vocabulary. In an
old-reasoner-aligned trace, the same values would be exposed only after
materialization as public `Col_N` columns with corresponding
`Diff_Col_N_X_OUT` columns.

There are no pattern records. The observation phase derives only one candidate
seed:

```text
XOR(U2,U3)
```

Candidate evaluation has only that candidate to evaluate, and it is an exact
match against the step-local `OUT`. Deduction therefore has no meaningful
alternative or contrast to discuss.

This identifies a major bottleneck before deduction: Step 2 candidate planning
receives or creates only one expression.

### New Step 3

Step 3 combines the previous step outputs:

```text
C1 = XOR(ROTL3(IN),NOT(SHL7(IN)))
U1 = SHR4(IN)
OUT = observed problem output
coverage_requirement = OR(U1,C1)
```

Again, `C1` and `U1` here are private formula-structure aliases leaking into the
public step shape. Public composition should be expressed over materialized
columns such as `OR(Col_1,Col_4)`, not over `OR(U1,C1)`.

This is the only step where `OUT` is the original observed output column, but by
then the earlier phases have already compressed the reasoning into exact
intermediate results. The system has not preserved the old-style evidence
explaining why those intermediates are useful relative to the observed `IN ->
OUT` transformation.

## Old Reasoner Trace

### Old Step 1

The old Step 1 operates against the observed problem `OUT` immediately.

Visible columns include:

```text
IN
OUT = observed problem output
```

The old pattern engine extracts many explicit bit-slice patterns between `IN`
and the observed `OUT`, including:

```text
NOT(IN b3..b1) -> OUT b6..b4, supported by all rows
NOT(IN b3..b0) -> OUT b6..b3, supported by most rows with Row_2 excluded
IN b5..b4 -> OUT b1..b0, supported by most rows
IN b7..b4 -> OUT b3..b0, supported by a subset of rows
```

The old observation response turns those records into meaningful claims:

```text
C1: strong inverted shift-left-by-3 evidence with explicit exception Row_2
C2: subset evidence for direct right-shift-by-4 behavior
H1: Inverted Left Shift 3
H2: Right Shift 4
```

The old candidate response evaluates multiple candidates as partial or contrast
evidence, not only exact full-row matches:

```text
SHR_4(IN): partial low-nibble match, useful component
NOT_SHL_7(IN): too restrictive but considered
ROTL_3(IN): not a direct final match, but suggests rotated-bit structure
NOT_ROTL_3(IN): contrast candidate with some near/exact behavior
```

The old deduction materializes multiple useful components:

```text
Col_1 = SHR_4(IN)
Col_2 = NOT_SHL_7(IN)
Col_3 = ROTL_3(IN)
```

The key behavior is that candidates can be materialized because they explain
part of the observed output structure, even when they do not exactly equal
`OUT`.

### Old Step 2

Old Step 2 still targets the observed problem `OUT`, but now includes materialized
columns and diff columns:

```text
IN
OUT
Col_1 = SHR_4(IN)
Col_2 = NOT_SHL_7(IN)
Col_3 = ROTL_3(IN)
Diff_Col_1_X_OUT
Diff_Col_2_X_OUT
Diff_Col_3_X_OUT
```

The old state includes rich residual information:

```text
exact rows
near rows
zero-counts
maximal zero-diff blocks
summed zero-diff blocks
bit-local match regions
```

Observation again describes observed-output structure, not merely step-local
exact fit:

```text
C1: universal inverted slice mapping from IN to OUT
C2: extended inverted slice mapping with lower stability
C3: direct slice evidence from IN upper bits to OUT lower bits
H1: inverted-left-shift composite with right-shift lower-bit behavior
H2: partial lower/middle-bit preservation from Col_2
```

Candidate evaluation considers:

```text
XOR(Col_3,Col_2): exact on some rows, upper-nibble match across examples,
                  lower-bit exceptions still needing repair
NOT(Col_3): contrast candidate with weaker partial evidence
```

Deduction materializes:

```text
Col_4 = XOR(Col_3,Col_2)
```

The explanation is grounded in partial observed-output evidence: strong upper
nibble behavior, exact rows, and clear exception analysis for lower bits.

## Code-Level Causes

### New Pipeline Is Deterministic and Seed-Limited

The new `pipeline.py` runs:

```text
analyze_observation
finalize_observation_output
plan_candidates
plan_deduction
build grounded summary
rewrite
```

Observation, candidate evaluation, and deduction are deterministic. The LLM is
not producing the phase reasoning; it is only used later for rewrite behavior.

### Candidate Planning Does Not Synthesize Enough Alternatives

`plan_candidates` groups `observation.candidate_seeds` by normalized expression
and creates one candidate plan per expression. It does not independently
synthesize a richer search frontier.

Coverage requirements can append private required expressions, but those seeds
usually have empty observation references and no supporting rows. They become
formula-coverage artifacts rather than evidence-rich hypotheses.

### Evaluation Is Row-Exact and Step-Local

The new candidate evaluator compares each candidate against the current step's
`columns['OUT']`. It classifies candidates largely by full-row equality:

```text
strong_fit: no excluded rows
near_fit: exactly one excluded row
partial_fit: more failures
```

It does not compute the old features that made weak candidates useful:

```text
matching bit counts
largest zero-diff blocks
summed zero-diff blocks
near rows by Hamming distance
slice-local agreement
secondary diff analysis versus materialized columns
```

### Deduction Rejects Multi-Exclusion Partial Candidates

The new deduction planner mostly materializes exact visible-row matches or very
near one-exclusion candidates. Multi-exclusion partial candidates are usually
rejected as `row_failures`.

That policy is reasonable if `OUT` is the completed expression target and the goal is
to pick a finished expression. It is harmful when the goal is to retain useful
intermediate components that explain only part of the observed output.

### New Observation Confuses Step-1 Unary Evidence With Later Composition Evidence

The old `pattern_engine.py` contains useful unary bit-slice extraction and
selection ideas for Step 1. Those ideas help expose public evidence from `IN` to
the observed problem `OUT` without relying on formula replay.

The new observation logic currently gets this wrong in two ways:

```text
Step 1 mostly uses runtime-supplied synthetic pattern records.
Those records can be formula-derived rather than extracted from observed IN -> OUT.
Step 2+ correctly has mechanism-first detector families in spirit, but runtime feeds them the wrong OUT today.
```

The correction is not to use old-style slice extraction everywhere. Per
`procedural_formula_blind_trace/research.md`, Step 1 should be unary-focused and
may port old `pattern_engine.py` ideas. Step 2+ should be composition-only and
mechanism-first, using detector families such as conditional follow/invert,
force-zero/force-one, selector split, and consensus. Exact expression checks
belong in candidate evaluation, not public observation.

### Grounded Summaries Are Too Compressed

The old grounded summaries preserve:

```text
matched examples
excluded examples
exception analysis
implication for search
materialized column ids
partial/residual evidence
```

The new grounded summaries mostly preserve:

```text
selected expression
strong-fit result
generic visible-trace coverage justification
```

The rewrite stage cannot recover evidence that earlier phases never generated
or that grounded summaries discarded.

## Current Architecture Audit

The codebase already uses public/private terminology, but the current split does
not protect the public target semantics or the desired separation of concerns.
The corrected architecture needs four responsibility groups:

```text
runtime
  top-level job lifecycle: load investigation rows, parse DTOs, configure the
  run, call the private solver, persist artifacts, and launch grounding/rewrite.

private solver
  private proof-construction engine: initialize/update the visible trace, replay
  the formula privately, audit the frontier, probe for missed public evidence,
  prepare public layer input DTOs, call public layers, apply deduction outputs,
  and decide when the step loop stops.

public observation/candidate/deduction layers
  independent DTO-in/DTO-out layers. Each receives only public, human-readable
  visible-trace data prepared by the private solver and returns an output DTO.

grounding/rewrite
  downstream explanation layers that consume public proof outputs only.
```

There should be exactly one owner of the proof-construction loop:

```text
observation -> candidates -> deduction -> update visible trace -> next step
```

That owner is the private solver. Runtime should call the private solver once for
a problem/run; it should not directly orchestrate individual public phases. The
public phases should never call each other, runtime, the private solver, or
formula replay.

### Current Runtime/Private-Solver Responsibilities

Current files that mix runtime and private-solver responsibilities include:

```text
runtime/models.py
runtime/visible_trace.py
runtime/adapter.py
runtime/executor.py
pipeline.py
```

Those files currently own or transitively construct investigation inputs,
visible traces, deterministic formula replay, and step artifacts:

```text
InvestigationProblem.chosen_formula
InvestigationProblem.gold_answer
VisibleTrace
VisibleTraceStep
CoverageRequirement
```

The corrected ownership is more precise. Runtime may load and hold the private
problem, but private formula replay, frontier audit, public phase input building,
phase sequencing, trace updates, and stopping conditions belong to the private
solver.

The private solver is allowed to know the chosen formula and replay it. That is
useful for auditing a deterministic trace frontier, deciding which intermediate
columns may be exposed later, probing for missed public evidence, and creating
honest coverage fallback requirements.

The current bug is that `runtime/visible_trace.py` also decides what public
`columns["OUT"]` means per step, and it uses private replay values as public
targets:

```text
Step_1 OUT = first unary materialization when unary materializations exist
Step_2+ OUT = current composition-node result
observed OUT appears only when the current composition node happens to reproduce the examples[*].output_value column
```

That turns private replay results into the public target column. The downstream
public phases are not aware that `OUT` has changed meaning.

There is a second runtime-public leakage: the new runtime labels formula replay
nodes as `U1`, `U2`, `U3`, `C1`, etc. `U*` means a unary formula node and `C*`
means a composition formula node. These are private formula-structure labels,
not old-reasoner public materialization labels. Public traces should use
materialized column labels such as `Col_1`, `Col_2`, and `Col_3`, plus explicit
diff columns such as `Diff_Col_1_X_OUT`.

The private composition-label form `C1`, `C2`, etc. is especially ambiguous
because public observation already uses the `C*` namespace for pattern claims.
Private formula replay should use unambiguous internal names such as
`UnaryNode_*` / `CompNode_*` or another private-only namespace, and none of those
aliases should cross into public columns, candidate expressions, or grounded
summaries.

There is no `_composition_pattern_record()` equivalent today. Step 1 receives a
synthetic `_unary_pattern_record(...)`, but composition steps only receive a
`CoverageRequirement`; their binary/ternary evidence is generated later by
`observation/detectors.py`. This asymmetry means the runtime currently invents
unary public evidence from formula replay, while composition public evidence is
detector-derived.

### Public Phase Layers

Public phase files include:

```text
contracts/schemas.py
observation/analyzer.py
candidates/evaluator.py
deduction/planner.py
grounding/builder.py
rewrite/prompts.py
```

The public contracts expose:

```text
ObservationOutput
CandidateOutput
DeductionOutput
GroundedStepSummary
GroundedProblemSummary
```

These phases are formula-blind in the narrow sense that they do not directly
read `chosen_formula`. However, they are not safely grounded in the observed
problem `OUT` because they unconditionally trust the public DTOs they receive.
That is correct only if the private solver prepares those DTOs honestly.

Current behavior:

```text
observation/analyzer.py: target_column="OUT"
candidates/evaluator.py: candidate values are compared against columns["OUT"]
deduction/planner.py: fit assessments are based on those OUT comparisons
grounding/builder.py: summarizes only public outputs produced from those comparisons
rewrite/prompts.py: consumes grounded summaries and cannot recover missing observed-OUT evidence
```

Therefore the public layers are only as honest as the public inputs they are
given. If private-solver/runtime construction sets `OUT` to an intermediate
value, the entire public trace becomes an intermediate-verification trace.

### Correct Layer Contract

The corrected contract should be:

```text
Runtime may load private problem fields and own run/artifact lifecycle.
Private solver may know and replay the formula.
Private solver may compute intermediate values.
Private solver may map private formula nodes to public materialized columns.
Private solver may create coverage fallback requirements for still-unsupported frontier items.
Private solver is the only component that sequences observation -> candidates -> deduction inside the step loop.

Public StepInput.columns["OUT"] is always examples[*].output_value + ["?"].
Public materialized intermediates are named Col_N, not private formula-node aliases such as U1 or CompNode_1.
Each public Col_N has a Diff_Col_N_X_OUT column when it is visible.
Public observation always detects patterns against observed OUT.
Public candidate evaluation always anchors candidates to observed OUT, and may
also compare candidates against visible Col_N and Diff_Col_N_X_OUT columns to
collect complementarity, residual, slice-coverage, row-coverage, redundancy, and
ambiguity evidence.
Public deduction always explains materialization relative to observed-OUT evidence or honest coverage lineage.
Public grounding and rewrite never receive solver-private intermediate targets as OUT.
Public layers never call runtime, private solver, formula replay, grounding, rewrite, or each other.
```

If the implementation needs to remember a private intermediate target, it should
live in a private solver DTO or local variable, not in public `StepInput.columns`.
Likewise, private formula-node aliases may exist inside private solver maps, but
they should use a namespace that cannot be confused with public `C*` pattern
claims and should not appear in public phase inputs, public candidate
expressions, or grounded summaries.

## What Specifically Regressed

### Objective Regression

Old objective:

```text
Find and preserve components that explain the observed IN -> OUT examples.
```

New objective in practice:

```text
Verify solver-supplied intermediate subexpressions against step-local OUT.
```

Corrected objective:

```text
Always reason publicly against examples[*].output_value while privately using
formula replay only to decide which intermediate candidates and columns may be
made available to show.
```

### Evidence Regression

Old evidence:

```text
bit slices
partial matches
residuals
near rows
exceptions
candidate contrasts
search implications
```

New evidence:

```text
full-row exact match or row failure against the step-local target
```

### Candidate Frontier Regression

Old frontier:

```text
formula-relevant candidates plus useful off-formula contrast candidates
```

New frontier:

```text
candidate seeds only, often just the exact required expression
```

### Deduction Regression

Old deduction:

```text
can materialize useful partial components for later composition
```

New deduction:

```text
mostly materializes exact matches and rejects partials as row failures
```

## Recommended Recovery Plan

### 1. Make Public OUT Always The Observed Problem OUT

Do not keep step-local intermediate `OUT` in public phase inputs.

The public layer should have one target column:

```text
OUT = examples[*].output_value + ["?"]
```

This must hold for every step. Observation, candidate evaluation, deduction,
grounding, and rewrite should always interpret `OUT` as the observed problem
output column.

Intermediate formula values should remain private-solver scaffolding until they
are explicitly materialized as public old-style columns, for example:

```text
Col_1 = SHR_4(IN)
Diff_Col_1_X_OUT = XOR(Col_1,OUT)
Col_2 = NOT_SHL_7(IN)
Diff_Col_2_X_OUT = XOR(Col_2,OUT)
Col_3 = ROTL_3(IN)
Diff_Col_3_X_OUT = XOR(Col_3,OUT)
```

Those columns may be visible inputs for later composition steps, but they are
not targets. They are evidence-bearing candidate or materialized columns that
are compared against observed `OUT`.

Private formula replay may internally know that `U2` corresponds to `Col_3` or
that a composition node corresponds to the next `Col_N`, but only `Col_N` and
`Diff_Col_N_X_OUT` should cross the public phase boundary.

The private solver may still replay the known formula to decide which
intermediate candidates must remain available, but that replay must not replace
public `OUT` with intermediate targets.

There is also a construction-order issue: current code builds the full `steps`
list before public deduction has actually materialized anything. That is
acceptable only as a short-term adapter if the public boundary still exposes a
coherent old-style trace. The desired model is incremental and owned by the
private solver: build Step 1 from `IN/OUT`, run public phases, append only
materialized `Col_N`/diff columns, then build the next step from that expanded
visible trace.

### Layer Decoupling Rule

Each layer should be replaceable without changing the others, provided it honors
its input/output contract:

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

No public layer should inspect `chosen_formula`, `gold_answer`, private formula
replay maps, private solver context, or runtime-local formula-node aliases.
Candidate evaluation may consume public observation context to preserve seed
lineage and attach `P*`/`R*`/claim/hypothesis refs, but it must not mutate
observation outputs or invent new observation evidence. Candidate evaluation may
compare candidates against public `OUT`, public `Col_N`, and public diff columns,
but it must remain blind to hidden formula roles. Runtime should not orchestrate
phase internals; it calls the private solver. The private solver should not
depend on public layer internals beyond stable DTO contracts. Grounding and
rewrite run once per problem after the private solver finishes the step loop;
they do not participate in step decisions. This keeps job lifecycle, private
proof construction, observation, candidate scoring, deduction policy, grounding,
and rewrite independently improvable.

### 2. Reintroduce Step-1 Unary Pattern Extraction

Port or adapt the useful unary parts of the old
`pattern_engine.extract_patterns/select_patterns` logic so the new reasoner can
extract Step-1 slice patterns from public `IN` to observed `OUT`.

Required pattern evidence includes:

```text
same-position slice equality
shifted slice equality
inverted shifted slice equality
support rows
excluded rows
source and target bit ranges
target-column priority for observed OUT
```

This should not become the Step 2+ observation mechanism. Later steps should use
composition-aware public detectors over visible `Col_N` columns and observed
`OUT`, while exact composed-expression testing remains in candidate evaluation.

Step 2+ public observation should emit mechanism-first facts such as:

```text
when Col_i = 0, OUT tends to follow Col_j
when Col_i = 1, OUT tends to invert relative to Col_j
when selector-like Col_i is 1, OUT follows one visible source and otherwise another
when two of three visible columns agree, OUT tends to follow that consensus
```

It should not emit candidate-shaped scorecards such as:

```text
XOR(Col_3,Col_2) matches rows 1 and 5 exactly.
```

### 3. Evaluate Candidates Against The Visible Trace

Candidate evaluation should always anchor candidate behavior to observed `OUT`,
but it should not be limited to full-row candidate-vs-OUT equality. It may also
compare candidates against already materialized public `Col_N` and
`Diff_Col_N_X_OUT` columns to collect evidence that deduction can use.

Candidate input should include the public observation context behind the
finalized seeds: P*/R* evidence, claims, hypotheses, and seed lineage. The
candidate layer may use that context to attach references and explain why a
candidate was shown, but it must not mutate observation outputs, invent new
observation evidence, or reinterpret a weak observation as stronger than it was.

If intermediate correctness is needed to construct a trace or coverage frontier,
that check belongs in private-solver scaffolding and must not become the public
candidate target or public candidate role.

Useful features to restore:

```text
exact row matches versus observed OUT
near row matches by Hamming distance
matching bit count
largest contiguous matching-bit block
summed matching-bit blocks
per-row diff strings
slice-local matches
secondary diff analysis against existing columns
complementarity with visible Col_N columns
redundancy against already materialized columns
residual reduction against Diff_Col_N_X_OUT columns
rows or bit slices solved by the candidate while existing columns solve others
```

Candidate output should be able to say:

```text
This candidate is not the answer by itself, but it explains OUT b7..b4 on every row.
```

or:

```text
This candidate matches rows 1 and 5 exactly and leaves only lower-bit residuals.
```

### 4. Keep Candidate Planning Seed-First

Do not let candidate planning invent a new public candidate space after
observation finalization. Per `research.md`, candidate planning should start
from finalized public seeds and preserve seed lineage.

The seed set itself should be broad enough before `ObservationOutput` is emitted:

```text
hypothesis-derived unary seeds from Step 1 observed-OUT evidence
hypothesis-derived composition seeds from Step 2+ mechanism detectors
honest coverage fallback seeds for still-unsupported required frontier candidates
bounded ambiguity or contrast seeds when grounded by public evidence
```

The goal is that every on-formula frontier candidate has public evidence lineage
whenever possible. Private formula replay should audit the seed set and probe for
missed visible evidence, not serve as the normal public explanation path.

For this problem, the new reasoner should have retained candidates like:

```text
SHR_4(IN)
ROTL_3(IN)
NOT_SHL_7(IN)
NOT_ROTL_3(IN)
XOR(ROTL_3(IN),NOT_SHL_7(IN))
NOT(ROTL_3(IN))
```

not only the exact formula-frontier expression. The important ownership rule is
that every shown candidate descends from a finalized seed; candidate planning
canonicalizes and merges seeds, but does not create brand-new public lineage.

### 5. Let Deduction Materialize Useful Partials

Deduction should distinguish among public reasons to materialize:

```text
useful_observed_out_evidence
visible-column complementarity
residual reduction
useful ambiguity or contrast
honest sparse coverage fallback
```

Candidates with multiple row failures against observed `OUT` can still be useful if
they explain stable bit regions or reduce residual complexity.

The last reason is private in origin: formula replay or bounded-search coverage
may require a candidate to remain representable even when public evidence is
thin. The public justification should still be expressed through observed-`OUT`
evidence, visible-trace comparison evidence, honest coverage lineage, or an
explicit coverage seed with no invented observation support. Public deduction
must not say that a candidate was chosen because it is `on_formula`.

The deduction output should explicitly say when a candidate is materialized as a
component rather than as a final answer.

### 6. Restore Rich Problem-Level Grounded Summaries

Grounding should run once after the private solver has completed the full public
proof trace for a problem. The resulting `GroundedProblemSummary` may contain
ordered `GroundedStepSummary` entries, but grounding itself is not a per-step
decision layer and must not feed back into observation, candidates, or deduction.

Grounding input should be the complete public proof trace only: visible-trace
snapshots, ObservationOutput objects, CandidateOutput objects, public candidate
evidence assessments, DeductionOutput objects, public run metadata, and the
public final answer path derived from the materialized proof. It should not
consume private solver diagnostics, private probe failures, `gold_answer`
comparisons, private formula-node ids, or hidden intermediate targets.

Grounded step entries should include fields equivalent to the old traces:

```text
matched_examples
excluded_examples
near_examples
exception_analysis
implication_for_search
evidence_against_observed_out
materialized_column_id
residual_summary
contrast_candidates
```

The rewrite phase should run once per problem from the single
`GroundedProblemSummary`. It should consume these fields, and it should not be
expected to invent reasoning evidence after the deterministic phases have
discarded it. If a fact is not present in `GroundedProblemSummary`, rewrite must
not say it.

## Minimal Implementation Path

The smallest practical path is:

1. Establish the private solver as the owner of the step loop, even if the first
   implementation is a thin boundary around existing runtime/pipeline code.
2. Change public step construction so every `StepInput.columns["OUT"]` is the
   original observed problem output plus the unknown target row marker.
3. Keep formula replay private inside the private solver and map any public
   intermediate exposure through `Col_N` plus `Diff_Col_N_X_OUT`, never through
   `U*` or `C*` labels.
4. Implement the Step 1 unary public recognizer: observed-OUT unary pattern extraction from `IN -> OUT`.
5. Implement the Step 2+ composition public recognizer: mechanism-first detectors over public `Col_N`/diff columns and observed `OUT`, not
   broad unary-style slice extraction or candidate-fit scorecards.
6. Let private formula replay audit the seed set and probe for missed visible
   evidence, translating any useful discoveries into public P*/R* evidence or
   falling back to honest sparse coverage seeds.
7. Add observed-output, visible-column complementarity, redundancy, ambiguity,
   and residual evidence features to candidate evaluation.
8. Adjust deduction to materialize useful observed-output partials, residual
   reducers, honest coverage fallbacks, and bounded ambiguity/contrast
   components without public `on_formula` language.
9. Build one problem-level grounded summary after the step loop, preserving
   examples, exceptions, implications, and residual evidence.

This preserves the new reasoner's structured formula-guided private-solver scaffolding
while recovering the old reasoner's capacity to produce useful public pattern
and reasoning evidence over the original problem.

## Expected Success Criteria

On problem `01e395d0`, a repaired new reasoner should show these changes:

```text
No public step input uses U* or C* column ids.
Visible intermediates are Col_N with Diff_Col_N_X_OUT columns.
Step 1 observation includes observed-OUT slice evidence, not only SHR_4 exactness.
Step 1 candidates include useful partials and contrasts.
Step 1 seeds support SHR_4, ROTL_3, and NOT_SHL_7 through public evidence whenever possible, with coverage-only fallback only when necessary.
Step 1 deduction can materialize SHR_4, ROTL_3, and NOT_SHL_7 as components using public candidate evidence rather than public formula-role labels.
Step 2 observation includes mechanism-first interaction evidence versus observed OUT.
Step 2 candidate output explains why XOR(Col_3,Col_2) is useful, including complementarity and residual evidence where applicable.
Step 2 deduction references upper/lower bit behavior and remaining exceptions.
Grounded summaries preserve matched rows, excluded rows, and implications.
```

The final answer should remain:

```text
01011101
```

But the reasoning trace should stop looking like a verification transcript of
pre-solved intermediate equations and instead look like evidence-driven pattern
discovery over the original problem.

## Bottom Line

The old reasoner was stronger because it kept the observed problem output in view
at every step and valued partial explanatory evidence. The new reasoner is
weaker because it hides the observed-output comparison behind step-local
intermediate targets and then applies exact-row fit logic.

The fix is to separate runtime, private solver, and public layers cleanly. Runtime
owns job lifecycle. The private solver owns formula-guided proof construction,
the step loop, private replay, frontier audit, public DTO preparation, and trace
updates. Public observation, candidate, and deduction layers remain public-only
DTO-in/DTO-out components. Within that architecture, public `OUT` is always
`examples[*].output_value + ["?"]`, Step 1 restores unary slice evidence, Step 2+
stays mechanism-first, candidate planning stays seed-first, private replay is
only an auditor/prober or honest coverage fallback source, candidate evaluation
collects visible-trace evidence for deduction, and grounded summaries preserve
exceptions and implications.
