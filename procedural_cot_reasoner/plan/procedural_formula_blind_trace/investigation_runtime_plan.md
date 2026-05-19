# Investigation Runtime Plan

## Purpose

This document defines the recommended next implementation pass for making `procedural_cot_reasoner` operate directly on investigation problems such as `references/tonghuikang/investigations/bit_manipulation/problems.jsonl` and emit run artifacts including the final markdown CoT.

This is not a redesign of the solver architecture.

The observation, seed, candidate, deduction, grounding, rewrite, and artifact-writing boundaries are already implemented and remain the authoritative runtime shape. The goal here is to add the missing runtime integration layer that feeds real investigation rows into that architecture without reintroducing legacy `procedural_reasoner` coupling or phase drift.

## Source Of Truth Order

Use documents in this order when there is any conflict:

1. `companion_spec.md`
2. `architecture.md`
3. `implementation_strategy.md`
4. `research.md`
5. `full_correction_plan.md`
6. this file

This file is intentionally subordinate. It does not amend the frozen public contract or the internal phase ownership rules.

## Problem Statement

`procedural_cot_reasoner` already has:

- public schemas,
- phase-local runtime modules,
- grounding,
- rewrite plumbing,
- artifact-writing runner.

What it still lacks is the package-local runtime bridge that:

1. loads validated investigation rows,
2. converts each row into canonical package-native step inputs,
3. runs the existing pipeline and runner,
4. writes batch-level outputs for practical problem-by-problem execution.

Today the new package behaves like an internal library plus artifact writer. The missing layer is the investigation-facing orchestration seam.

## Core Direction

The recommended direction is:

`investigation row -> package-local runtime adapter -> StepInput sequence -> existing Pipeline / ArtifactWritingRunner -> grounded summary -> optional rewrite -> final markdown CoT + artifacts`

The adapter layer must stay outside the phase internals.

It must not bypass:

- observation analysis,
- seed planning,
- candidate planning,
- candidate evaluation,
- deduction planning,
- grounding,
- rewrite.

It must only prepare valid upstream runtime inputs for those stages.

## Non-Negotiable Alignment Rules

1. Do not import legacy artifact policy from `procedural_reasoner`.
2. Do not move reasoning decisions back into the runtime adapter.
3. Do not make rewrite a hidden requirement for correctness.
4. Do not add row-to-step shortcuts that leak formula identity into public phase outputs beyond what grounding already permits.
5. Do not let the new runtime write under `procedural_reasoner/.tmp`.
6. Do not create a second parallel reasoning pipeline when the existing `Pipeline` and `ArtifactWritingRunner` already own the active architecture.

## Recommended Scope

This plan covers only the runtime adoption layer around the implemented architecture.

It should add:

1. investigation-row loading,
2. row normalization,
3. deterministic row-to-visible-trace translation,
4. deterministic step-input planning,
5. single-row execution entrypoints,
6. batch execution entrypoints,
7. batch summary artifacts,
8. tests for the new runtime surface.

It should not reopen the already-implemented phase design unless a concrete incompatibility is discovered.

## Architectural Placement

The new work belongs before `Pipeline.run(...)` or `ArtifactWritingRunner.run(...)`.

Recommended ownership split:

1. loader layer
   - load JSONL rows
   - validate required row fields
   - expose package-local investigation DTOs
2. runtime adapter layer
   - convert one investigation row into canonical runtime inputs
   - derive `StepInput` sequence and problem-level runner metadata
3. execution layer
   - call `ArtifactWritingRunner`
   - manage rewrite config and optional client
   - write batch-level summary files
4. CLI layer
   - expose practical entrypoints for `--id`, `--limit`, and batch runs

This keeps the adapter logic outside the public phase modules while preserving a clean investigation-facing runtime.

## Frozen Runtime Seams

This section freezes the recommended implementation seam so the runtime pass can begin without another planning round.

### New runtime files

1. `investigation_loader.py`
   - package-local JSONL loader
   - investigation row DTOs
   - validated row filtering

2. `runtime/adapter.py`
   - convert a loaded row into runner inputs
   - return a small package-local request DTO such as:
     - `problem_id`
     - `target_input`
     - `steps`
     - `final_formula`
     - `target_value`
     - `final_answer`
     - `original_prompt`

3. `runtime/visible_trace.py`
   - deterministic helper layer for constructing the canonical visible trace from a validated row and any row-local replay data
   - should stay private to the runtime adapter surface

4. `runtime/executor.py`
   - single-row and batch execution helpers around `ArtifactWritingRunner`

5. `runtime/cli.py`
   - package CLI entrypoint for single-row and batch execution

6. `tests/test_investigation_loader.py`
7. `tests/test_runtime_adapter.py`
8. `tests/test_runtime_executor.py`
9. `tests/test_runtime_cli.py`

### Required runtime models file

Add:

1. `runtime/models.py`

This runtime layer is substantial enough that the adapter and executor should share explicit DTOs rather than passing loose dicts.

## Frozen Runtime DTOs

Unless a concrete codebase conflict is discovered, use these DTO names.

```python
@dataclass(frozen=True)
class InvestigationExample:
    input_value: str
    output_value: str


@dataclass(frozen=True)
class InvestigationProblem:
    id: str
    examples: list[InvestigationExample]
    target: str
    gold_answer: str
    phase_label: str
    chosen_formula: str
    original_prompt: str | None = None


@dataclass(frozen=True)
class RuntimeProblemRequest:
    problem_id: str
    target_input: str
    steps: list[StepInput]
    final_formula: str
    target_value: str
    final_answer: str
    original_prompt: str | None = None


@dataclass(frozen=True)
class BatchRunSummary:
    batch_id: str
    batch_dir: Path
    attempted: int
    succeeded: int
    failed: int
    run_summary_path: Path
    problems_with_cot_path: Path
```

These DTOs are runtime-private and must not be placed in `contracts/schemas.py`.

## Frozen Function Signatures

Unless a concrete package seam proves better during implementation, use these signatures.

### `investigation_loader.py`

```python
DEFAULT_INVESTIGATION_PATH: Path


def load_investigation_problems(
    path: Path = DEFAULT_INVESTIGATION_PATH,
) -> list[InvestigationProblem]: ...


def select_investigation_problems(
    problems: list[InvestigationProblem],
    *,
    problem_id: str | None = None,
    limit: int | None = None,
) -> list[InvestigationProblem]: ...
```

### `runtime/adapter.py`

```python
def build_runtime_problem_request(
    problem: InvestigationProblem,
) -> RuntimeProblemRequest: ...
```

### `runtime/executor.py`

```python
def run_investigation_problem(
    problem: InvestigationProblem,
    *,
    runner: ArtifactWritingRunner,
    run_id: str | None = None,
) -> RunnerResult: ...


def run_investigation_batch(
    problems: list[InvestigationProblem],
    *,
    runner: ArtifactWritingRunner,
    batch_id: str | None = None,
    batch_root: Path | None = None,
) -> BatchRunSummary: ...
```

### `runtime/cli.py`

```python
def main() -> None: ...
```

The first implementation pass should keep these functions narrow and avoid adding callback-heavy abstractions.

## Investigation Loader Requirements

The new package should own its own investigation-loading seam even if some field shapes resemble the legacy package.

Required behavior:

1. default to `references/tonghuikang/investigations/bit_manipulation/problems.jsonl` through a package-local path constant,
2. validate row presence and required fields,
3. filter to rows that are safe for runtime replay,
4. expose stable package-local DTOs rather than reusing legacy package DTOs directly,
5. raise clear errors for missing files or malformed rows.

Frozen row DTO minimum:

1. `id`
2. `examples`
3. `target`
4. `gold_answer`
5. `phase_label`
6. `chosen_formula`
7. optional prompt-like source field if later added

The new package should not depend on `procedural_reasoner.investigation_loader` as a runtime requirement.

Filtering rule for the first pass:

1. accept only rows with truthy `validated_correct`,
2. require non-empty `chosen_formula`,
3. require `formula_replay_error is None`,
4. normalize examples into `InvestigationExample` DTOs.

## Runtime Adapter Requirements

The runtime adapter is the most important missing layer.

Its job is not to reason.

Its job is to deterministically prepare valid inputs for the implemented reasoning pipeline.

### Required output shape

For each row, the adapter must produce everything needed by `ArtifactWritingRunner.run(...)`:

1. `problem_id`
2. `target_input`
3. `steps: list[StepInput]`
4. `final_formula`
5. `target_value`
6. `final_answer`
7. `original_prompt` when available

For the first pass, `final_formula` should be the validated `chosen_formula` string from the investigation row.

For the first pass, `target_value` and `final_answer` should both be populated from `gold_answer`.

### Required adapter behavior

1. replay the validated row deterministically,
2. derive the canonical visible columns for each step,
3. honor the frozen step legality rules,
4. produce `StepInput.step_id` values matching the `Step_n` convention,
5. ensure `Step_1` remains unary-only and `Step_2+` remains composition-only,
6. fill `columns` and `example_count` consistently with the package runtime contract,
7. provide `pattern_records` only as deterministic upstream evidence inputs when truly needed,
8. leave observation/candidate/deduction decisions to the existing pipeline.

### What the adapter must not do

1. it must not emit `ObservationOutput` directly,
2. it must not emit `CandidateOutput` directly,
3. it must not precompute deduction decisions,
4. it must not smuggle role labels into candidate evaluation,
5. it must not depend on rewrite output to determine earlier phase inputs.

## Visible Trace Strategy

The adapter should explicitly model the visible trace as a runtime-private concept, matching the architecture rather than bypassing it.

Recommended strategy:

1. parse and replay the validated formula only to recover deterministic runtime facts,
2. derive the visible frontier and materialized intermediates step by step,
3. translate those deterministic runtime facts into package-native `StepInput`s,
4. treat formula replay as runtime scaffolding, not as a replacement for public reasoning.

This is loyal to the architecture because the replay is used to construct canonical upstream trace state, not to replace observation, candidate, or deduction phases.

## First-Pass Replay Policy

The first implementation pass may reuse deterministic logic patterns from the legacy runtime only if both rules hold:

1. the reused code is copied or rewritten into package-local runtime modules under `procedural_cot_reasoner`,
2. the reused logic is limited to deterministic trace construction and step-input preparation.

It must not introduce runtime imports from `procedural_reasoner` into the new package execution path.

This allows practical progress without violating the package split.

## Step Construction Policy

The runtime adapter should generate step inputs according to the frozen v1 step policy.

### Step 1

1. unary-only,
2. `columns` should expose `IN` and `OUT`, plus any step-legal visible values if the current runtime contract requires them,
3. `example_count` should count only solved example rows, not the target row,
4. target row output remains unknown where the runtime contract expects `?`.

### Step 2+

1. composition-only,
2. visible columns should be drawn from already materialized intermediates plus `IN` and `OUT` where appropriate,
3. no unary reopening,
4. no forbidden unary wrappers over composite expressions.

### Materialization sequencing

1. step construction may use deterministic replay to know which concrete intermediates become visible next,
2. but the final public justification for materialization still belongs to deduction.

## Runner Integration

The adapter output should feed directly into `ArtifactWritingRunner`.

Recommended single-row flow:

1. load row,
2. adapt row into runtime request,
3. invoke `ArtifactWritingRunner.run(...)`,
4. return the runner result and the adapted request metadata.

Recommended batch flow:

1. load filtered rows,
2. iterate deterministically,
3. run the same single-row flow per row,
4. collect summary records,
5. persist batch-level output files.

## Batch Artifact Policy

The package already has per-run artifact semantics. The missing piece is batch-level bookkeeping.

Recommended batch outputs under the new package tree:

1. `problems_with_cot.jsonl`
   - one line per successfully processed problem
   - include at minimum:
     - `id`
     - `final_markdown`
     - `gold_answer`
     - `artifact_dir`

2. `run_summary.jsonl`
   - one line per attempted problem
   - include at minimum:
     - `id`
     - `success`
     - `artifact_dir`
     - `error` when present
     - `validation_error_count`
     - `rewrite_mode`

3. optional batch-level `request.json`
   - useful for batch provenance

These batch files should live under `procedural_cot_reasoner/.tmp/procedural-cot-reasoner/<batch-run>/` or an equivalent new-package batch root.

## Frozen Batch Layout

Use this layout for the first implementation pass:

```text
procedural_cot_reasoner/.tmp/procedural-cot-reasoner/
  batches/
    <batch-id>/
      batch_request.json
      run_summary.jsonl
      problems_with_cot.jsonl
      runs/
        <run-id>-<problem-id>/
          request.json
          grounded_problem_summary.json
          final_markdown.md
          status.json
          steps/
          rewrite/
```

Notes:

1. per-problem run directories should still be created by `ArtifactWritingRunner`,
2. batch mode should point `artifacts_root` at `<batch-dir>/runs`,
3. batch summaries should reference per-problem run directories relative to the batch directory,
4. logs may remain under the runner log root and do not need to be duplicated inside the batch directory.

## CLI Recommendations

Add a package-native CLI entrypoint rather than extending the old package.

Recommended supported flags:

1. `--id`
2. `--limit`
3. `--input-path`
4. `--artifacts-root`
5. `--logs-root`
6. `--rewrite-enabled`
7. `--rewrite-missing-client-policy`
8. client-specific settings such as model or base URL if the rewrite client uses them

Freeze these flags for the first pass:

1. `--id`
2. `--limit`
3. `--input-path`
4. `--artifacts-root`
5. `--logs-root`
6. `--batch-id`
7. `--rewrite-enabled`
8. `--rewrite-missing-client-policy`

Client/model flags may be deferred unless the rewrite client is implemented in the same pass.

Recommended behavior:

1. `--id` runs exactly one matching row,
2. `--limit` applies only when `--id` is absent,
3. missing `--id` match should fail clearly,
4. batch order should be deterministic,
5. CLI should print the final run directory or batch directory clearly.

Package invocation target for docs and tests:

```sh
uv run --frozen python -m procedural_cot_reasoner.runtime.cli
```

## Rewrite Policy

Keep rewrite policy exactly aligned with the architecture.

1. rewrite remains downstream of grounding only,
2. rewrite defaults should continue to follow the implemented package policy,
3. missing rewrite client behavior must remain explicit through config,
4. fallback grounded markdown remains acceptable when rewrite is disabled or explicitly skipped,
5. batch summary records should capture whether the final markdown came from client rewrite, skip fallback, or disabled fallback.

## Testing Recommendations

The new plan needs a runtime-facing test layer that proves the architecture can be driven from real investigation data.

### Loader tests

1. default path loads successfully,
2. missing file raises a clear error,
3. known fixture row loads correctly,
4. filtering behavior is deterministic.

### Adapter tests

1. a known unary row produces a valid `Step_1` request,
2. a known composition row produces `Step_1` plus later steps when required,
3. produced `StepInput` step ids are deterministic,
4. adapter never emits forbidden step kinds,
5. target value and final answer are populated correctly.

### Runner integration tests

1. adapted request runs through `ArtifactWritingRunner`,
2. success path writes `grounded_problem_summary.json`,
3. success path writes `final_markdown.md`,
4. success path writes per-step phase outputs,
5. failure path preserves `failure.json` and `status.json`.

### CLI tests

1. `--id` writes one successful summary row,
2. `--limit` respects deterministic order,
3. batch run writes `problems_with_cot.jsonl`,
4. batch run writes `run_summary.jsonl`,
5. legacy artifact root rejection still holds.

## Implementation Order

Recommended execution order:

1. add package-local investigation loader,
2. add runtime-private request DTOs if needed,
3. add deterministic row-to-request adapter,
4. add single-row execution helper,
5. add batch execution helper,
6. add CLI entrypoint,
7. add runtime-facing tests,
8. update README with the package-native invocation path.

This order keeps the highest-risk work isolated before CLI polish.

## Staged Delivery Plan

Implement in four code-reviewable stages.

### Stage 1: Loader And Models

Add:

1. `investigation_loader.py`
2. `runtime/models.py`
3. `tests/test_investigation_loader.py`

Exit criteria:

1. default dataset loads,
2. id filtering works,
3. malformed row handling is explicit.

### Stage 2: Adapter

Add:

1. `runtime/visible_trace.py`
2. `runtime/adapter.py`
3. `tests/test_runtime_adapter.py`

Exit criteria:

1. known problems produce deterministic `RuntimeProblemRequest`s,
2. `Step_1` and `Step_2+` legality is preserved,
3. no imports from `procedural_reasoner` remain in the runtime path.

### Stage 3: Executor

Add:

1. `runtime/executor.py`
2. `tests/test_runtime_executor.py`

Exit criteria:

1. single-row execution writes artifacts,
2. batch execution writes summary files,
3. summary records contain `rewrite_mode` and validation counts.

### Stage 4: CLI And Docs

Add:

1. `runtime/cli.py`
2. `tests/test_runtime_cli.py`
3. README runtime invocation update

Exit criteria:

1. `--id` path works,
2. `--limit` path works,
3. docs match actual command shape.

## Main Risk Areas

1. accidentally rebuilding legacy solver orchestration inside phase internals instead of in the adapter layer,
2. leaking formula-derived certainty into public reasoning outputs instead of using replay only for trace construction,
3. creating batch artifact naming that conflicts with the new-package artifact policy,
4. coupling the new package to `procedural_reasoner` imports for convenience,
5. allowing runtime shortcuts that violate `Step_1` / `Step_2+` legality.

## Recommended Definition Of Done

This runtime adoption pass is complete when all of the following are true:

1. `procedural_cot_reasoner` can load `investigations/bit_manipulation/problems.jsonl` directly,
2. a caller can run one row by id through a package-native entrypoint,
3. the run produces package-native artifacts including `final_markdown.md`,
4. a batch run writes package-native `problems_with_cot.jsonl` and `run_summary.jsonl`,
5. all artifacts stay under `procedural_cot_reasoner/.tmp/`,
6. the runtime adapter does not bypass or distort the implemented architecture,
7. tests cover the loader, adapter, runner integration, and CLI paths.

## Recommendation Summary

The right next move is not to redesign `procedural_cot_reasoner`.

The right next move is to add a thin but explicit investigation-facing runtime layer that treats the implemented solver as the core engine, constructs canonical `StepInput` requests from validated rows, and exposes package-native single-row and batch execution with final markdown CoT artifacts.
