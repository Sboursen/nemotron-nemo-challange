# Decisions

## D1: Old Report Renderer Is Removed From Final CoT Paths

The rollout removes old report/debug fallback behavior from procedural final CoT paths. Tests that assert `## Target evaluation`, `## Column plan`, raw evidence ids, candidate ids, or report audit labels must be converted or retired as phases progress. No retained old renderer is part of this rollout.

## D2: Subagent-Only Implementation

Concrete implementation is delegated to one subagent at a time. The orchestrator may review docs, assign phases, run verification, and record outcomes, but must not implement reasoner code directly.

## D3: TDD Required Per Phase

Every executable phase starts with a RED public-interface or integration test that describes the compact natural behavior. Only after the test fails for the expected reason may the subagent implement minimal GREEN behavior.

## D4: Manual CoT Anchors Are Behavioral Evidence, Not Golden Text Snapshots

Manual CoT files guide structure, evidence boundaries, status wording, and table families. Implementation tests should prefer structural assertions and required snippets over full exact-prose snapshots.

## D4A: Manual CoT Fixture Freeze

Files under `reasoners/bit_manipulation/plan/manual_cot/` are frozen behavioral/manual CoT anchors. Rollout phases must read them for behavior, structure, evidence boundaries, status wording, and table families, but must not modify them unless the user explicitly unfreezes them. Implementation work changes code, tests, DTOs, validators, and renderer behavior to match those anchors.

## D5: Public Evidence Integrity Beats Token Reduction

Token savings must come from compact prose, grouped materialization, and avoiding repeated schema explanations. Do not remove support rows, evidence rows, mismatch rows, materialization rows, found-formula rows, formula-replay rows, or the final boxed answer.

## D6: Partial Evidence Is A Valid Public State

Partial, weak, alignment-only, fill-only, polarity-caveat, missing-domain, and diagnostic statuses are allowed. They must be rendered with caveats and materialize-for-later wording instead of being upgraded to complete proof.

## D7: Procedural Renderer Only

This rollout targets only procedural/deterministic CoT rendering. Generated rewrite output is outside the rollout scope.

## D8: DTO/Public-Evidence Contract Before Renderer Expansion

The rollout must define public renderer-ready evidence DTO fields before expanding complete unary and composition rendering. Required fields include table kind, status, source, target, row, bit fields, mismatch rows, support ratios, and caveats/missing-domain metadata.
