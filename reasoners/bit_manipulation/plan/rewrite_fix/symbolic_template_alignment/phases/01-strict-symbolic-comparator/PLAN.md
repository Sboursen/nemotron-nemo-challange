# Phase 01 - Strict Symbolic Comparator

Status: ready-for-agent

## Goal

Add a strict structural comparator for generated CoTs against all 11 frozen symbolic anchors and make the current mismatches fail with actionable diagnostics.

## Scope

- Tests/comparator helpers only unless tiny harness wiring is required.
- Compare generated default reasoner output against symbolic anchors, not natural anchors.
- Normalize harmless whitespace/table alignment only.
- Assert section skeleton, table headers, proof keys, ratios, caveat flags, formula replay rows, root validation, and boxed answer.

## Non-Goals

- Do not fix renderer behavior in this phase unless needed to make the comparator executable.
- Do not edit manual anchors.

## Acceptance

- All 11 anchors are covered.
- The current generated output fails strict structural parity for known mismatch classes.
- Failure output names fixture id and discrepancy class.
