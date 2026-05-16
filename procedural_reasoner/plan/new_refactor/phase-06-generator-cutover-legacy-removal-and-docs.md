# Phase 06: Generator Cutover, Failure Logging, Legacy Removal, And Docs

## Goal

Finish the cutover around the active generator, remove stale legacy paths, and leave the package with current docs and artifacts for both success and failure debugging.

## Scope

1. Rewrite or add targeted tests first.
2. Finalize `generator_v2` as the single active path.
3. Persist richer `.tmp` artifacts.
4. Log per-problem failures in the same artifact directory and skip failed problems without partial recovery.
5. Remove legacy builder and stale helper entry points.
6. Update README and active docs.

## File Targets

1. `generator_v2.py`
2. `README.md`
3. `e2e_test.py`
4. `scratch.py`
5. `cot_builder.py`
6. `validator.py`
7. active docs under `docs/`
8. tests that still target removed legacy behavior

## Runtime Artifact Plan

Each run directory under `.tmp/procedural-reasoner-v2/<timestamp>/` should be sufficient for debugging a successful or failed problem without reading the final CoT.

Per problem, store at least:

1. final CoT markdown when the problem succeeds,
2. per-step semantic state JSON,
3. validated per-step compaction section record when available,
4. observation prompt,
5. observation response,
6. candidate prompt,
7. candidate response,
8. deduction prompt,
9. deduction response,
10. compaction prompt,
11. compaction response,
12. a per-problem error log or structured failure record with step, call, and exception context when the problem fails,
13. run-level summary JSONL outputs.

## All-Or-Nothing Per Problem Rule

The current hardening target is all-or-nothing per problem.

On any step or LLM-call failure:

1. stop processing that problem immediately,
2. write the collected artifacts so far plus an error log in the same problem directory,
3. mark the problem failed for retry later,
4. do not attempt partial CoT salvage or partial final-answer recovery.

## Legacy Removal Rules

Remove or replace stale paths only after the active generator path has equivalent test coverage.

Targets:

1. `CotBuilder`
2. `scratch.py`
3. legacy E2E path that exercises `CotBuilder`
4. dead wrapper behavior like `validate_response()` if it no longer reflects the active contracts

If a legacy script remains temporarily, it must either:

1. delegate to `generator_v2`, or
2. be clearly marked as inactive and kept out of the active test and doc surface.

## README And Docs Work

Update active docs to reflect:

1. `.tmp` output location,
2. 4-call runtime, with the compaction call sent without the shared system prompt,
3. the preserved rule that later final calculation-only steps skip LLM reasoning,
4. bare candidate labels plus exact-expression `chosen` values,
5. normalized `Step_A` and `Diff_Step_A_OUT` naming,
6. the decoupled architecture,
7. removal of unsupported operators,
8. direct fused operator-definition coverage under `prompts/operator_definitions.md` for runtime keys such as `NOT_SHL_7`,
9. the exact final CoT skeleton,
10. the fact that final CoT tables and headings are deterministic while per-step section prose comes from validated compaction output.

## Implementation Tasks

1. Rewrite or add the targeted tests first for success artifacts, failure artifacts, and legacy-path delegation.
2. Finish generator orchestration around semantic records, prompt renderers, and `cot_renderer`.
3. Write richer debug artifacts per step on both success and failure paths.
4. Add per-problem error logging in the same artifact directory.
5. Remove or replace legacy modules and scripts.
6. Delegate or quarantine `e2e_test.py` and other manual entry points so they stop exercising the legacy builder path.
7. Update README examples and output descriptions.
8. Run the full test slice and fix drift until green.

## Tests To Add Or Rewrite

1. generator artifacts are written under `.tmp`,
2. per-step prompt/response artifacts are present,
3. per-step validated compaction section records are present when available,
4. failed problems write an error log in the same problem directory,
5. failed problems preserve partial artifacts gathered before the failure,
6. no test relies on `CotBuilder`,
7. no active README or prompt doc mentions stale behavior or masked fused spellings such as `NOT(SHL_7(IN))`,
8. end-to-end generator tests exercise the decoupled path only.

## Exit Criteria

1. `generator_v2` is the only active generation path.
2. Legacy builder-driven scripts are gone or delegated.
3. README matches actual runtime behavior.
4. Failed problems write enough artifacts and error context to debug the failure later.
5. The exported CoT follows the locked structure and naming contract.
6. The package test slice is green after legacy removal.
