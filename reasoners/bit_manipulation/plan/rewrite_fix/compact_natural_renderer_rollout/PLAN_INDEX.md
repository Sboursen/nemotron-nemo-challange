# Compact Natural Renderer Rollout Plan Index

Plan root: `reasoners/bit_manipulation/plan/rewrite_fix/compact_natural_renderer_rollout/`

Purpose: replace old report/debug deterministic fallback behavior with the compact natural procedural CoT renderer contract, using sequential subagent TDD phases.

Source docs reviewed:

- `reasoners/bit_manipulation/plan/nomenclature.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/model_cot_template.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/reasoner_code_change_plan.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/llm_rewrite_dto_prompt_contract.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/natural_substep_proof_plan.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/manual_cot_template_session_progress_report.md`
- `reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-*.md`

Frozen anchor rule: `reasoners/bit_manipulation/plan/manual_cot/` files are read-only behavioral/manual CoT anchors for this rollout unless the user explicitly unfreezes them.

Phase sequence:

| Phase | Status | Focus |
| --- | --- | --- |
| `01-lock-f5d096da-baseline` | `ready-for-agent` | Lock compact `f5d096da` as the public renderer baseline and reject old report/debug terms. |
| `02-convert-fallback-contract-tests` | `ready-for-agent` | Convert fallback tests away from old report sections toward compact natural CoT structure. |
| `03-public-evidence-dto-contract` | `ready-for-agent` | Define renderer-ready DTO/public-evidence fields before renderer expansion. |
| `04-complete-unary-renderer` | `ready-for-agent` | Generalize complete Step_1 unary rendering beyond `f5d096da`. |
| `05-weak-partial-unary-evidence` | `ready-for-agent` | Render weak/partial/alignment/fill unary evidence without overclaiming. |
| `06-binary-composition-rendering` | `ready-for-agent` | Render `XOR`, `AND`, and `OR` public composition domains. |
| `07-ternary-composition-rendering` | `ready-for-agent` | Render `MAJ` and `CHOICE` public composition packets. |
| `08-remove-old-report-renderer` | `ready-for-agent` | Remove the old report-style renderer from procedural final CoT paths once coverage is sufficient. |
| `09-token-invariant-and-progress` | `ready-for-agent` | Verify token/invariant constraints and record rollout progress. |

Execution rule: the orchestrator delegates at most one implementation subagent at a time, in phase order, with TDD RED/GREEN/REFACTOR verification before advancing. No parallel subagents. Implementation subagents must not modify frozen anchors.
