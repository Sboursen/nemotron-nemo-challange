# Execution

## 2026-06-09

Subagent: implementation subagent in current session.

Status: complete.

Changed files:

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_public_api.py`
- `reasoners/bit_manipulation/tests/test_debug_export.py`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/phases/08-remove-old-report-renderer/EXECUTION.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/EXECUTION.md`

TDD notes:

- RED: expanded fallback/public/debug-export tests to sweep covered compact fixtures for absence of old report/debug terms and expanded validator rejection for `## Column plan`, `## Target`, `## Target evaluation`, `## Steps`, `## Composition observations`, legacy audit labels, `candidate_`, raw evidence-id prefixes, `IO_VPO_`/`VPO_`, and `Target_Explaining_Bundle`. The validator test failed for the newly covered old terms before implementation.
- GREEN: removed remaining old public renderer branches that emitted visible-observation summaries, linked-observation summaries, evidence bundles, old observation ids, and old root-validation section output. Tightened `validate_rendered_rewrite` to require compact natural top-level section order and reject expanded old report/debug terms.
- REFACTOR: deleted old visible-observation public-render helper functions and removed the old `Evidence bundle:` validation-summary compatibility allowance.

Verification:

- RED observed: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_compact_fallback_outputs_have_no_old_report_or_debug_terms reasoners/bit_manipulation/tests/test_fallback_render.py::test_render_validation_rejects_old_report_terms -q` failed before implementation because expanded old terms were not validator-forbidden.
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_compact_fallback_outputs_have_no_old_report_or_debug_terms reasoners/bit_manipulation/tests/test_fallback_render.py::test_render_validation_rejects_old_report_terms -q` (30 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_public_api.py::test_public_api_outputs_no_old_report_or_debug_terms -q` (1 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` (71 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_public_api.py -q` (5 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_debug_export.py -q` (22 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q` (64 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests -q` (381 passed)
- PASS: `uv run --frozen ruff format reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py reasoners/bit_manipulation/tests/test_public_api.py reasoners/bit_manipulation/tests/test_debug_export.py`
- PASS: `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py reasoners/bit_manipulation/tests/test_public_api.py reasoners/bit_manipulation/tests/test_debug_export.py`

Old behavior removal:

- Public fallback/final CoT output no longer has a public old-report path for visible-observation summaries, evidence bundles, linked observation ids, root-validation sections, or composition observation/debug sections.
- `validate_rendered_rewrite` now requires compact natural section order: support rows, query row, formula search, found formula, formula replay, final answer.
- No old report renderer helper was retained for public output. Internal DTO candidate/evidence identifiers remain only in rewrite-input data and validator coverage bookkeeping; they are rejected from rendered public text.

Evidence preservation:

- Renderer-ready public evidence rows, mismatch rows, support ratios, caveats, and support-row `OUT` as check data remain rendered by compact unary/composition tables.
- `OUT` remains check data only, not an operation source.

Manual CoT freeze:

- Read-only anchors under `reasoners/bit_manipulation/plan/manual_cot/` were not modified; `rtk git diff -- reasoners/bit_manipulation/plan/manual_cot` was empty.

Notes:

- Existing unrelated worktree changes were present outside this phase's touched files and were left unchanged.
- Phase 09 may start after review; token invariant/progress work can build on compact-only public renderer behavior.
