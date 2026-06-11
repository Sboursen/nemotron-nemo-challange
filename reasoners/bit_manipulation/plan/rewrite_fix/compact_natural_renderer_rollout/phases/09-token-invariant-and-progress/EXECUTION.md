# Execution

Date: 2026-06-09

Subagent: implementation subagent in current session.

## Changes

- Added renderer invariant tests for root-only `OUT full value`, formula replay row completeness/order, and duplicate computed-value preservation in replay rows.
- Tightened `validate_rendered_rewrite` to reject non-root materialization headers containing `OUT full value` and to require every target formula replay row in order.
- Kept token checks evidence-preserving; no support rows, evidence rows, mismatch rows, materialization rows, formula rows, or boxed answers were removed.
- Frozen manual CoT anchors under `reasoners/bit_manipulation/plan/manual_cot/` were not edited.

## RED/GREEN

- RED observed: new focused tests failed because the validator accepted a non-root `OUT full value` table and accepted formula replay row omission.
- GREEN: focused invariant tests passed after validator enforcement.

## Token And Invariant Metrics

Tokenizer: `tokenizer.json` via `tokenizers.Tokenizer.from_file`.

Canonical required plus covered anchor rendered outputs:

| fixture | current tokens | chars | manual tokens | manual ratio | validation errors | old report terms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0031df9c | 1423 | 2658 | n/a | n/a | 0 | 0 |
| 00066667 | 3467 | 7617 | n/a | n/a | 0 | 0 |
| 000b53cf | 4488 | 9357 | n/a | n/a | 0 | 0 |
| 01d894fb | 3505 | 7228 | n/a | n/a | 0 | 0 |
| 004ef7c7 | 5808 | 12075 | n/a | n/a | 0 | 0 |
| 01e395d0 | 5567 | 11672 | 5213 | 1.068 | 0 | 0 |
| 0ec17d2e | 8798 | 18411 | n/a | n/a | 0 | 0 |
| f5d096da | 1105 | 2205 | 1112 | 0.994 | 0 | 0 |
| 780bf5c8 | 2847 | 6269 | 2989 | 0.952 | 0 | 0 |
| 0311b798 | 3820 | 8261 | 2816 | 1.357 | 0 | 0 |
| 034fb629 | 4314 | 8669 | 3201 | 1.348 | 0 | 0 |

All manual-anchor fixture rendered outputs also validated with zero renderer errors. Token ratios versus frozen manual anchors:

| fixture | current tokens | manual tokens | ratio |
| --- | ---: | ---: | ---: |
| 01e395d0 | 5567 | 5213 | 1.068 |
| 0311b798 | 3820 | 2816 | 1.357 |
| 034fb629 | 4314 | 3201 | 1.348 |
| 567e3da4 | 3851 | 3611 | 1.066 |
| 780bf5c8 | 2847 | 2989 | 0.952 |
| d6f4e854 | 3904 | 3589 | 1.088 |
| e98106b7 | 4744 | 4569 | 1.038 |
| f5d096da | 1105 | 1112 | 0.994 |
| fa3cd146 | 10315 | 6829 | 1.510 |
| ffa4e736 | 4989 | 4082 | 1.222 |
| ffce9e31 | 3513 | 3373 | 1.042 |

The largest prose/token sinks are high-depth residual formulas (`fa3cd146`) and ternary tables where current procedural output preserves complete evidence rows and explicit materialization/root-check tables. No mandatory evidence was removed for token savings.

## Fixture Sweep

Full canonical public API sweep over `investigations/bit_manipulation/problems.jsonl`:

- `canonical_total=1602`
- `public_api_outputs=1579`
- `invalid_excluded_rows=23` after later input-acceptance policy review
- `mismatched_boxed=0`
- `multibox=0`
- `old_report_term_outputs=0`
- Invalid excluded rows by phase label: `phase1_base=4`, `phase2_binary=7`, `phase3_ternary=3`, `phase4_nested_binary=4`, `phase5_residual=5`.

Invalid excluded row ids:

- `0df8306a`, `101410e4`, `177b7d80`, `257e7158`, `2841d283`, `288c7eca`, `4b8f6727`, `5791e7c4`, `5a6dd286`, `6abc8047`, `78616706`, `82d937aa`, `8631d7b6`, `955e8713`, `9b1761fb`, `a84ac590`, `ccf02dee`, `cf5b4ab4`, `d9ce7d0d`, `e3590284`, `e5bb9b26`, `f507b7f1`, `fee5976e`.

## Verification

- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_render_validation_rejects_non_root_out_full_value_table reasoners/bit_manipulation/tests/test_fallback_render.py::test_render_validation_rejects_formula_replay_row_omission reasoners/bit_manipulation/tests/test_fallback_render.py::test_formula_replay_preserves_all_columns_in_order_and_duplicate_values -q` (3 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` (74 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_reasoning_integration.py -q` (6 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_final_answer.py -q` (24 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q` (64 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q` (15 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests -q` (384 passed)
- PASS: `uv run --frozen ruff format reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`
- PASS: `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`

## Residual Risks

- Later review identified the 23 non-rendered raw rows as invalid excluded rows with `validated_correct=false` and `correct=false`, rejected before DTO/rewrite/rendering. They are outside the active validated-correct accepted target unless a future policy revalidates them.
- Token ratios above 1.0 against some manual anchors are accepted caveats because the procedural renderer preserves explicit evidence/materialization rows rather than trimming required support data.
