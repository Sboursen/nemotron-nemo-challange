# Phase 08: Remove Old Report Renderer

Status: `ready-for-agent`

## Goal

Remove old report-style deterministic fallback behavior from procedural final CoT paths after compact coverage exists for the targeted public cases.

## Scope And Non-Goals

Scope: renderer dispatch, validation, tests, and public API behavior so matched bit-manipulation cases produce compact natural procedural CoT rather than old reports.

Non-goals: preserving backward-compatible old-renderer public behavior; generated rewrite output.

## Subagent Instructions

- Start with RED tests that fail if old report headings or audit labels appear for any targeted fixture.
- Remove compatibility branches instead of adding more exceptions.
- Delete old report renderer paths from final CoT dispatch instead of preserving them behind flags or alternate public exports.
- Treat frozen manual CoT anchors as structure/evidence references only.

## TDD Checklist

- RED: assert required/manual anchor fixtures do not include old headings or raw ids.
- GREEN: remove old report renderer usage for matched cases.
- REFACTOR: simplify renderer dispatch after old paths are gone.

## Acceptance Criteria

- No public fallback output contains `## Column plan`, `## Target`, `## Target evaluation`, `## Steps`, `## Composition observations`, old audit labels, candidate ids, raw evidence ids, or `Target_Explaining_Bundle`.
- `validate_rendered_rewrite` requires compact natural section order for final CoT.
- Public API returns compact natural fallback for covered cases.
- Old report renderer behavior is absent from procedural final CoT dispatch and public fallback output; no retained old report path is part of this rollout.
- Frozen anchors remain unchanged.

## Tests To Run

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_public_api.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_debug_export.py -q`
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_disclosure_contract.py -q`

## Evidence And Caveats

- Do not delete public evidence rows to make the renderer pass token checks.
- Do not preserve old behavior as a public fallback merely because some tests were written for it.
- If coverage gaps remain, mark specific cases as unsupported or `rule_unknown`; do not fall back to old public report output.
- `test_debug_export.py` may remain in the phase command only to verify old output cannot feed public/final CoT paths, not to preserve old renderer behavior.

## Files Likely Touched

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/reasoning.py`
- `reasoners/bit_manipulation/debug_export.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_public_api.py`
- `reasoners/bit_manipulation/tests/test_debug_export.py`

## Orchestrator Verification

Review diff for old-renderer compatibility branches. Run tests and inspect one rendered output from a simple unary, weak unary, binary composition, and ternary composition fixture.
