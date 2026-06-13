# Phase 05 - Composition Domain Structure

Status: ready-for-agent

## Goal

Align composition-domain section structure, control/source orientation, labels, and symbolic proof lines with the frozen symbolic anchors.

## Scope

- Suppress extra `#### Col_N evidence` headings when symbolic anchors use domain subsections or direct root validation.
- Render domain subsections such as `#### Force-zero domain`, `#### Follow domain`, `#### Force-one domain`, and `#### Invert domain` in anchor order.
- Orient binary-domain headers according to symbolic anchor semantics: e.g. AND can use one operand as control and the other as source even when the operation is commutative.
- Use `forced_output` vs `expected_output` read-rule names to match domain semantics.
- Align ternary labels such as `MAJ OUT bits` and `CHOICE OUT bits`.
- Keep generalized logic based on operator/domain/control/source roles; do not branch by fixture id.

## Non-Goals

- Do not solve all unary selected-slice row choices.
- Do not edit frozen anchors.
- Do not copy anchor text into production output.

## Acceptance

- Focused tests for representative AND/OR/XOR/MAJ/CHOICE domain structures pass.
- Strict comparator improves for composition-heavy anchors or reduces section/proof-line mismatch classes.
- Public-output validation and ruff remain green.
