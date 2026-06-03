# Phase 9: Rewrite Input Shell And Deterministic Fallback CoT Guardrails

Goal: package validated public proof data into `BitRewriteInput`, lock the final answer, and route API output through deterministic fallback CoT/render guardrails with strict answer validation.

This phase must not depend on exact CoT section/template design or optional LLM prompt behavior.

## Local Contracts

This phase depends only on:

- [`contracts_dto_disclosure.md`](contracts_dto_disclosure.md) for validated public proof input and forbidden public/private leaks.
- [`contracts_rewrite_export_calibration.md`](contracts_rewrite_export_calibration.md) for `BitRewriteInput`, deterministic fallback rendering, render validation, and public API text behavior.

## Required Fixture Sweep

Rerun this sweep after every implementation/refinement pass:

- `0031df9c`
- `00066667`
- `000b53cf`
- `01d894fb`
- `004ef7c7`
- `01e395d0`
- `0ec17d2e`

Phase-appropriate fixture behavior: every fixture packages public proof data into `BitRewriteInput`, deterministic fallback CoT/render output preserves the locked answer, and the public API still returns exactly one boxed answer.

## Tests First

Add or extend behavior suites such as:

- `test_rewrite_input.py`
- `test_fallback_render.py`

Behavioral tests:

- `BitRewriteInput` intentionally omits `problem_id`.
- Rewrite input includes public support rows, query row, target input, step summaries, validation summaries, final answer path, raw `final_answer`, and exact `boxed_final_answer`.
- Rewrite input excludes private formula DAG ids, canonical keys, hidden/gold answers, prediction metadata, replay metadata, query-row `OUT`, query-row comparison to `OUT`, raw artifact/debug metadata, full calculation matrices by default, rejected/off-formula candidate framing, old search/deduction fields, and natural-language proof prose.
- Rewrite pruning preserves public DTO integrity and records omission metadata where needed.
- Deterministic fallback CoT/render output is non-empty markdown-like text with exactly one `\boxed{answer}`.
- Deterministic fallback CoT/render output has no strict separate `Answer:` line.
- Render validation rejects JSON-shaped output, missing boxed answer, duplicate/conflicting boxed answers, unknown public aliases, forbidden raw ids, and forbidden private/artifact language.
- All seven fixtures route through rewrite input/fallback and still return exact boxed API answers.

Expected first failure:

- Rewrite input and fallback renderer do not exist.

## Implementation

Create/update:

- `rewrite_input.py`
- `solver.py`

Optional later files only if useful:

- `rewrite.py`
- `client.py`

Implementation behavior:

- Build `BitRewriteInput` only from a disclosure-valid public `BitProofDTO`.
- Lock final answer before rendering.
- Validate rendered output after fallback or optional rewrite.
- If optional LLM support is stubbed, invalid/unavailable LLM output falls back to deterministic fallback CoT/render output.
- Failed proof, disclosure, or rewrite-input packaging still returns `None`; fallback rendering must not repair failed proofs.

## Checklist

- [ ] Tests fail first for missing rewrite input/fallback behavior.
- [ ] BDD/TDD refinement loop reruns the required seven-fixture sweep after each implementation/refinement pass.
- [ ] `BitRewriteInput` omits `problem_id`.
- [ ] Rewrite input includes only public/pruned data and locked answer fields.
- [ ] Deterministic fallback CoT/render output contains exactly one boxed answer for all seven fixtures.
- [ ] Render validator rejects malformed/conflicting/private outputs.
- [ ] Exact boxed API answers still pass for all seven fixtures.
- [ ] Public API writes no artifacts.
- [ ] Full package pytest passes.
- [ ] Ruff format/check pass.
