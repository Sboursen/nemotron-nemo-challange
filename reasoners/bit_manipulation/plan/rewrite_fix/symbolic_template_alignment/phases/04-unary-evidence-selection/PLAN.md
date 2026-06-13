# Phase 04 - Unary Evidence Selection and Headers

Status: ready-for-agent

## Goal

Align unary evidence selection, table headers, row labels, and symbolic proof lines with the frozen symbolic anchors.

## Scope

- Prefer symbolic-anchor-style selected visible movement rows over broad full-width/fixed-fill checks when public evidence requires selected slices.
- Render inverted movement tables with `NOT IN bits` when the expression or evidence requires inverted movement.
- Render fixed-fill headers and row labels in symbolic-anchor form: `checked bit positions`, `SHR_N high fill`, `SHL_N low fill`, `NOT_SHL_N low fill`, etc.
- Align movement source/target bit formatting and offset signs with symbolic anchors.
- Keep generalized logic based on operator, source refs, target/check kind, ratios, mismatches, and available public evidence; do not branch by fixture id.

## Non-Goals

- Do not solve all composition-domain orientation mismatches in this phase.
- Do not edit frozen anchors.
- Do not copy anchor text into production output.

## Acceptance

- Focused tests for representative unary evidence cases pass.
- At least one additional frozen anchor beyond `f5d096da` passes strict structural parity, or strict mismatch classes are materially reduced for unary anchors.
- Public-output validation and ruff remain green.
