# Execution

## 2026-06-09

Status: complete.

Changed files:

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`

TDD notes:

- RED: converted the required fallback/public API tests from old `## Target evaluation` expectations to compact section order assertions: `## Support rows`, `## Query row`, `## Formula Search`, `## Found formula`, `## Formula replay`, and the then-current final-answer section. Added old report-term validator rejection coverage. Initial run failed because the generic fallback still emitted `## Target`, `## Column plan`, `## Steps`, `Visible before:`, and `## Target evaluation`, and validation did not reject those terms.
- GREEN: minimally converted the generic deterministic fallback to compact public section names, added generic formula replay from the existing target replay DTO, removed public candidate-id rendering from generic materialization headings, renamed old report labels, and made validation reject old report/debug labels. Updated omission tests to remove compact semantic summaries instead of raw ids.
- REFACTOR: centralized compact section order and forbidden old-report assertions in `test_fallback_render.py`.

Verification:

- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` (42 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_rewrite_input.py -q` (18 passed)
- PASS: `uv run --frozen pytest reasoners/bit_manipulation/tests/test_public_api.py -q` (4 passed)
- PASS: `uv run --frozen ruff check reasoners/bit_manipulation/rewrite_input.py reasoners/bit_manipulation/tests/test_fallback_render.py`

Converted assertions:

- Required fallback fixtures now assert compact public section order and no old `## Target`, `## Column plan`, `## Target evaluation`, `## Steps`, `Visible before:`, `Pattern bundle`, `Validation:`, `Root-output validation`, or `candidate_` output.
- `0ec17d2e` phase-13 ordering test now checks compact labels inside `## Formula Search` and verifies `## Formula replay` precedes the boxed final answer.
- Validator tests now assert old report terms are forbidden and compact summaries can satisfy materialization/evidence coverage without raw candidate/evidence ids.

Deferred fixtures/caveats:

- Operator-specific natural evidence prose remains intentionally limited for later renderer phases. This phase converts the public contract surface and generic replay/labels without implementing the complete unary/binary/ternary renderers.

Frozen anchors:

- `reasoners/bit_manipulation/plan/manual_cot/` was not modified.

Next phase readiness: phase 03 may start after review of this phase diff.
