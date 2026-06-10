# Phase 04: Anchor-Specific Caveat Wording

Status: `ready-for-agent`

## Goal

Render anchor-specific caveat/status wording for weak, partial, fill-only, alignment-only, and polarity-aware evidence instead of generic limited wording.

## Scope And Non-Goals

Scope: caveat/status selection and compact prose around materialize-for-later decisions.

Non-goals: do not overclaim weak Step_1 evidence as a complete proof; do not delete mismatch or missing-domain data.

## Subagent Instructions

- Start from phase 01/05 comparator failures tied to caveat semantics.
- Use `nomenclature.md` terms: weak visible support, partial visible support, materialized operand, fill-only, alignment-only, polarity-aware alignment.
- Keep support ratios, mismatch rows, and missing domains visible.

## TDD Checklist

- RED: assert required caveat semantics for affected anchors and forbidden overclaims.
- GREEN: render caveat-specific wording from public evidence metadata.
- REFACTOR: keep wording rules deterministic and table-driven where possible.

## Acceptance Criteria

- Weak/partial/fill/alignment/polarity cases render distinct caveats when manual anchors distinguish them.
- Generic `limited` wording no longer hides anchor-specific status.
- No rendered text claims partial Step_1 evidence establishes the full operation.
- Old report/debug terms remain absent.

## Files Likely Touched

- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`

## Orchestrator Verification

Run focused caveat tests, fallback render tests, and disclosure/validation tests before phase 05.
