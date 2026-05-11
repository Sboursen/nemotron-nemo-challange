# Ollama Procedural Cutover Plan

## Goal

Move the `ollama_procedural` bit-manipulation reasoner from a single-turn, diff-block-driven narration flow to a multi-turn, explicit-pattern-driven flow where:

- the procedural solver computes exact visible bit relationships;
- the LLM explains those relationships with row-level evidence;
- candidate comparison happens only in deduction;
- compacted step responses become the canonical reasoning artifact.

Also move generator artifacts under:

- `references/tonghuikang/ollama_procedural/.tmp/`

## Phase 1: Prompt And Schema Cutover

### Scope

- Stop using the old docs-based single combined prompt.
- Load the new prompt assets from `references/tonghuikang/ollama_procedural/prompts/`.
- Split JSON schemas and validators by phase.

### Changes

1. Update `prompts.py`.
2. Keep operator definitions loaded from `docs/operator_definitions.md`.
3. Replace the old combined `build_prompt(...)` flow with:
   - `build_observations_prompt(...)`
   - `build_candidates_prompt(...)`
   - `build_deducation_prompt(...)`
   - `build_compacting_prompt(...)`
4. Continue using the existing filename `deducation_prompt_template.md` unless renamed everywhere in one pass.
5. Replace the old combined response model with phase-specific models:
   - observation response: `{ "observations": ... }`
   - candidate response: `{ "candidates": [...] }`
   - deduction response: `{ "deduction": "", "chosen": "" }`
   - compacted response: full final schema
6. Remove `contrast` from candidate objects everywhere.

### Validation Work

Add dedicated validators for:

- observation response
- candidate response
- deduction response
- compacted final response

The compacted final response remains the only response that must satisfy the full final schema.

## Phase 2: Explicit Pattern Engine

### Scope

Create a new pattern engine that compares non-diff columns and emits plain-text procedural pattern summaries instead of maximal partial-support block summaries.

### Core Design

The engine should:

- compare real value columns only;
- treat diff columns as secondary verification evidence;
- emit highly regular procedural text, not JSON;
- retain enough structured metadata for ranking, filtering, and rendering.

### Pattern Families

Implement these pattern families first:

1. same-position slice equality
2. shifted slice equality
3. inverted shifted slice equality
4. rotation evidence
5. logical shift evidence
6. reversed slice equality
7. inverted reversed slice equality
8. constant region patterns
9. candidate preserves existing region
10. candidate changes unresolved region and matches `OUT`
11. candidate duplicates existing column
12. binary operation effect patterns for `XOR`, `AND`, `OR`
13. `CHOICE` patterns
14. `MAJ` patterns

### CHOICE Patterns

Add explicit summaries such as:

- selector-follow-left region
- selector-follow-right region
- mixed gated region
- candidate exposes selector-controlled preservation/change

These should work both:

- for a `CHOICE(...)` candidate;
- and when the current visible trace accidentally exhibits the same relationship between existing non-diff columns.

### MAJ Patterns

Add explicit summaries such as:

- majority-consensus slice
- two-against-one support
- stable output-by-agreement region

These should also work both on direct `MAJ(...)` candidates and on accidental visible relationships already present in the trace.

### Pattern Record Fields

Each internal pattern record should keep:

- pattern type
- short pattern name
- source column
- target column
- optional auxiliary columns
- relationship text
- bit mapping
- operation hint
- support rows
- exception rows
- one support example
- one exception example if available
- internal usefulness score

## Phase 3: Candidate Ranking And Competitor Expansion

### Scope

Replace diff-block ranking with pattern-driven ranking, then add controlled competitor expansion before LLM packet assembly.

### Base Ranking Priorities

Prefer candidates that:

1. touch `OUT`
2. address unresolved current-trace regions
3. preserve already-stable regions
4. expose operation-aligned evidence
5. cover longer contiguous slices
6. repeat across multiple rows
7. provide exact transformation explanations
8. distinguish fill-bit vs wrap-bit behavior
9. distinguish normal vs inverted behavior
10. do not duplicate existing columns

Penalize candidates that:

1. only match 1-2 bits
2. only match one row
3. do not touch `OUT` or useful prior steps
4. duplicate an existing visible column
5. provide accidental or hard-to-explain matches

### Candidate Pool Sizes

Separate internal ranking pool size from shown packet size.

Recommended starting defaults:

- `scheduler_pool_size = 8`
- `llm_candidate_limit = 4`
- hard maximum shown after competitor expansion: `6`

### Adaptive Widening

Expand the shown set when:

- top-ranked candidates are close;
- no candidate has strong explicit pattern support;
- only short-slice evidence is available;
- binary or ternary operations create real ambiguity.

### Competitor Expansion Layer

After provisional ranking, expand natural competitors before assembling the LLM packet.

This layer should:

1. start from the provisional top candidates;
2. add structurally important competitors;
3. rescore them in the same step context;
4. deduplicate by expression;
5. cap the final shown set with diversity rules.

### Forced Competitor Families

Add these first:

1. `SHL_k` <-> `ROTL_k`
2. `SHR_k` <-> `ROTR_k`
3. `SHL_k` <-> `NOT_SHL_k`
4. `SHR_k` <-> `NOT_SHR_k`
5. `ROTL_k` <-> `NOT_ROTL_k`
6. `ROTR_k` <-> `NOT_ROTR_k`
7. `XOR(A,B)` <-> `AND(A,B)` and `OR(A,B)`
8. `AND(A,B)` <-> `XOR(A,B)` and `OR(A,B)`
9. `OR(A,B)` <-> `XOR(A,B)` and `AND(A,B)`
10. `CHOICE(A,B,C)` <-> `MAJ(A,B,C)`
11. `MAJ(A,B,C)` <-> `CHOICE(A,B,C)`
12. reversal-family candidates <-> non-reversed variants of similar span
13. inverted variants <-> non-inverted variants of the same family

### Competitor Priority Order

Prefer expansion in this order:

1. same-body shift-vs-rotate competitors
2. same-operation inverted competitors
3. binary family competitors
4. ternary semantic competitors
5. direction competitors such as `SHL_k` vs `SHR_k`

### Diversity Rule

Do not let near-duplicate families flood the packet.

Cap family repetition unless two members expose materially different evidence.

## Phase 4: Renderer Redesign

### Scope

Split rendering into:

- final CoT rendering
- raw per-phase LLM artifact rendering
- phase-specific LLM packets

### Final CoT Layout

The final CoT should:

- start directly with procedural steps;
- use headings like `### Step A: SHR_2(IN)`;
- not include `### 1. Initial State`;
- not include `#### Candidate: ... (Preferred)`;
- append the compacted JSON response for each narrated step;
- end with final formula and boxed target answer.

### Observation Packet

Include:

- current visible trace table
- current-state diff columns only where useful
- current-trace explicit pattern summaries
- full-match and exact/near row summaries only as secondary evidence

Do not include:

- candidate tables
- preferred-candidate hints
- candidate operator definitions

### Candidate Packet

For each shown candidate, render:

- a candidate expression heading with the fully expanded expression;
- the candidate operator definition;
- a truth table with columns:
  - `IN`
  - fully expanded candidate expression column
- if the candidate base is not directly `IN`, add a short basis line naming those source steps and their expressions;
- candidate explicit pattern summaries;
- optional concise textual diff-derived summaries if useful.

Do not render candidate tables with XOR against every current-trace column.

### Deduction Packet

Include:

- observation JSON
- candidate JSON
- current candidate packet
- preferred candidate label and expression

Candidate comparison is allowed only here.

## Phase 5: Generator Orchestration

### Scope

Replace one LLM call per narrated step with four LLM calls per narrated step.

### Step Flow

For each narrated non-terminal step:

1. build observation packet
2. call observation prompt
3. build candidate packet
4. call candidate prompt
5. call deduction prompt
6. call compacting prompt
7. append compacted response to final CoT
8. store raw phase responses for artifacts

### Final-Step Rule

Default rule:

- skip LLM phase calls if the full formula is already found at the final step.

Exception:

- if the first step is already the final formula, still run the LLM pipeline once so the problem receives reasoning output.

### Canonical Reasoning Source

Use the compacted response as the canonical reasoning content for:

- final step sections in `cot_<problem_id>.md`
- `procedural_cot` in `problems_with_cot.jsonl`

The raw phase responses are debug artifacts, not the final reasoning source.

## Phase 6: Artifact Changes

### Output Root

Write generator artifacts under:

- `references/tonghuikang/ollama_procedural/.tmp/ollama-procedural-v2/<timestamp>/`

### Required Artifacts

Keep:

- `problems_with_cot.jsonl`
- `cot_<problem_id>.md`

Remove the old requirement for:

- `llm_turns_<problem_id>.md`

Add:

- one aggregated raw-response markdown file per problem containing only:
  - observation response per step
  - candidate response per step
  - deduction response per step
- one run-level JSONL containing all LLM responses per problem

### Suggested Artifact Names

- `phase_responses_<problem_id>.md`
- `all_llm_responses.jsonl`

### Raw Response Markdown Layout

For each step, include:

- step heading
- observation response JSON
- candidate response JSON
- deduction response JSON

Do not include prompts in this markdown artifact.

### Run-Level JSONL Shape

Each row should include at least:

- `id`
- `steps`

Each step record should include:

- `step_number`
- `step_label`
- `step_expression`
- `preferred_label`
- `preferred_expression`
- `observation_response`
- `candidate_response`
- `deduction_response`
- `compacted_response`
- optional scheduler diagnostics and selected pattern summaries

## Phase 7: Test Rewrite

### Prompt Tests

Update `test_prompts.py` to assert:

- new prompt loaders
- new prompt builder functions
- observation prompt is candidate-blind
- candidate prompt has no `contrast`
- deduction prompt is the only place where comparison is allowed
- compacting prompt targets the final schema

### Validator Tests

Update `test_validator.py` to assert:

- valid observation response
- valid candidate response
- valid deduction response
- valid compacted response
- candidate objects require only `label`, `support`, `fit`
- `chosen` matches one candidate label in the compacted response

### Generator Tests

Update `test_generator_v2.py` to assert:

- four LLM calls per narrated step
- compacted response enters the final CoT
- final-step skip behavior
- first-step-final exception behavior
- new artifact naming and layout
- new output root under `ollama_procedural/.tmp`

### Candidate And Ranking Tests

Rewrite ranking tests to assert:

- pattern extraction correctness
- competitor expansion behavior
- diversity caps
- shift-vs-rotate competitor inclusion
- `XOR` vs `AND` vs `OR` competitor inclusion
- `CHOICE` vs `MAJ` competitor inclusion

Do not keep tests tightly coupled to maximal partial-block score vectors.

### Renderer Tests

Update renderer tests to assert:

- `Pattern P1:`-style explicit summaries
- candidate table simplification to `IN | expanded expression`
- no preferred candidate heading in final CoT
- `### Step A: ...` style headings
- no initial-state section in final CoT

## Phase 8: Documentation Cleanup

### Scope

Update stale docs after the cutover works.

### Targets

- `README.md`
- any docs that still describe:
  - single-turn prompting
  - `contrast` in candidate objects
  - maximal partial-support block summaries as primary evidence
  - old artifact paths under `references/tonghuikang/.tmp/`

## Recommended Execution Order

1. prompt loading and phase schemas
2. validators
3. generator orchestration skeleton
4. explicit pattern engine
5. pattern-driven ranking
6. competitor expansion layer
7. renderer split and candidate-table simplification
8. artifact rewriting
9. tests
10. docs cleanup

## Acceptance Criteria

The cutover is complete when:

1. every narrated step uses observation, candidate, deduction, and compacting turns;
2. the compacted response is the canonical final reasoning record;
3. candidate objects no longer contain `contrast`;
4. the LLM sees explicit procedural pattern summaries instead of maximal partial-support block summaries as primary evidence;
5. candidate packets use `IN | expanded expression` tables and include per-candidate operator definitions;
6. `CHOICE` and `MAJ` patterns are detectable in both candidate packets and current-trace observations;
7. natural competitors such as `SHL_k` vs `ROTL_k` are surfaced when relevant;
8. final CoT formatting uses `### Step A: ...` style headings without preferred candidate subheadings;
9. raw artifacts are written under `references/tonghuikang/ollama_procedural/.tmp/`;
10. the updated test suite passes from `references/tonghuikang`.
