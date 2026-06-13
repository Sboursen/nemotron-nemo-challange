# Phase 03 - Materialization and Table Skeleton Alignment

Status: ready-for-agent

## Goal

Align symbolic section skeletons and materialization table grouping with the frozen symbolic anchors.

## Scope

- Render grouped materialization sections such as `#### Step_1 materialization` when a step materializes multiple columns together.
- Avoid extra `#### Col_N evidence` sections for composition/root steps when the symbolic template uses domain subsections or direct root validation instead.
- Prefer combined materialization tables with all newly materialized columns in one table when the step introduces multiple columns.
- Keep generalized logic based on step/materialization structure; do not branch by fixture id.

## Non-Goals

- Do not solve all evidence row-selection/ratio mismatches in this phase.
- Do not edit frozen anchors.
- Do not copy anchor text into production output.

## Acceptance

- Focused tests for representative multi-column anchors show `#### Step_1 materialization` and combined materialization table headers.
- Strict comparator failure classes/counts improve for section skeleton and materialization table header mismatches.
- `f5d096da` remains strict-pass.
