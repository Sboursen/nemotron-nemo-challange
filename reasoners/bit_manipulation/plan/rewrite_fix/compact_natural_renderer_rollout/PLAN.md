# Compact Natural Renderer Rollout

## Goal

Replace old report/debug deterministic fallback behavior with the compact natural procedural CoT renderer described by `model_cot_template.md`, using phase-by-phase TDD implementation by subagents.

The rollout must treat the existing `f5d096da` compact slice as the baseline to expand from, not as a special case that coexists indefinitely with the old report renderer.

## Scope

- Procedural/deterministic fallback CoT rendering for bit manipulation.
- Rewrite-input/render validation changes needed for compact public output.
- Public renderer-ready evidence packet behavior needed by the fallback.
- DTO/public-evidence contract work needed for renderer-ready table metadata.
- Fixture-driven behavior using frozen manual CoT anchors under `reasoners/bit_manipulation/plan/manual_cot/`.
- Implementation work updates code, tests, DTOs, and validators to match frozen anchor behavior and structure.

## Non-Goals

- No LoRA, Kaggle, or training-script changes.
- No old report/debug fallback preservation as a long-term behavior.
- No deletion of evidence rows to reduce tokens.
- No generated rewrite output. This rollout targets only the procedural/deterministic renderer.
- No changes to frozen manual CoT anchors unless the user explicitly unfreezes them.
- No exact full-prose golden snapshots from manual anchors; tests should assert structure, public fields, evidence boundaries, and required snippets.
- No support-row `OUT` as an operation source.
- No hidden query-row `OUT`, gold answer, private formula DAG ids, canonical structural keys, raw evidence ids, or candidate ids in rendered CoT.

## Operating Model

- The orchestrator coordinates, delegates, reviews, and records outcomes in `EXECUTION.md`.
- The orchestrator must not implement concrete code changes directly.
- Each implementation phase is performed by one subagent using TDD.
- Delegate at most one subagent at a time; never run parallel subagents.
- Each subagent starts with a failing public-interface or integration test, implements the minimal green change, and refactors only after green.
- The orchestrator verifies with the phase test commands and records results before starting the next phase.

## Evidence Constraints

- Use `query_input`, `computed_query_value`, `support-row OUT`, `checked bit positions`, `source IN positions`, `checked OUT positions`, `OUT bits`, `expected OUT bits`, `forced OUT bits`, `majority OUT bits`, `selected operand bits`, and `full value` as defined in `nomenclature.md`.
- Weak, partial, alignment-only, fill-only, polarity-caveat, or masked evidence must stay explicitly limited.
- Do not say weak or partial Step_1 evidence proves or establishes the full operation.
- Preserve mismatch rows, support ratios, missing-domain metadata, and evidence caveats.
- Support-row `OUT` is check data only, never an operation source.
- Evidence rows must not be deleted to save tokens.
- DTO/public-evidence rows must carry table kind, status, source, target, row fields, support ratios, mismatch rows, and caveats needed for honest compact output.
- Weak, partial, alignment, fill, polarity, and missing-domain evidence must remain limited in both DTOs and rendered prose.

## Acceptance Summary

The rollout is complete when procedural/deterministic fallback output for the anchor fixtures follows compact natural CoT structure, validates with exactly one boxed answer, hides old report identifiers, renders complete and weak evidence honestly, supports unary plus `AND`/`XOR`/`OR`/`MAJ`/`CHOICE`, removes the old report renderer from matched bit-manipulation final CoT paths, and leaves frozen manual CoT anchors unchanged.
