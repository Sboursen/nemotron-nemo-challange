# Phase 18 - Layered Caveat Taxonomy

## Status

ready-for-agent

## Goal

Replace overloaded symbolic `caveat_flags` names with the layered public taxonomy agreed in the read-only weak-evidence EDA, without changing section structure, table families, proof keys, no-extra-prose behavior, or evidence semantics.

## Background

The weak-evidence EDA showed that aggregate `weak_support` is rare (`23/1579`) and localized to Step_1 unary shift operands. The weak operands are not unresolved formula failures: `22/23` participate directly in Step_2 domain validation and `1/23` in Step_3 domain validation; all 23 root validations are all-match.

The user rejected adding Step_1 residual/complementary proof sections because they would either calculate later steps too early or derive hidden residual targets. Step_1 must not claim future resolution. Instead, public caveats should be clearer:

- Step_1 may state current support/scope/dependency limitations.
- Later composition/root steps may state resolution only when that validation has actually been rendered.
- Offline EDA resolution-path labels must not leak into public CoTs.

## Taxonomy Mapping

Rename current public flags into layers:

| Current flag | New public flag |
| --- | --- |
| `weak_support` | `support_weak` |
| `partial_support` | `support_partial` |
| `row_mismatch` | `support_row_mismatch` |
| `alignment_only` | `support_alignment_only` |
| `polarity_not_established` | `support_polarity_unestablished` |
| `visible_positions_only` | `scope_visible_positions_only` |
| `selected_positions_only` | `scope_selected_positions_only` |
| `derived_Col_check_not_OUT_check` | `scope_derived_column_check` |
| `intermediate_column_not_required_to_match_output` | `scope_intermediate_not_output` |
| `composition_dependent` | `depends_on_later_composition` |
| `not_standalone_output_proof` | `requires_later_output_validation` |
| `composition_masked_fixed_fill` | `fixed_fill_masked_by_composition` |
| `root_validation_resolves_operand_caveats` | `root_validation_resolves_prior_caveats` |

Keep these domain-missing flags unchanged:

- `missing_follow_domain`
- `missing_force_zero_domain`
- `missing_force_one_domain`

Keep `[none]` unchanged.

Reserve `composition_resolves_operand_caveats` as a later-step-only flag, but do not introduce it into public output in this phase unless the implementer can add it with focused tests proving it only appears on explicit Step_2+ domain validations and never in Step_1. The minimum required Phase 18 behavior is the rename/split above plus the root-resolution rename.

## Scope

- Update `SYMBOLIC_COT_LANGUAGE.md` to define the layered taxonomy and explicitly ban offline EDA/provenance labels from public CoTs.
- Update renderer caveat generation in `rewrite_input.py` to emit new public names.
- Update the 11 manual symbolic anchors to the new names where necessary.
- Update tests/comparator expectations, including export/debug tests that mention caveat flags.
- Add focused Phase 18 tests for the new taxonomy.
- Preserve strict no-extra-prose behavior: only proof-key lines/tables/formulas/replay/boxed answer remain public content.

## Non-Goals

- No new Step_1 cross-unary/complementary/residual section.
- No public `matched bits` column.
- No new proof keys.
- No table-family/header/row-shape changes except caveat flag tokens in `caveat_flags:` lines.
- No fixture-id renderer branches.
- No hidden query-row `OUT`, no support-row `OUT` as operation source.
- No offline EDA labels in public CoTs, including `resolution_path_*`, `weak_shift_*`, `candidate_selected_by_search_heuristic`, `composition_masked_candidate`, or `operand_error_absorbed_by_root`.

## Acceptance Criteria

- Focused `phase_18` tests fail before implementation and pass after implementation.
- The generated 11 anchor CoTs and corresponding manual anchors use the new layered caveat flag names.
- Strict symbolic anchor comparator passes: `11 passed`.
- No legacy flag names remain in generated public anchor CoTs.
- No resolution flag appears in Step_1.
- Root validation uses `root_validation_resolves_prior_caveats` instead of `root_validation_resolves_operand_caveats` when a root resolution flag is present.
- Full fallback renderer suite passes.
- Full bit-manipulation suite passes if feasible with extended timeout.
- Ruff passes for changed Python files.
- `rtk git diff --check` is clean.
