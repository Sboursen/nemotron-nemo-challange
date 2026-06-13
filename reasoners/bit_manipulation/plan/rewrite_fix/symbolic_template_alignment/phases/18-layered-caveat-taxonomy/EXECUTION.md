# Execution - Phase 18 Layered Caveat Taxonomy

## 2026-06-12 Start

- Status: completed.
- Reason: weak-evidence EDA showed current caveat flags are semantically overloaded. User approved proceeding to TDD implementation with subagents.
- Phase goal: rename/split caveat flags into layered support/scope/dependency/resolution vocabulary while preserving symbolic structure and no-extra-prose behavior.
- Guardrails: no new Step_1 cross-unary/residual/complement section; no fixture-id branches; no public offline EDA labels; no table/proof-key changes except caveat flag tokens.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Expected RED: focused Phase 18 tests fail because generated/manual symbolic output still uses legacy caveat flags.
- Initial implementation changed `rewrite_input.py`, `test_fallback_render.py`, `SYMBOLIC_COT_LANGUAGE.md`, and all manual symbolic anchor files whose caveat vocabulary needed updating.
- RED evidence: focused Phase 18 tests initially failed (`3 failed, 11 passed, 191 deselected`) because generated output and docs still used legacy caveat flag names.
- GREEN evidence after taxonomy implementation: focused Phase 18 tests passed (`14 passed, 191 deselected`); strict comparator passed (`11 passed`); fallback suite passed (`205 passed`); ruff passed; diff-check clean.
- Full-suite regression found by orchestrator: `test_full_validated_correct_accepted_fixture_sweep_public_output_gate` failed because `scope_*` caveat names uppercase to `SCOPE_*`, which contains the old forbidden public debug token `PE_`.
- Diagnosis/fix: renamed the problematic public `scope_*` prefix to safe names:
  - `scope_visible_positions_only` -> `extent_visible_positions_only`
  - `scope_selected_positions_only` -> `extent_selected_positions_only`
  - `scope_derived_column_check` -> `target_derived_column_check`
  - `scope_intermediate_not_output` -> `target_intermediate_not_output`
- Final taxonomy keeps other Phase 18 names unchanged, including `support_weak`, `support_partial`, `support_row_mismatch`, `depends_on_later_composition`, `requires_later_output_validation`, `fixed_fill_masked_by_composition`, and `root_validation_resolves_prior_caveats`.
- Final verification:
  - Focused Phase 18: `15 passed, 191 deselected`.
  - Strict symbolic anchor comparator: `11 passed`.
  - Full fallback renderer suite: `206 passed`.
  - Full bit-manipulation suite: `519 passed`.
  - Ruff: passed for `rewrite_input.py`, `test_fallback_render.py`, and `test_debug_export.py`.
  - `rtk git diff --check`: clean.
- Full accepted-problem public CoT export for inspection: `reasoners/bit_manipulation/.tmp/validated-correct-cot-runs/20260612T220106Z/`.
  - `accepted_target_count`: `1579`.
  - `rendered_output_count`: `1579`.
  - `none_output_count`: `0`.
  - `violation_count`: `0`.
- Tokenizer counts for the exported CoTs were generated with `tokenizer.json`:
  - CSV: `reasoners/bit_manipulation/.tmp/validated-correct-cot-runs/20260612T220106Z/token_counts.csv`.
  - Full JSON: `reasoners/bit_manipulation/.tmp/validated-correct-cot-runs/20260612T220106Z/token_counts.json`.
  - Summary JSON: `reasoners/bit_manipulation/.tmp/validated-correct-cot-runs/20260612T220106Z/token_count_summary.json`.
  - `cot_count`: `1579`; min `1115`; median `3522`; mean `3654.95`; p90 `5123`; p95 `5568`; p99 `8860`; max `9972`; total `5771161`.
- Scratch files created by subagents: none. Export/token artifacts are under the approved `.tmp` tree.
