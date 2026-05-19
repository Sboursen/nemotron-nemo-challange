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
- alignment with the old reasoner is tracked in `plan/alignment_with_old_reasoner/technical_implementation_checklist.md`
- residual verification issues from the latest alignment pass are tracked in `plan/alignment_with_old_reasoner/remaining_issues.md`

## Alignment Plan Status

The recent alignment pass moved the implementation closer to the procedural formula-blind trace architecture:

- runtime no longer directly imports private formula replay for request construction
- `Pipeline.run_step(...)` delegates to the private solver step path instead of directly sequencing public phases
- `PrivateSolver.run_step(...)` no longer builds grounded summaries inside the step loop
- `ArtifactWritingRunner` builds step grounding after solver execution
- problem-level grounding now requires a public `final_answer_path` derived from materialized public columns instead of falling back to supplied answer/formula fields
- candidate expression source validation was added across validation, planning, and evaluation paths
- raw Step 1 detector naming now maps to Step 1 detector families
- selector-split detection now evaluates ordered true/false source assignments
- rewrite final-answer validation is stricter than substring presence

Do not treat the alignment checklist as fully complete without also checking `remaining_issues.md`. Known remaining concerns include public/request APIs that still expose `final_formula`, `target_value`, and `final_answer`; batch outputs that still include `gold_answer`; deduction still depending on private `candidate_plans`; coverage fallback policy needing a sharper "needed for bounded progress" gate; and solver injection being constructor-based rather than exactly matching the checklist wording.

## Rewrite Direction

- grounded summaries remain structured public records
- rewrite input is the grounded problem summary
- rewrite output target is final markdown CoT, not rewrite JSON
- rewrite is intended to run through Nemotron via Ollama's OpenAI-compatible chat-completions endpoint
- rewrite thinking is enabled by default and can be disabled with `--no-rewrite-think`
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

## Investigation Runtime

Run validated bit-manipulation investigation rows through the package-native runtime with:

- `uv run --frozen python -m procedural_cot_reasoner.runtime.cli --id 0031df9c --rewrite-missing-client-policy skip`
- `uv run --frozen python -m procedural_cot_reasoner.runtime.cli --limit 5 --batch-id smoke --rewrite-missing-client-policy skip`
- `uv run --frozen python -m procedural_cot_reasoner.runtime.cli --id 01e395d0 --rewrite-model nemotron-3-nano:30b-cloud --rewrite-timeout-seconds 900 --rewrite-top-p 0.95`

Batch artifacts are written under `procedural_cot_reasoner/.tmp/procedural-cot-reasoner/batches/<batch-id>/` by default, including `run_summary.jsonl`, `problems_with_cot.jsonl`, and per-problem run directories under `runs/`.

## Verification

Run these from `references/tonghuikang/`:

- `uv run --frozen pytest procedural_cot_reasoner/tests -q`
- `uv run --frozen ruff format procedural_cot_reasoner`
- `uv run --frozen ruff check procedural_cot_reasoner`
