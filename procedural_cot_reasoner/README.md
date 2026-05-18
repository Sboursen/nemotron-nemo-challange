# Procedural CoT Reasoner

`procedural_cot_reasoner` is the active standalone package for the procedural formula-blind trace solver.

## Purpose

The package implements the frozen phase boundaries for:

- observation analysis -> seed planning -> public `ObservationOutput`
- candidate planning -> candidate evaluation -> public `CandidateOutput`
- role-aware deduction -> grounding -> optional rewrite

## Current Runtime Status

- runtime modules are present in this package and are the active implementation target
- the authoritative source order is `companion_spec.md`, then `architecture.md`, then `implementation_strategy.md`, then `research.md`
- `claude_oneshot_implementation_report.md` is historical context only and is not a substitute source of truth

## Rewrite Direction

- grounded summaries remain structured public records
- rewrite input is the grounded problem summary
- rewrite output target is final markdown CoT, not rewrite JSON
- rewrite is intended to run through Nemotron via Ollama-compatible client plumbing
- rewrite may be disabled explicitly
- rewrite enabled without a compatible client fails clearly unless the caller explicitly chooses skip policy

## Artifact Policy

- new-package artifacts must live under `procedural_cot_reasoner/.tmp/`
- this package must not write runtime artifacts under the legacy `procedural_reasoner` scratch tree
- recommended roots are `procedural_cot_reasoner/.tmp/procedural-cot-reasoner/` and `procedural_cot_reasoner/.tmp/logs/`
- `ArtifactWritingRunner` writes per-run structured outputs under `procedural_cot_reasoner/.tmp/procedural-cot-reasoner/<run-id>-<problem-id>/`
- `ArtifactWritingRunner` rejects explicit artifact/log roots under the legacy `procedural_reasoner` scratch tree
- successful runs persist grounded summaries, final markdown, per-step public phase outputs, validation errors, and rewrite prompt/response artifacts when rewrite executes
- failed runs persist the same available phase outputs plus `failure.json` and a run log under `procedural_cot_reasoner/.tmp/logs/`

## Verification

Run these from `references/tonghuikang/`:

- `uv run --frozen pytest procedural_cot_reasoner/tests -q`
- `uv run --frozen ruff format procedural_cot_reasoner`
- `uv run --frozen ruff check procedural_cot_reasoner`
