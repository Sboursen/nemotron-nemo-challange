# Execution - Phase 17 Restore Operation-Faithful Evidence Scoring

## 2026-06-12 Start

- Status: completed.
- Reason: user identified Phase 16 as overcorrecting by narrowing useful partial/strong operation-faithful evidence to tiny perfect slices. The actual issue is genuinely weak evidence where most checked bits/rows mismatch.
- Decision: classify support by checked bit cells, not binary row success only.
- Thresholds: `weak <20%`, `partial 20%..<60%`, `strong 60%..<100%`, `match 100%`.
- Public row statuses may be `match`, `strong`, `partial`, `weak`.
- Aggregate caveats: `100% => none`, `60%..<100% => row_mismatch`, `20%..<60% => partial_support,row_mismatch`, `<20% => weak_support,row_mismatch`.
- Guardrail: prefer widest operation-faithful visible slice when support is strong/perfect; do not narrow solely to make support perfect.
- Guardrail: preserve symbolic structure, table families, proof keys, visible-trace-only evidence, no prose, no fixture-id branches, no root-validation back-propagation.
- Scratchpad requirement: any scratch files must be under `reasoners/bit_manipulation/.tmp/` only.
- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`, `reasoners/bit_manipulation/plan/manual_cot/SYMBOLIC_COT_LANGUAGE.md`, `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-567e3da4.md`, `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-ffa4e736.md`, and `reasoners/bit_manipulation/plan/manual_cot/manual-symbolic-cot-ffce9e31.md`.
- RED evidence: focused Phase 17 tests initially failed (`4 failed, 187 deselected`) because Phase 16 behavior still over-narrowed strong broader evidence and retained old caveat behavior.
- GREEN evidence: focused Phase 17 tests passed (`4 passed, 187 deselected`).
- Strict symbolic anchor comparator after this slice: `11 passed`.
- Full fallback render suite after this slice: `191 passed`.
- Full bit-manipulation test suite after this slice: `504 passed`.
- Ruff passed for `rewrite_input.py`, `test_fallback_render.py`, and `test_debug_export.py`.
- `rtk git diff --check`: clean.
- Manual anchor updates: restored broad strong operation-faithful evidence for `ffce9e31` and `567e3da4`; updated `ffa4e736` weak/strong support classification where bit-cell support is strong; retained symbolic structure and no prose.
- Classification examples: `ffce9e31 SHL_6` broad `15/16` => `row_mismatch` only; `ffce9e31 ROTL_2` broad `59/64` => `row_mismatch` only; `567e3da4 ROTL_4` broad `70/72` => `row_mismatch` only; `567e3da4 NOT_SHL_7` remains `partial_support,row_mismatch`; selected `ffa4e736` blocks remove inappropriate `weak_support` where support is strong.
- Scratch files: none reported by implementation subagent.
