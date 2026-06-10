# Manual Anchor Parity And Full Fixture Rollout Plan Index

Plan root: `reasoners/bit_manipulation/plan/rewrite_fix/manual_anchor_parity_full_fixture_rollout/`

Purpose: eliminate rendered-vs-manual CoT discrepancies and move canonical public rendering from `1579/1602` to `1602/1602`, using sequential TDD vertical slices.

Source docs reviewed:

- `reasoners/bit_manipulation/plan/nomenclature.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/PLAN_INDEX.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/PLAN.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/QUESTIONS.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/DECISIONS.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/EXECUTION.md`
- Prior rollout phase docs under `compact_natural_renderer_rollout/phases/`

Frozen anchor rule: files under `reasoners/bit_manipulation/plan/manual_cot/` are read-only manual CoT anchors. Subagents may read them for behavior, structure, evidence boundaries, status wording, and formula replay shape, but must not edit them.

Phase sequence:

| Phase | Status | Focus |
| --- | --- | --- |
| `01-manual-anchor-parity-harness` | `ready-for-agent` | Add fixture-specific parity tests for all 11 manual anchors, including the six missing dedicated fixtures. |
| `02-expanded-formula-rendering` | `ready-for-agent` | Expand found-formula rendering to match manual anchors instead of column-only formulas. |
| `03-composite-replay-source-substitution` | `ready-for-agent` | Render formula replay calculations with substituted source values while preserving duplicate rows and order. |
| `04-anchor-specific-caveat-wording` | `ready-for-agent` | Preserve anchor-specific weak/partial/fill/alignment/polarity caveats instead of generic limited wording. |
| `05-all-anchor-semantic-comparator` | `ready-for-agent` | Add final all-anchor semantic comparator and gate all 11 manual fixtures. |
| `06-classify-none-fixtures` | `ready-for-agent` | Classify the 23 canonical `None` fixture ids by unsupported family and public DTO/rendering gap. |
| `07-unsupported-family-public-dto-renderer-support` | `ready-for-agent` | Implement missing fixture families through public DTO plus compact natural renderer support. |
| `08-full-canonical-sweep-gate` | `ready-for-agent` | Gate full canonical sweep at `1602/1602` rendered public outputs with strict invariants. |

Execution rule: one implementation subagent at a time, in phase order, with TDD RED/GREEN/REFACTOR verification before advancing. No parallel subagents. Old public report/debug behavior must not be reintroduced.
