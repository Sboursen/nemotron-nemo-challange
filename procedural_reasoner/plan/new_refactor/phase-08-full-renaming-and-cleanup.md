# Phase 08: Full Renaming And Cleanup

## Goal

Finish the post-cutover cleanup by removing legacy `Ollama Procedural` naming from active package surfaces, restoring the last prompt-contract drift, and deleting stale generated residue that still makes removed paths look active.

## Canonical Rename Direction

This phase assumes the active package is renamed in one pass to a neutral solver name.

Recommended canonical replacements:

1. human-facing name: `Procedural Reasoner`
2. Python package name: `procedural_reasoner`
3. artifact root: `procedural_reasoner/.tmp/procedural-reasoner-v2/`

If a different neutral name is chosen, use that name everywhere in one pass and do not leave mixed active naming behind.

## Scope

1. Rewrite or add the targeted tests first.
2. Rename active package, module, CLI, README, and plan surfaces away from legacy Ollama branding.
3. Restore target-step metadata in the observation and candidate truth-table-facing prompts.
4. Canonicalize `Candidates` across compaction prompts, parser behavior, final CoT rendering, and tests.
5. Clean stale generated artifacts, compiled leftovers, and stale test naming.
6. Document the authoritative package-only test command and keep it distinct from unrelated repo tests.

## File Targets

1. package directory rename from `ollama_procedural/` to the chosen neutral package name
2. `README.md`
3. package `README.md`
4. `pyproject.toml`
5. `prompts.py`
6. `prompts/observations_prompt_template.md`
7. `prompts/candidates_prompt_template.md`
8. `prompts/compacting_prompt.md`
9. `generator_v2.py`
10. `step_state.py`
11. `cot_renderer.py`
12. `renderer.py`
13. `docs/reasoner_system_prompt.md`
14. `tests/test_prompts.py`
15. `tests/test_generator_v2.py`
16. `tests/test_cot_renderer.py`
17. `tests/test_phase6_docs.py` renamed to a neutral runtime-docs test filename
18. `plan/new_refactor/README.md`
19. `plan/updated/implementation-phases.md`
20. active README and plan command examples that still reference `ollama_procedural`

## Locked Rename Rules

1. Active code, docs, plans, and tests must use one canonical package name only.
2. Do not keep compatibility aliases or dual import paths unless a concrete external consumer requires them.
3. `Ollama` may remain only where it describes an actual endpoint protocol, client compatibility fact, or historical external link, not as the active solver identity.
4. `Candidates` is the only active section name for compacted and final CoT step prose.
5. Observation and candidate prompt packets must surface target-step metadata again anywhere the current trace or candidate truth table is shown.
6. The authoritative package verification command must be explicit and package-scoped.

## Cleanup Targets

Delete stale generated or compiled residue instead of documenting around it:

1. `.tmp/e2e-test/`
2. `.tmp/e2e-cot-builder/`
3. stale `__pycache__/` contents for removed modules such as `cot_builder` and `generator`
4. stale phase-labeled active test names such as `test_phase6_docs.py`

## Test Command Contract

After the rename, the authoritative package suite command from `references/tonghuikang` is:

```sh
uv run --frozen python -m pytest procedural_reasoner/tests
```

Use the same command shape for future package renames by pointing it at the active package test directory.

Do not treat plain:

```sh
uv run --frozen python -m pytest
```

as the package-health signal here, because `pyproject.toml` currently points default pytest discovery at `.claude`.

## Implementation Tasks

1. Rewrite or add tests first for package naming, prompt metadata, `Candidates` wording, and package-only test-command docs.
2. Rename the package directory, imports, `python -m ...` entrypoints, and active command examples in one pass.
3. Rename active human-facing docs from `Ollama Procedural` to the chosen neutral solver name.
4. Update artifact-root naming so active docs and runtime paths no longer advertise `ollama-procedural-v2`.
5. Restore target-step label and target expression metadata to observation and candidate prompt packets so both current-trace and candidate truth-table surfaces show the active target explicitly.
6. Change compaction prompt wording, compaction parsing, final CoT rendering, and tests to use `Candidates` only.
7. Rename stale active tests to neutral names and update any assertions that still refer to earlier phase labels.
8. Delete stale `.tmp` legacy outputs and compiled leftovers that reference removed builders.
9. Update plan docs and READMEs so the package-specific pytest command is explicit and future rename-safe.
10. Run the narrow rename/contract slices, then the full package test suite, then Ruff.

## Tests To Add Or Rewrite

1. package docs and command examples use only the active package name
2. prompt builders and templates show target-step metadata in observation and candidate packets
3. compaction parsing and final CoT tests accept `#### Candidates` only
4. runtime docs tests reject stale `Ollama Procedural` naming on active surfaces
5. runtime docs tests reject stale artifact roots such as `ollama-procedural-v2`
6. package-doc tests state the correct package-scoped pytest command from `references/tonghuikang`
7. renamed runtime-docs test file still covers mixed `problems_with_cot.jsonl` output behavior
8. no active test or doc path keeps stale phase labels when the file now protects general runtime contracts

## Exit Criteria

1. No active code, tests, docs, or command examples still identify the solver as `Ollama Procedural`.
2. The active package directory, imports, and module entrypoints use the chosen neutral name consistently.
3. Observation and candidate prompt packets once again show target-step metadata everywhere the current trace or candidate truth tables are presented.
4. `Candidates` is canonical across prompts, parser behavior, final CoT output, and tests.
5. Stale generated and compiled residue for removed legacy paths is deleted.
6. The package suite passes via the explicit package-only pytest command, and Ruff is green.
