# Phase 04: Complete Unary Renderer

Status: `ready-for-agent`

## Goal

Generalize compact natural Step_1 unary rendering for complete visible-support cases beyond the narrow `f5d096da` `ROTL_5(IN)` branch.

## Scope And Non-Goals

Scope: complete/direct unary evidence for `NOT`, `SHL`, `SHR`, `ROTL`, and fused public forms where the public DTO packet is complete enough to introduce the column without caveat.

Non-goals: weak/partial evidence and composition operators are handled in later phases.

## Subagent Instructions

- Add a RED fixture or synthetic public-interface test for a complete unary case not covered by `f5d096da`.
- Use the phase 03 public evidence DTO contract; do not bypass it with expression-regex arithmetic.
- Do not route matched unary cases to the old report renderer.
- Treat frozen manual CoT anchors as structure/evidence references only.

## TDD Checklist

- RED: test a non-`f5d096da` complete unary output for compact sections, evidence table before `Col_N`, materialization/root validation where applicable, and no old terms.
- GREEN: implement generalized complete unary rendering.
- REFACTOR: remove the `f5d096da`-only special case if the generalized path covers it.

## Acceptance Criteria

- Complete unary evidence renders movement, same-position, inverted same-position, or fixed-fill tables using approved headers.
- Public formula spelling is normalized, such as `SHR_7`, `ROTL_5`, and fused `NOT_SHR_3`.
- Step_1 uses `IN` as operation source and `OUT` only as evidence/check data.
- No future column, same-wave column, candidate id, or `Target_Explaining_Bundle` appears in the rendered CoT.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_pattern_evidence.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_formula_replay.py -q`

## Evidence And Caveats

- Complete unary status must be based on public OUT-facing evidence, not candidate-self formula-internal evidence.
- `OUT` is check data, not an operation source.
- Do not drop evidence rows.
- If a complete case lacks required DTO fields, return to phase 03 rather than adding ad hoc renderer inference.

## Files Likely Touched

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/patterns.py`
- `reasoners/bit_manipulation/dto.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_pattern_evidence.py`

## Orchestrator Verification

Confirm `f5d096da` still passes through the generalized path or has a clearly temporary deleted special case. Check rendered output for forbidden old terms.
