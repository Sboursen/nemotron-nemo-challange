# Phase 08 - Masked Fixed-Fill Row Format

Status: ready-for-agent

## Goal

Close the remaining `567e3da4` strict parity mismatch by aligning composition-masked fixed-fill row formatting for `NOT_SHL_*` evidence.

## Scope

- Render composition-masked fixed-fill rows with only the checked/masked bit positions that are public evidence, rather than the entire fill region.
- Preserve generalized logic based on visible checked positions and composition masking, not fixture id.
- Add focused RED/GREEN tests for the `567e3da4` fixed-fill row and strict parity closure.

## Non-Goals

- Do not solve selected-slice discovery for other anchors.
- Do not change formula/replay/root-validation semantics.
- Do not edit manual anchors.

## Current Mismatch Target

- `567e3da4`: generated fixed-fill row is `b6..b0` / `1111111` / `0010011`; symbolic anchor expects masked checked positions `b6..b4,b1..b0` / `111 / 11` / `001 / 11`.

## Acceptance

- Focused Phase 08 test passes.
- `567e3da4` passes strict structural comparator.
- Strict comparator pass count improves.
- Ruff passes.
- Scratch files, if needed, are only under `reasoners/bit_manipulation/.tmp/`.
