# Questions

## Non-Blocking

- Should unsupported-family fixes be split further after classification if one family proves much larger than expected? Non-blocking: phase 07 may create nested phase notes if needed, but should still proceed by vertical fixture slices.
- How strict should prose comparison be for anchor-specific caveats? Default: assert required phrases/status semantics and forbidden overclaims, not full exact-prose snapshots.

## Answered By Existing Docs And Session Results

- Manual CoT files under `reasoners/bit_manipulation/plan/manual_cot/` are frozen read-only anchors.
- Old public report/debug behavior is forbidden and must not be reintroduced.
- The renderer remains procedural/deterministic compact natural CoT, not LLM-generated output.
- `OUT` is evidence/check data only, never an operation source.
- Formula replay must preserve mandatory rows and duplicate rows/order.
- Current canonical status is `1579/1602` rendered public outputs and `23` `None` outputs.
- Current manual deep comparison status is `f5d096da` PASS and 10 WARN fixtures.

## Answered By Pre-Plan Cleanup

- The exact 23 canonical `None` fixture ids are now known: `0df8306a`, `101410e4`, `177b7d80`, `257e7158`, `2841d283`, `288c7eca`, `4b8f6727`, `5791e7c4`, `5a6dd286`, `6abc8047`, `78616706`, `82d937aa`, `8631d7b6`, `955e8713`, `9b1761fb`, `a84ac590`, `ccf02dee`, `cf5b4ab4`, `d9ce7d0d`, `e3590284`, `e5bb9b26`, `f507b7f1`, and `fee5976e`.
- Family counts from canonical `phase_label`: `phase1_base=4`, `phase2_binary=7`, `phase3_ternary=3`, `phase4_nested_binary=4`, `phase5_residual=5`.
- All 23 currently fail before rendering with `Bit-manipulation investigation row is not an accepted validated row.` They have `validated_correct=false`, so the immediate support gap is `input_acceptance_gate`, not a compact-renderer `None` after DTO construction.
