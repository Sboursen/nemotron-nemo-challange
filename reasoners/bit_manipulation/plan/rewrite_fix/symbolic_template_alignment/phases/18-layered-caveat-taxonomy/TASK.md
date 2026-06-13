# Task - Phase 18 Layered Caveat Taxonomy

Work from nested repo root:

```text
/home/enai/Projects/kaggle/nemotron-mrc/references/tonghuikang
```

## Read First

- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/PLAN.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/EXECUTION.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/18-layered-caveat-taxonomy/PLAN.md`
- `reasoners/bit_manipulation/plan/rewrite_fix/symbolic_template_alignment/phases/18-layered-caveat-taxonomy/TESTS.md`
- `reasoners/bit_manipulation/plan/manual_cot/SYMBOLIC_COT_LANGUAGE.md`
- `reasoners/bit_manipulation/rewrite_input.py`
- `reasoners/bit_manipulation/tests/test_fallback_render.py`
- `reasoners/bit_manipulation/tests/test_debug_export.py`

## User Intent

Implement the caveat taxonomy refactor agreed after the weak-evidence EDA.

The user does **not** want a new Step_1 proof section, residual proof, back-solved required column, expected-output calculation inside Step_1, or any public leak of offline resolution-path EDA. The output should remain symbolic, compact, prose-free, and structurally compatible with the existing table/proof skeleton.

## Required Behavior

Rename public caveat flags as follows:

```text
weak_support -> support_weak
partial_support -> support_partial
row_mismatch -> support_row_mismatch
alignment_only -> support_alignment_only
polarity_not_established -> support_polarity_unestablished
visible_positions_only -> scope_visible_positions_only
selected_positions_only -> scope_selected_positions_only
derived_Col_check_not_OUT_check -> scope_derived_column_check
intermediate_column_not_required_to_match_output -> scope_intermediate_not_output
composition_dependent -> depends_on_later_composition
not_standalone_output_proof -> requires_later_output_validation
composition_masked_fixed_fill -> fixed_fill_masked_by_composition
root_validation_resolves_operand_caveats -> root_validation_resolves_prior_caveats
```

Keep unchanged:

```text
none
missing_follow_domain
missing_force_zero_domain
missing_force_one_domain
```

Update all generated public symbolic CoTs through the renderer, not by postprocessing fixture ids.

Update manual symbolic anchors only to reflect the new caveat flag vocabulary. Do not change evidence rows, support ratios, formulas, replay, section headings, table headers, or boxed answers unless a test exposes a real source inconsistency and the orchestrator/user approves.

## TDD Requirements

Use vertical TDD slices.

1. Add focused failing `phase_18` tests in `test_fallback_render.py` that exercise public generated output through existing public helpers/reasoner paths.
2. Implement the minimal generalized renderer/doc/manual-anchor changes to pass those tests.
3. Update broader comparator/export expectations only after focused tests expose the old behavior.
4. Run the verification commands in `TESTS.md`.

Suggested focused test behaviors:

- Generated anchor output contains new layered flags and no legacy flags.
- Generated Step_1 blocks do not contain `root_validation_resolves_prior_caveats` or any `composition_resolves_*` flag.
- Generated root validation uses `root_validation_resolves_prior_caveats` when a root resolution caveat is present.
- Manual anchors and generated anchors strict-compare after anchor vocabulary updates.
- `SYMBOLIC_COT_LANGUAGE.md` documents new flags and no longer lists legacy flags as active public flags.

## Guardrails

- No fixture-id branches.
- No anchor text copied into renderer logic.
- No new public prose.
- No new proof keys.
- No new Step_1 cross-unary/complement/residual section.
- No hidden query-row output.
- Support-row `OUT` remains check data only, never an operation source.
- Scratch files, if any, must be under `reasoners/bit_manipulation/.tmp/` only.

## Final Response Required

Return only a concise implementation report:

- Summary
- Files changed
- Tests added or changed
- RED command and failure summary
- GREEN/verification commands and results
- Strict comparator pass/fail count
- Full fallback and full bit-manipulation suite results or timeout details
- Ruff result
- `rtk git diff --check` result
- Manual anchors changed and why
- Scratch files created, exact paths or `none`
- Issues/risks
- Suggested next step
