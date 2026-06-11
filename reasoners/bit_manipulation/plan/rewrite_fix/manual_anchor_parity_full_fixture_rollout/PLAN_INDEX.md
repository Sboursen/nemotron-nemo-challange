# Manual Anchor Parity And Full Fixture Rollout Plan Index

Plan root: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/`

Purpose: eliminate rendered-vs-manual CoT discrepancies and render every validated-correct accepted canonical bit-manipulation fixture, using sequential TDD vertical slices. The 23 rows with `validated_correct=false` and `correct=false` are excluded from the active rendered target.

Source docs reviewed:

- `reasoners/bit_manipulation/plan/nomenclature.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/PLAN_INDEX.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/PLAN.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/QUESTIONS.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/DECISIONS.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/EXECUTION.md`
- Prior rollout phase docs under `compact_natural_renderer_rollout/phases/`

Manual anchor rule: files under `reasoners/bit_manipulation/plan/manual_cot/` are behavioral anchors. Subagents may read them for behavior, structure, evidence boundaries, status wording, and formula replay shape. Do not edit them casually; explicit contract-normalization or table/prose corrections must be documented.

Phase sequence:

| Phase | Status | Focus |
| --- | --- | --- |
| `01-manual-anchor-parity-harness` | `ready-for-agent` | Add fixture-specific parity tests for all 11 manual anchors, including the six missing dedicated fixtures. |
| `02-expanded-formula-rendering` | `ready-for-agent` | Expand found-formula rendering to match manual anchors instead of column-only formulas. |
| `03-composite-replay-source-substitution` | `ready-for-agent` | Render formula replay calculations with substituted source values while preserving duplicate rows and order. |
| `04-anchor-specific-caveat-wording` | `ready-for-agent` | Preserve anchor-specific weak/partial/fill/alignment/polarity caveats instead of generic limited wording. |
| `05-all-anchor-semantic-comparator` | `ready-for-agent` | Add final all-anchor semantic comparator and gate all 11 manual fixtures. |
| `06-classify-none-fixtures` | `ready-for-agent` | Confirm and lock the 23 invalid excluded rows rejected by input acceptance. |
| `07-invalid-fixture-exclusion-target-policy` | `ready-for-agent` | Enforce invalid-row exclusion and active sweep target selection for validated-correct accepted rows. |
| `08-full-canonical-sweep-gate` | `ready-for-agent` | Gate all validated-correct accepted canonical fixtures with strict invariants. |

Execution rule: one implementation subagent at a time, in phase order, with TDD RED/GREEN/REFACTOR verification before advancing. No parallel subagents. Old public report/debug behavior must not be reintroduced.
