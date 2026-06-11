# Execution

## Phase Start

- Status: completed.
- Started: 2026-06-11.
- Assigned subagent slice: implementer, render anchor-specific caveat/status wording for weak, partial, fill-only, alignment-only, and polarity-aware evidence.
- Scope guard: keep support ratios, mismatch rows, missing domains, and materialize-for-later honesty visible; avoid old report/debug terms.
- Expected RED: caveat tests fail because rendered wording currently collapses anchor-specific cases into generic limited wording.

## Phase Result

- Changed files: `reasoners/bit_manipulation/rewrite_input.py`, `reasoners/bit_manipulation/tests/test_fallback_render.py`.
- RED evidence: focused caveat tests failed before implementation because rendered caveat/status wording lacked terms such as `weak visible support` and `selected positions only`.
- GREEN evidence: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with `115 passed, 13 xfailed`; `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q` passed with `64 passed`; `uv run --frozen pytest reasoners/bit_manipulation/tests -q` passed with `425 passed, 13 xfailed`; `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py` passed.
- Reviewer notes: support ratios, mismatch rows, missing-domain text, and materialize-for-later honesty remain visible; obsolete `567e3da4` xfail marker removed because Phase 04 made the tripwire pass.
- Result: complete.
