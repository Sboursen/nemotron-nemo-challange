# Rewrite Fix Plan Index

This directory contains completed rollout history, the active manual-anchor rollout, and reusable rewrite contracts.

## Active Plan Root

- `manual_anchor_parity_full_fixture_rollout/`
  - Current executable plan.
  - Goal: semantic parity against all 11 manual anchors and complete rendering for every validated-correct accepted canonical bit-manipulation fixture.
  - The 23 rows with `validated_correct=false` and `correct=false` are excluded from the active rendered target.

## Completed Historical Rollout

- `compact_natural_renderer_rollout/`
  - Historical rollout that removed old report/debug public behavior and established compact natural rendering for accepted fixtures covered at the time.
  - Keep as execution history; do not treat its phase statuses as the active queue.

## Reusable Contracts And Notes

- `model_cot_template.md`
- `llm_rewrite_dto_prompt_contract.md`
- `natural_substep_proof_plan.md`
- `reasoner_code_change_plan.md`
- `manual_cot_template_session_progress_report.md`

These files provide templates, prior analysis, and implementation notes. The active plan root wins when these documents conflict with current rollout decisions.

## Current Contract Summary

- Final section is exactly `## Boxed answer` followed by one `\boxed{[01]{8}}` answer.
- Symbolic manual anchors may contain public proof payload lines such as `evidence:`, `source:`, `target:`, `check:`, `read_rule:`, `infer:`, `caveat_flags:`, `decision:`, `materialize:`, `validate:`, and `replay:`.
- Final CoT anchors must not contain audit/report/provenance/debug/renderer/comparator/source-cleanup metadata labels.
- `OUT` is evidence/check data only, never an operation source.
- The active sweep target is validated-correct accepted canonical rows only; invalid rows are tracked separately.
