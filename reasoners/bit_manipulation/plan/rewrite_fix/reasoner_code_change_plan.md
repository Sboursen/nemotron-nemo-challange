# Bit Manipulation Natural CoT Rewrite Implementation Plan

## Scope And No-Code Status

This document is a no-code implementation plan for changing the bit-manipulation reasoner export, rewrite input, and deterministic fallback renderer so the natural CoT follows the public proof shape already specified in `model_cot_template.md`.

No code is changed by this document. Manual CoT exemplar files remain pure CoT examples and must not be edited into implementation notes. This plan is the implementation-notes home for the rewrite fix.

Target directory for this plan:

```text
references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/
```

Files intentionally out of scope for direct edits during this planning task:

```text
references/tonghuikang/reasoners/bit_manipulation/*.py
references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-*.md
```

Implementation work that follows this plan may modify reasoner code, but the published CoT must not mention DTOs, renderers, fallbacks, function names, raw evidence ids, private provenance, or debug artifacts.

## Target Output Contract

The renderer contract is `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/model_cot_template.md`.

The canonical section order is:

```md
# Bit manipulation proof

## Support rows

## Query row

## Formula Search

### Step_N

#### Col_N evidence

#### Step_N materialization

## Found formula

## Formula replay

## Boxed answer
```

Mandatory output behavior:

- `## Support rows` shows support-row `IN` and support-row `OUT`.
- `## Query row` shows `query_input` only, never query-row `OUT`.
- `## Formula Search` introduces each `Col_N = expression` only after visible evidence for that column.
- Every step starts with the standard visible-trace declaration and operation-source declaration from `model_cot_template.md`.
- Support-row `OUT` is always evidence/check data, never an operation source.
- Step_1 evidence uses public `IN` and support-row `OUT`; it must not target `Target_Explaining_Bundle_*`, current candidates, future columns, or same-wave columns.
- Step_2+ evidence uses only prior visible `Col_N` columns as operation sources and support-row `OUT` as the usual evidence target.
- Materialization tables use expression-bearing `full value` headers.
- Non-root materialization tables do not compare full values to support-row `OUT`.
- Root validation compares the root column to support-row `OUT` with `OUT full value` and `status`.
- `## Found formula` lists every public column in public column order and then `Full formula:`.
- `## Formula replay` replays every public column on `query_input`, preserving distinct columns even when query values duplicate.
- `## Boxed answer` contains exactly one boxed answer and it must match the locked answer.

Forbidden published CoT content from `model_cot_template.md` remains forbidden:

- problem id metadata
- raw formula source/provenance
- DTO/export/renderer/fallback/function/class names
- `Manual Run Notes`
- edge-case or implementation sections
- `Target_Explaining_Bundle`
- candidate ids such as `candidate_1`
- `## Column plan`
- `## Target evaluation`
- raw evidence ids such as `PB_*`, `PE_*`, `VE_*`, `CMP_*`, `CE_*`, `VPO_*`, `OI_*`

## Current Pipeline Map

The current public proof pipeline is:

1. `dto.py:build_bit_manipulation_proof_dto(problem)` normalizes input, validates formula replay, builds the public column trace, builds calculations, builds the public DTO, and validates public disclosure.
2. `trace.py:build_column_trace(source)` lowers the parsed formula into public `ColumnPlanNode` records and `VisibleTraceDelta` records. It assigns `Step_N` and `Col_N`, handles materialization waves, dedupes repeated subexpressions via private canonical keys, normalizes public expressions via `public_formula()`, and keeps same-wave columns invisible until the wave completes.
3. `calculation.py` is not part of the requested read list, but `dto.py` imports `build_bit_calculation()`, `ComputedColumn`, `FinalAnswerPath`, and `TargetFormulaReplay`. The calculation layer provides computed support-row and query-row values used by DTO materializations and formula replay.
4. `patterns.py:PatternEvidenceBuilder.build_hypothesis()` builds `OperationHypothesis` for each materialized candidate. Step_1 currently routes to `_unary_evidence()`, and Step_2+ routes to `_composition_evidence()`. It also emits `visible_pattern_observations` through `_visible_pattern_observations()`.
5. `validation.py:ValidationEvidenceBuilder` builds local structural evidence, comparisons, operation-pattern validation, root-output validation, and step-frontier composition evidence.
6. `dto.py:_build_steps()` joins column trace, computed columns, pattern hypotheses, validation, operation introductions, and visible trace deltas into `BitProofStep` and `Materialization` records.
7. `rewrite_input.py:build_bit_rewrite_input(dto)` validates the public DTO, prunes it into `BitRewriteInput`, constructs rewrite validation contracts, and serializes compact summaries.
8. `rewrite_input.py:render_deterministic_fallback(rewrite_input)` currently renders a report-shaped markdown fallback. This is the main renderer that must be replaced or refactored to the template.
9. `rewrite_input.py:validate_rendered_rewrite(rendered, rewrite_input)` validates that the output is non-empty, markdown-like, has exactly one locked boxed answer, avoids forbidden terms, and covers required step/materialization/evidence ids. It currently expects raw candidate/evidence ids more than the natural CoT should expose.
10. `debug_export.py:export_bit_debug_artifacts()` runs DTO build, rewrite input build, deterministic fallback render, render validation, and writes public/private debug artifacts.
11. `debug_export.py:_write_step_views()` writes per-step public inspection views, including visible observations, materializations, calculations, validation, target formula replay, visible trace deltas, and frontier composition evidence.
12. `cli.py:main()` exposes explicit debug artifact export through `export_bit_debug_batch()` and the debug export module. CLI changes should be limited to new debug/report surfacing if needed; it should not become part of normal SFT generation.

Current important limitation: `dto.py:_build_steps()` sets `target_out_visible = node.is_root or step_id in {"Step_2", "Step_3"}`. That makes support-row `OUT` visible to only root or Step_2/Step_3 visible observations, not general Step_1 public OUT-facing unary evidence. Step_1 then falls back to synthetic `Target_Explaining_Bundle_*` through `patterns.py:_visible_unary_observations()`.

## File-By-File Change Plan

### `dto.py`

Functions/classes to change:

- `build_bit_manipulation_proof_dto()`
- `_build_public_dto()`
- `_build_steps()`
- `_column_validation()`
- `_column_justification_card()`
- `VisiblePatternSliceEvidence`
- `VisiblePatternBitEvidence`
- `VisiblePatternObservation`
- `OperationIntroduction`
- `Materialization`
- `BitProofStep`
- `ProofValidationSummary`
- `ColumnValidation`
- `BitProofDTO`

Current behavior/limitation:

- `_build_steps()` chooses `target_out_visible = node.is_root or step_id in {"Step_2", "Step_3"}` and passes `visible_target_ref="OUT"` plus `_support_out_by_row(problem)` only for those cases.
- Step_1 unary visible observations are built without support-row `OUT` values, so `patterns.py:_visible_unary_observations()` synthesizes `Target_Explaining_Bundle_*` targets.
- DTO currently duplicates visible observation dataclasses with `patterns.py`, but `PatternEvidenceBuilder` returns the `patterns.py` dataclasses and `dto.py` stores them as part of `OperationHypothesis`.
- `ColumnValidation.operation_pattern_validation` treats all linked visible observation bits the same. It lacks a public evidence packet status that distinguishes complete public proof from alignment-only or partial public support.
- `ProofValidationSummary.omitted_public_evidence_counts` is always `{}` and does not represent visible-domain completeness or capped/omitted public evidence.

Required changes:

- Replace the `target_out_visible` special-case with a visibility/evidence-target policy object or helper, for example `_visible_pattern_target_for_node(problem, step_id, node)`, that returns support-row `OUT` for all public OUT-facing evidence where support-row `OUT` is visible as evidence/check data.
- For Step_1 unary candidates, pass `visible_target_ref="OUT"` and support-row `OUT` values into `PatternEvidenceBuilder.build_hypothesis()` while preserving source policy that operation sources remain only `IN`.
- Add DTO fields or nested records for CoT-facing evidence packets if `patterns.py` owns their dataclasses. Suggested additions are `OperationHypothesis.public_evidence_packets` in `patterns.py`, then `rewrite_input.py` consumes those packets. Avoid duplicating packet dataclasses in `dto.py` unless the project intentionally wants DTO-local copies.
- If DTO-local copies remain, make the duplicate dataclasses field-compatible with `patterns.py` and explicitly document that `patterns.py` owns construction.
- Add public evidence metadata to `ProofValidationSummary`, such as `visible_evidence_status_counts`, `visible_domain_omission_counts`, or include it inside hypothesis packet coverage and summarize in `omitted_public_evidence_counts`.
- Keep `query_row.output_value=None`; do not expose hidden query `OUT` in any new DTO field.
- Preserve `validate_public_disclosure(dto)` after DTO construction and extend disclosure validation only if new public packet fields risk private leaks.
- In `_column_justification_card()`, include packet refs or packet display categories for debug export, but do not force raw packet ids to render in the final CoT.

Why/manual exemplar motivation:

- `01e395d0` needs Step_1 `SHR_4`, `ROTL_3`, and `NOT_SHL_7` evidence from public `IN` and support-row `OUT`, including the ROTL polarity caveat and fixed-fill packet.
- `780bf5c8` needs Step_1 `SHR` fixed-fill plus movement and partial `NOT` evidence, without treating partial public support as a failed proof.
- `0311b798` needs MAJ support later, but its Step_1 unary operands also require public OUT-facing evidence packets instead of synthetic targets.
- `fa3cd146` needs deep grouped Step_1 materialization, duplicate query values, reused subexpression caution, and root-only OUT full validation.

Test/acceptance hook:

- Serialize `BitProofDTO` for fixtures `01e395d0`, `0311b798`, `034fb629`, `780bf5c8`, and `fa3cd146` and assert no `Target_Explaining_Bundle` occurs anywhere in `visible_pattern_observations` or CoT-facing evidence packet targets.
- Assert every Step_1 materialization with `source_refs == ("IN",)` has at least one packet with `evidence_target_ref == "OUT"` or an explicit `status` explaining why only weak/alignment evidence is available.
- Assert only root materialization has `root_output_validation_target` and `root_output_validation`.
- Assert all non-root comparisons to `OUT` remain `diagnostic_only` if retained and are not rendered as root validation.

### `patterns.py`

Functions/classes to change:

- `PatternEvidenceBuilder.build_hypothesis()`
- `PatternEvidenceBuilder._unary_evidence()`
- `PatternEvidenceBuilder._composition_evidence()`
- `_required_composition_families()`
- `_unary_mappings()`
- `_visible_pattern_observations()`
- `_visible_unary_observations()`
- `_visible_unary_observation()`
- `_composition_branch_coverage()`
- `_composition_bit_summary()`
- `_composition_slice_summary()`
- `_row_evidence()`
- `_role_binding()`
- `_expected_value()`
- `_expected_unary_value()`
- existing dataclasses `UnaryBitMapping`, `PatternEvidence`, `PatternEvidenceBundle`, `VisiblePatternObservation`, `VisiblePatternSliceEvidence`, `VisiblePatternBitEvidence`, `EvidenceCoverage`, `OperationHypothesis`

Current behavior/limitation:

- `_UNARY_EXPRESSION_RE` supports `NOT`, `SHL`, `SHR`, and `ROTL`, with optional `NOT_` prefix, but not `ROTR` because `formula.py` normalizes `ROTR` to `ROTL`.
- `_unary_mappings()` maps unary result bits to source bits or fill bits and marks `ROTL` mappings as `wraparound`; with `NOT_` prefix, `ROTL` mappings become `inverted_shifted`.
- `_unary_evidence()` produces formula-internal pattern evidence showing the computed candidate matches its own operation mapping. This is useful validation/debug data, but not sufficient public CoT evidence.
- `_visible_pattern_observations()` delegates Step_1 unary to `_visible_unary_observations()` without `visible_target_ref` or `visible_target_values_by_row`.
- `_visible_unary_observations()` uses `Target_Explaining_Bundle_{n}` as `visible_target_ref`, which is explicitly forbidden in pure CoT and invalid as public OUT-facing evidence.
- `_visible_unary_observation()` derives target bits from the source mapping itself via `_visible_unary_target_bit()`, not from support-row `OUT`.
- `_visible_pattern_observations()` only exports Step_2+ visible observations for binary `XOR`, `OR`, and `AND`; it excludes `MAJ` and `CHOICE` even though `_required_composition_families()` and `_expected_value()` support them internally.
- Binary visible observations only include bits that match the relation; mismatches and missing domains are not represented renderer-ready.
- Public packet statuses, value diversity, polarity status, domain completeness, and missing-domain metadata are not present.

Required changes:

- Keep formula-internal `pattern_evidence` as mechanical evidence, but add a separate public OUT-facing evidence model for renderer use. Recommended new dataclasses in `patterns.py`:
  - `PublicEvidencePacket`
  - `UnaryEvidencePacket`
  - `UnaryEvidenceSubrecord`
  - `CompositionVisiblePacket`
  - `CompositionVisibleDomain`
  - `PublicEvidenceRow`
  - `PublicEvidenceCoverage`
- Add `OperationHypothesis.public_evidence_packets: tuple[PublicEvidencePacket, ...]` or equivalent. Keep `visible_pattern_observations` for backward compatibility during the transition, but make renderer consume packets first.
- Modify `build_hypothesis()` to pass `visible_target_ref` and `visible_target_values_by_row` into Step_1 unary public evidence generation, not only Step_2+ binary generation.
- Refactor `_visible_pattern_observations()` to call a new public packet builder for all operators. It can still populate legacy `visible_pattern_observations` from packets if needed for `operation_pattern_validation()`.
- Replace `Target_Explaining_Bundle_*` in `_visible_unary_observations()` with support-row `OUT` when `visible_target_ref == "OUT"` and `visible_target_values_by_row` is provided.
- Add a public OUT-facing unary detector. It must scan all result-bit mappings from `_unary_mappings()` and compare operation-derived expected OUT-facing bits to support-row `OUT` at result positions.
- The detector must score packets by match count, mismatch count, comparable row count, value diversity, mapping kind, polarity, and readability. It must not hard-code `SHR/SHL` probe bits as `rewrite_input.py:_render_visible_io_observation()` currently does.
- Unary packet subrecord kinds:
  - `fixed_fill`: result positions with `source_bit is None`, expected fill bits from operation geometry, compared to support-row `OUT`.
  - `movement`: non-inverted shifted/wraparound positions where source positions differ from checked OUT positions.
  - `same_position`: non-inverted positions where source and checked positions are the same.
  - `inverted_same_position`: inverted positions where source and checked positions are the same.
  - `inverted_movement`: inverted shifted/wraparound positions where source and checked positions differ.
- Unary packet status values:
  - `complete`: all operation-relevant public checked positions and rows match support-row `OUT` with adequate diversity.
  - `partial_public_support`: legal public support exists but does not cover the whole operation or has weak row/bit coverage.
  - `alignment_only`: public support fixes movement/wraparound alignment but not the materialized polarity.
  - `polarity_inverted`: public support points to the inverse polarity of the selected materialized column.
  - `weak_public_support`: insufficient coverage or low diversity, but still legal evidence.
  - `diagnostic_only`: mismatches dominate or evidence is not safe as an operation-introduction justification.
- Add polarity metadata to unary records:
  - `expected_polarity`: `same`, `inverted`, `fill_zero`, `fill_one`
  - `observed_polarity`: `same`, `inverted`, `mixed`, `unresolved`
  - `polarity_status`: `direct`, `inverted`, `mixed`, `unresolved`
- Add value diversity metadata:
  - `distinct_source_values`
  - `distinct_out_values`
  - `source_one_count`
  - `source_zero_count`
  - `out_one_count`
  - `out_zero_count`
  - `coincidental_constant_possible`
- Add match/mismatch metadata:
  - `comparable_row_count`
  - `match_row_count`
  - `mismatch_row_count`
  - `matched_bit_count`
  - `mismatched_bit_count`
  - `mismatches_by_row`
- Add position metadata:
  - `source_positions`
  - `checked_out_positions`
  - `fixed_effect_region`
  - `contiguous_position_groups`
  - `grouped_position_label`
- For shifts, packet selection must support multi-part packets. Example: `NOT_SHL_7(IN)` can produce an `inverted_movement` subrecord for top bit plus `fixed_fill` subrecord for low one-fill region.
- For rotates, packet selection must support wraparound and polarity caveats. Example: `ROTL_3(IN)` in `01e395d0` may have strong inverted movement evidence against support-row `OUT`; the packet should state alignment is supported but non-inverted polarity is not directly proven by that Step_1 public evidence.
- Extend `_visible_pattern_observations()` or a new packet builder for Step_2+ `MAJ` and `CHOICE`:
  - `MAJ`: one majority packet with checked positions, three source columns, majority OUT bits, support-row OUT bits, status.
  - `CHOICE`: one selector-split packet with selector bits, true-source bits, false-source bits, selected operand bits, support-row OUT bits, status.
- Preserve existing binary `XOR`, `AND`, and `OR` domain logic but add domain completeness metadata. Each packet should record present/missing domains:
  - `XOR`: follow domain and invert domain.
  - `AND`: force-zero domain and follow domain.
  - `OR`: follow domain and force-one domain.
  - `MAJ`: majority domain complete/incomplete.
  - `CHOICE`: selector-zero and selector-one domains complete/incomplete.
- For all composition packets, include `domain_completeness`, `missing_domains`, `domain_match_counts`, `domain_mismatch_counts`, and `visible_domain_status`.
- Keep `_required_composition_families()` as the source for required operator families, but ensure `MAJ` and `CHOICE` required families have renderer-ready public packets, not only internal `PatternEvidence`.
- Update `_role_binding()` only if packet rendering needs roles with more explicit names for `CHOICE` and `MAJ`; preserve public expression source order.

Why/manual exemplar motivation:

- `01e395d0`: needs `SHR_4` movement, `ROTL_3` wraparound with polarity caveat, `NOT_SHL_7` inverted movement plus fixed-fill, then XOR and OR domain evidence.
- `0311b798`: needs `MAJ` visible majority export, not only internal `consensus_pattern` evidence.
- `034fb629`: needs `CHOICE` selector-split visible export.
- `780bf5c8`: needs `SHR` fixed-fill plus movement and partial `NOT` evidence; Step_1 partial support must not hard-fail.
- `fa3cd146`: needs deep proof packets, grouped materialization, duplicate query values, and reused-subexpression-safe column replay.

Test/acceptance hook:

- Unit-test `_unary_mappings()` for `SHR_7(IN)`, `SHL_7(IN)`, `ROTL_5(IN)`, `NOT_SHR_3(IN)`, `NOT_SHL_7(IN)`, and public normalized `ROTL` forms that came from raw `ROTR`.
- Unit-test public unary packet detector with synthetic support rows where exact match, partial match, inverted-polarity-only, fixed-fill-only, and alignment-only cases are known.
- Assert Step_1 public packets target `OUT` and never `Target_Explaining_Bundle_*`.
- Assert fixtures with `MAJ` and `CHOICE` produce at least one public composition packet with family `consensus_pattern` or `selector_split_pattern` and renderer-ready row records.
- Assert packet statuses are not all forced to `complete`; partial and alignment-only cases remain visible and non-failing.

### `validation.py`

Functions/classes to change:

- `ValidationEvidenceBuilder.operation_pattern_validation()`
- `_operation_pattern_bit_result()`
- `ValidationEvidenceBuilder.step_frontier()`
- `ValidationEvidenceBuilder._composition_record()`
- `ValidationEvidenceBuilder._composition_row()`
- `_composition_groups()`
- `_composition_bit_summary()`
- `_effect_kind()`
- `OperationPatternValidationTarget`
- `OperationPatternValidationResult`
- `OperationPatternValidation`
- `CompositionEvidence`
- `CompositionRowEvidence`
- `CompositionBitSummary`
- `CompositionSliceSummary`
- `StepCandidateFrontierValidation`
- root helpers `root_outcome()`, `root_output_validation_target()`, and `root_output_validation()`

Current behavior/limitation:

- `operation_pattern_validation()` validates materialized column bits against `visible_observations.public_evidence_bits`, comparing materialized bit to observed target bit.
- It assumes all linked visible observation bits are bits that the materialized column should realize. That is not always true for public Step_1 packets with `alignment_only` or `polarity_inverted` status.
- `operation_pattern_validation()` has no packet status or validation scope distinction for partial public support.
- `step_frontier()` and `_composition_record()` can compute composition evidence for `XOR`, `AND`, `OR`, `CHOICE`, and `MAJ` through `_evaluate_operator()`, but the records are frontier/debug style and not currently renderer-ready public OUT-facing packets.
- `root_output_validation_*` is correctly root-only in `dto.py`, but the renderer currently also displays non-root support computations and may imply full validation where only diagnostic comparison exists.

Required changes:

- Extend `operation_pattern_validation()` to consume structured public evidence packets, not only legacy `VisiblePatternObservation` bit lists.
- Add validation scope/status fields so partial Step_1 public evidence is recorded without being treated as materialization failure. Suggested statuses:
  - `validated_complete_public_packet`
  - `validated_partial_public_packet`
  - `alignment_packet_not_full_polarity_validation`
  - `diagnostic_packet_skipped_for_strict_validation`
- For `alignment_only` and `polarity_inverted` packets, validate only the claims the packet makes. Do not require the materialized non-inverted column bit to equal support-row `OUT` where the packet explicitly says it checked inverted public alignment.
- Add separate result fields for:
  - `all_claimed_packet_bits_realized`
  - `all_materialized_bits_match_out` only for root validation, not operation-pattern validation.
  - `packet_statuses`
  - `partial_packet_refs`
  - `alignment_only_packet_refs`
- Preserve `root_outcome()`, `root_output_validation_target()`, and `root_output_validation()` as root-only validation. Do not broaden root-output validation to intermediate columns.
- For composition/frontier evidence, add renderer-ready public packets or references from `CompositionEvidence` to the new composition packet model in `patterns.py`. If `validation.py` remains the source of composition row computations, expose row records with checked positions, source bits, composed bits, reference OUT bits, match/mismatch status, and domain completeness.
- Update `_composition_record()` to attach missing-domain metadata when a domain has zero applicable checked positions or weak coverage.
- Update `_effect_kind()` if renderer wants domain names aligned with template terms:
  - `xor_follow_match`, `xor_invert_match`
  - `and_force_zero_match`, `and_follow_match`
  - `or_follow_match`, `or_force_one_match`
  - `choice_selector_zero_match`, `choice_selector_one_match`
  - `maj_majority_match`
- Keep `_evaluate_operator()` support for `MAJ` and `CHOICE` and ensure composition packet generation does not exclude them.

Why/manual exemplar motivation:

- `01e395d0` `ROTL_3` Step_1 evidence may be alignment/polarity weak, but later XOR evidence can test the materialized operand's role. Validation must allow that natural proof stance without overclaiming Step_1 support.
- `780bf5c8` partial `NOT` evidence should be marked partial, not fail operation-pattern validation.
- `0311b798` and `034fb629` need MAJ/CHOICE visible packet status and validation to be renderer-ready.
- `fa3cd146` needs strict distinction between intermediate materialization computation and root support-output validation.

Test/acceptance hook:

- Assert operation-pattern validation passes or records partial status for Step_1 packets with `partial_public_support` and `alignment_only` without setting a global hard failure.
- Assert root validation remains the only place where every support-row root full value must match `OUT full value`.
- Assert `MAJ` and `CHOICE` composition/frontier evidence records include match rows, mismatch rows, and missing-domain metadata.
- Assert non-root `ColumnComparison` to `OUT` is never rendered as root validation.

### `rewrite_input.py`

Functions/classes to change:

- `build_bit_rewrite_input()`
- `_build_rewrite_input()`
- `_rewrite_step()`
- `_rewrite_materialization()`
- `_rewrite_pattern_bundle()`
- `_rewrite_validation()`
- `_visible_io_observations()`
- `_render_visible_io_observation()`
- `_step_visible_io_observations()`
- `_linked_visible_observations()`
- `_render_linked_observation_ids()`
- `render_deterministic_fallback()`
- `render_validated_fallback()`
- `validate_rendered_rewrite()`
- `_validate_ordered_coverage()`
- `_known_public_ids()`
- `_evidence_ids()`
- `RewriteMaterializationSummary`
- `RewriteStep`
- `RewriteValidationContract`
- `BitRewriteInput`

Current behavior/limitation:

- `render_deterministic_fallback()` emitted report-shaped sections: `## Target`, `## Column plan`, `## Steps`, candidate blocks, raw validation labels, `## Composition observations`, `## Root validation`, `## Target evaluation`, and the old final-answer section.
- It reveals the global column plan before evidence.
- It uses candidate ids in headings and report prose.
- `_visible_io_observations()` recognizes unary expressions matching `(?:NOT_)?(?:SHR|SHL|ROTR|ROTL)_(\d+)\(IN\)` but only returns one tuple with synthetic `IO_VPO_{shift}`.
- `_render_visible_io_observation()` only handles `SHR` and `SHL`; it hard-codes a simple probe from shift amount and ignores actual scored detector output. `ROTL` and `ROTR` expansion is insufficient.
- `_visible_io_observations()` infers visible evidence from `visible_pattern_observations` family names, not from structured public evidence packets.
- `_rewrite_materialization()` stores `visible_pattern_observations` but no renderer-ready evidence packet summaries.
- `validate_rendered_rewrite()` and `_validate_ordered_coverage()` currently require `candidate_id` and evidence ids to appear or be summarized. The natural CoT should hide raw candidate/evidence ids.

Required changes:

- Add rewrite dataclasses for renderer-ready evidence:
  - `RewriteEvidencePacket`
  - `RewriteUnaryPacket`
  - `RewriteUnarySubrecord`
  - `RewriteCompositionPacket`
  - `RewriteCompositionDomain`
  - `RewriteEvidenceRow`
  - `RewriteMaterializationGroup`
  - optional `RewriteColumnExpressionMap`
- Extend `RewriteMaterializationSummary` with `public_evidence_packets` or `cot_evidence_packets` copied from `OperationHypothesis.public_evidence_packets`.
- Add `materialization_rationale` or an equivalent renderer-facing status to each rewrite materialization. For weak, partial, masked, alignment-only, polarity-inverted, or missing-domain evidence, the rationale must explain that the column is materialized as an operand for later/subsequent composition evidence, not because Step_1 visible evidence independently proves the whole operation.
- Change `_build_rewrite_input()` to include full public column order, expression map, source refs, and normalized full formula for `## Found formula` and `## Formula replay`.
- Remove or bypass `_visible_io_observations()` and `_render_visible_io_observation()` for final rendering. They may remain as compatibility helpers, but the deterministic fallback must consume structured evidence packets, not infer observations from expression regexes or hard-coded probes.
- Replace `render_deterministic_fallback()` with a template renderer following `model_cot_template.md`:
  - `_render_support_rows()`
  - `_render_query_row()`
  - `_render_formula_search()`
  - `_render_step_header(step)`
  - `_render_column_evidence(materialization, expression_map)`
  - `_render_unary_packet(packet)`
  - `_render_composition_packet(packet)`
  - `_render_step_materialization_group(step)`
  - `_render_root_validation(materialization)`
  - `_render_found_formula(rewrite_input)`
  - `_render_formula_replay(rewrite_input)`
  - `_render_final_answer(rewrite_input)`
- Do not render global `## Column plan`.
- Do not render `## Target` or `## Target evaluation`; use `## Query row` and `## Formula replay`.
- Do not render candidate ids. Update `RewriteValidationContract` so candidate ids are internal required materialization refs, while rendered coverage checks require `Col_N` and expression in the correct step span.
- Keep `required_materialization_ids` internally if useful, but add `required_rendered_columns` and `required_rendered_expressions`.
- Update `_validate_ordered_coverage()` to accept natural coverage of `Col_N = expression` without `candidate_N` text.
- Update `_known_public_ids()` and forbidden-id logic so absence of raw evidence ids is acceptable. Raw ids should not be required in rendered CoT; if they appear, validation should fail unless the id is a public proof label intentionally allowed.
- Add render validation checks for template headings:
  - no `## Column plan`
  - no `## Target`
  - no `## Target evaluation`
  - exactly one each of `## Support rows`, `## Query row`, `## Formula Search`, `## Found formula`, `## Formula replay`, `## Boxed answer`
  - each `Col_N =` appears after a `#### Col_N evidence` block in the same step
  - non-root materialization tables do not contain `OUT full value`
  - root materialization/root validation includes `OUT full value` and `status`
- Implement materialization grouping:
  - If a step has one materialization, render support full-value table inside that column evidence block after `Col_N = expression`.
  - If a step has multiple sibling materializations, render all evidence blocks first, then `#### Step_N materialization` with a grouped table containing every sibling column full value.
  - Add a compact query computations table for grouped steps if useful, but do not replace `## Formula replay`.
- Root-only OUT full validation:
  - For the root materialization, materialization/root validation table includes root column full value, `OUT full value`, and status.
  - For non-root materializations, full value table contains only computed column full values.
- Implement deep proof summarization:
  - Evidence packets may be compacted by packet status and row grouping, but every column still needs at least one expanded evidence table before materialization.
  - For deep proofs like `fa3cd146`, use grouped Step_1 materialization and concise packet text, not raw evidence id summaries.
  - Preserve every public column in `## Found formula` and `## Formula replay` even when query values duplicate or subexpressions are reused.
- LLM rewrite path:
  - If a future LLM rewrite exists, its prompt must consume the same structured `BitRewriteInput` packet contract, not raw report text.
  - The LLM prompt must receive and preserve `materialization_rationale` or equivalent status, must keep mismatch rows/ratios visible, and must not invent calculations or claim weak Step_1 evidence establishes the full operation.
  - The LLM prompt should be generated from the same renderer-ready DTO sections and validated by `validate_rendered_rewrite()`.
  - If LLM output fails validation, fallback to the deterministic template renderer.

Why/manual exemplar motivation:

- `model_cot_template.md` explicitly forbids report shape and raw implementation ids.
- `01e395d0` requires natural flow from support rows to query row to evidence packets, then grouped Step_1 materialization, then XOR/OR evidence, found formula, formula replay, final answer.
- `fa3cd146` requires duplicate query values to remain separate replay rows.
- `780bf5c8` requires partial evidence language before materializing.

Test/acceptance hook:

- Snapshot-test rendered fallback for the five fixture ids against structural assertions rather than exact prose.
- Assert forbidden headings are absent: `## Target`, `## Column plan`, `## Steps`, `## Target evaluation`, `## Composition observations`.
- Assert raw ids are absent from rendered CoT: `candidate_`, `PB_`, `PE_`, `VE_`, `CMP_`, `CE_`, `VPO_`, `OI_`, `IO_VPO_`, `Target_Explaining_Bundle`.
- Assert `Col_N =` first occurrence is after its evidence heading and before its materialization full-value row.
- Assert exactly one boxed final answer and it is last answer-like expression.
- Assert `validate_rendered_rewrite()` passes for deterministic fallback for all five fixture ids.

### `formula.py`

Functions/classes to change:

- `parse_formula()`
- `public_formula()`
- `canonical_key()`
- `_normalize_operator()`
- `_validate_v1_formula_shape()`
- `FormulaNode`
- optionally add a public formula/provenance DTO outside pure CoT rendering

Current behavior/limitation:

- `_UNARY_RE` accepts `NOT`, `SHL`, `SHR`, `ROTL`, and `ROTR` with optional underscore before amount.
- `_normalize_operator()` normalizes `ROTR_n` to `ROTL_{(8 - n) % 8}`.
- `public_formula()` renders shifts/rotates as `SHR_7(...)`, `ROTL_5(...)`, and fuses `NOT` over `SHL/SHR/ROTL` as `NOT_SHR_3(...)`.
- Raw formula provenance is private and not currently represented in public rewrite input. The requested implementation may need raw-to-public provenance for debug, but pure CoT must not render it.

Required changes:

- Keep public expression normalization exactly aligned with `model_cot_template.md`: `SHR_7`, `SHL_3`, `ROTL_5`, `NOT_SHR_3`, not `SHR7`, `ROTL5`, or `NOT(SHR_3(...))` for fused public leaves.
- Add tests covering `SHR7` and `SHR_7` raw inputs if raw inputs can arrive without underscores. The public output must be `SHR_7`.
- Preserve `ROTR` normalization to public `ROTL` if current behavior is intended. For example, raw `ROTR_3(IN)` should produce public `ROTL_5(IN)`.
- Add private/debug-only provenance structure if needed:
  - `raw_formula_text`
  - `normalized_public_formula`
  - `operator_normalizations` such as `ROTR_3 -> ROTL_5`
  - `fused_not_normalizations`
- Ensure provenance is available only to debug export/private artifacts or implementation tests, not `BitRewriteInput` fields consumed by final CoT. If `BitRewriteInput` needs the full public formula, include only normalized public formula.
- If `trace.py` public expression lowering uses `public_formula()` for unary leaves and `operator(source_refs)` for compositions, ensure `## Found formula` reconstructs the public formula from public column plan/root, not from raw formula text.

Why/manual exemplar motivation:

- `model_cot_template.md` requires `SHR_7`, `ROTL_5`, and `NOT_SHR_3` public spelling.
- `fa3cd146` deep normalized proof may include duplicate query values and reused subexpressions; public formula reconstruction must preserve column sequence and normalized public expressions without leaking raw provenance.

Test/acceptance hook:

- Unit-test `parse_formula()` plus `public_formula()` for raw `SHR7(IN)`, `SHR_7(IN)`, `ROTR3(IN)`, `ROTR_3(IN)`, `NOT(SHR_3(IN))`, `NOT(ROTR_2(IN))`, and `CH(...)`.
- Assert rendered CoT never contains `ROTR`, raw formula provenance labels, `canonical_key`, or `chosen_formula`.
- Assert `## Found formula` uses only public column expressions and `Full formula:`.

### `bit_ops.py`

Functions to consider:

- `bit_not()`
- `bit_shl()`
- `bit_shr()`
- `bit_rotl()`
- `bit_and()`
- `bit_or()`
- `bit_xor()`
- `bit_maj()`
- `bit_choice()`
- `_validate_bits()`
- `_validate_amount()`

Current behavior/limitation:

- The primitive operations are strict 8-bit implementations and already support all required operation families.
- There is no `bit_rotr()` because `formula.py` normalizes raw `ROTR` to `ROTL`.

Required changes:

- No functional change is required unless tests reveal a mismatch between bit-position convention and packet rendering.
- Use these functions as ground truth in packet detector tests and formula replay tests.
- If packet rendering needs `ROTR` for raw provenance, keep it private/debug-only and do not add public `ROTR` rendering unless the public formula contract changes.

Why/manual exemplar motivation:

- All five fixtures rely on strict 8-bit behavior and exact bit positions.

Test/acceptance hook:

- Unit-test packet expected OUT-facing bits against `bit_ops.py` outputs for each unary/composition operation.
- Assert shift fill regions match `bit_shl()` and `bit_shr()` behavior exactly.

### `trace.py`

Functions/classes to change:

- `build_column_trace()`
- `_collect_material_nodes()`
- `_is_public_unary_leaf()`
- `_is_fused_not_leaf()`
- `_materialize_wave()`
- `_source_refs()`
- `_public_expression()`
- `validate_column_plan_sources()`
- `ColumnPlanNode`
- `ColumnJustificationCard`
- `VisibleTraceDelta`

Current behavior/limitation:

- `build_column_trace()` creates Step_1 for public unary leaves, then later waves for ready composition nodes.
- `_source_refs()` sorts commutative operator refs by public source order but preserves `CHOICE` semantic order.
- `_materialize_wave()` sets `visible_columns_before` to columns visible before the entire wave and `visible_columns_after` progressively within the wave. `dto.py` uses first and last deltas to construct step visibility.
- `ColumnJustificationCard.public_evidence_refs` includes raw evidence ids and validation ids for debug/export.

Required changes:

- Likely no core lowering change is needed. The natural renderer should consume the existing public column order and wave boundaries.
- Add fields to `ColumnJustificationCard` only if debug export needs packet refs/statuses for inspection. Do not make final CoT depend on raw evidence ids.
- Confirm same-wave visibility remains correct for grouped materialization: Step_N evidence may not use same-wave `Col_N` as operation sources before the grouped materialization completes.
- Ensure repeated subexpressions remain deduped as existing public columns, but replay and found formula still list distinct public columns actually materialized.

Why/manual exemplar motivation:

- `fa3cd146` needs reused-subexpression handling and duplicate query values without inventing dependencies not present in public column sequence.
- Grouped Step_1 materialization depends on wave semantics from `trace.py`.

Test/acceptance hook:

- Assert each step's visible trace declaration uses `step.visible_columns_before`, not same-wave columns.
- Assert grouped Step_1 evidence blocks do not reference sibling `Col_N` as a source before the grouped materialization block.
- Assert public source order in expressions remains stable for commutative operators.

### `debug_export.py`

Functions to change:

- `export_bit_debug_artifacts()`
- `_write_step_views()`
- `_write_private_pattern_diagnostics()`
- `_status_payload()`
- optionally add a public packet export helper such as `_write_rewrite_packet_views()`

Current behavior/limitation:

- `export_bit_debug_artifacts()` writes `bit_proof_dto.json`, `rewrite_input.json`, `rendered_cot.md`, `render_status.json`, and per-step views.
- `_write_step_views()` exports `visible_pattern_observations.json`, `pattern_evidence.json`, `frontier_composition_evidence.json`, and validation artifacts, but no dedicated CoT-facing packet view.
- Private diagnostics are called `legacy_pattern_diagnostics.json`, which is appropriate for old candidate-self pattern data but not sufficient to calibrate new public packets.

Required changes:

- Add public export of CoT-facing evidence packets per step, for example `cot_evidence_packets.json` or `public_evidence_packets.json` under each `steps/Step_N/` directory.
- Include packet status counts in `render_status.json` or a new public status field:
  - complete packets
  - partial public support packets
  - alignment-only packets
  - missing-domain packets
- Preserve public/private boundaries. Public packet export must not include raw formula provenance, hidden query `OUT`, private canonical keys, debug-only detector candidates, or rejected/capped private records.
- Keep `_write_private_pattern_diagnostics()` for raw detector calibration if needed, but do not feed private diagnostics into `rewrite_input.py` or renderer.
- If debug export writes rendered CoT validation errors, include new template-specific errors.

Why/manual exemplar motivation:

- Engineers need to inspect why `01e395d0` `ROTL_3` was marked alignment-only and why `780bf5c8` evidence was partial.
- `0311b798` and `034fb629` need inspection views for MAJ/CHOICE packet export.

Test/acceptance hook:

- Run explicit debug export for five fixtures and assert public step directories include packet views.
- Assert `rendered_cot.md` passes validation and contains no raw debug/provenance fields.
- Assert private diagnostics, if enabled, remain under private directories and are not referenced by public rewrite input.

### `cli.py`

Functions to change:

- `main()`
- `_parse_args()`

Current behavior/limitation:

- CLI runs explicit debug export through `export_bit_debug_batch()` and prints batch status.

Required changes:

- No required CLI change for the natural renderer.
- Optionally add a debug flag only if engineers need to select packet calibration output, but prefer keeping CLI stable and always writing packet views during debug export.

Why/manual exemplar motivation:

- Fixture regression can use the existing `--id` flow once debug export and renderer are updated.

Test/acceptance hook:

- Existing CLI debug export still works for `--id 01e395d0` and reports solved/render-valid status.

## Evidence Data Model Design

### Separation Of Evidence Types

Keep three evidence categories distinct:

- Formula-internal evidence: proves a computed column matches its own materialized expression. Current `PatternEvidence` from `_unary_evidence()` and `_composition_evidence()` mostly lives here. Useful for validation/debug, not sufficient public CoT justification by itself.
- Public OUT-facing evidence: compares operation-source-derived bits to visible support-row `OUT` at explicit positions before materialization. This is the primary CoT evidence source.
- Validation evidence: confirms the materialized column realizes linked packet claims and, for the root only, matches full support-row `OUT`.

Do not render formula-internal evidence as the public reason for a column unless it has been converted into a public OUT-facing packet with legal visible sources and targets.

### Unary Evidence Packets

Recommended packet shape:

```text
UnaryEvidencePacket
- packet_id
- step_id
- column_id
- expression
- source_ref = IN
- evidence_target_ref = OUT
- operator
- amount
- status
- support_level
- polarity_status
- mapping_kinds
- subrecords
- coverage
- notes_for_renderer
- materialization_rationale
```

Subrecord shape:

```text
UnaryEvidenceSubrecord
- subrecord_kind: fixed_fill | movement | same_position | inverted_same_position | inverted_movement
- fixed_effect_region
- source_positions
- checked_out_positions
- rows
- match_count
- mismatch_count
- comparable_row_count
- matched_bit_count
- mismatched_bit_count
- value_diversity
- mapping_kind
- polarity
- status
```

Row shape:

```text
PublicEvidenceRow
- row_id
- source_position_label
- checked_position_label
- source_bits
- derived_bits
- expected_bits
- out_bits
- status: match | mismatch
- mismatch_positions
```

Unary subrecord status examples:

- `complete`: full claimed operation-facing evidence matches support-row `OUT`.
- `partial_public_support`: some legal support exists, but not all relevant rows/positions are covered or some mismatches remain visible.
- `alignment_only`: movement/wraparound alignment is supported, but polarity is not proven.
- `polarity_inverted`: the best public support matches the inverse of the selected materialized polarity.
- `weak_public_support`: legal evidence exists but has weak row/bit coverage or low diversity.
- `diagnostic_only`: keep for debug/rewrite context but do not use as the main operation-introduction proof.

Packet selection rules:

- Prefer higher match count and lower mismatch count.
- Prefer more rows and more bit positions when readable.
- Prefer packets with both source diversity and OUT diversity over coincidental constants.
- Prefer direct polarity over inverted-polarity-only for non-inverted materializations.
- Prefer multi-part packets for shifts and inverted shifts where fill and moved bits are both available.
- Never select evidence solely by shift amount.
- Keep mismatch rows visible in rendered tables.

### Composition Visible Observations

Recommended packet shape:

```text
CompositionVisiblePacket
- packet_id
- step_id
- column_id
- expression
- operator: XOR | AND | OR | MAJ | CHOICE
- source_refs
- source_roles
- evidence_target_ref = OUT
- domains
- domain_completeness
- missing_domains
- status
- support_level
- coverage
```

Domain examples:

- `xor_follow_domain`: condition bit 0, OUT follows reference.
- `xor_invert_domain`: condition bit 1, OUT follows NOT reference.
- `and_force_zero_domain`: condition bit 0, OUT forced to 0.
- `and_follow_domain`: condition bit 1, OUT follows reference.
- `or_follow_domain`: condition bit 0, OUT follows reference.
- `or_force_one_domain`: condition bit 1, OUT forced to 1.
- `maj_majority_domain`: OUT equals majority of three sources.
- `choice_selector_zero_domain`: selector bit 0, OUT follows false source.
- `choice_selector_one_domain`: selector bit 1, OUT follows true source.

Domain metadata:

- `applicable_row_count`
- `applicable_bit_count`
- `match_row_count`
- `mismatch_row_count`
- `matched_bit_count`
- `mismatched_bit_count`
- `missing_reason`
- `status`
- `checked_positions_by_row`
- `domain_complete`

Visible-domain completeness:

- `complete`: every required operator domain has at least adequate direct support and no mismatches.
- `partial_public_support`: required domains exist but are weak or incomplete.
- `missing_domain`: at least one required domain has no applicable public checked positions.
- `diagnostic_only`: mismatches or coverage gaps make the packet unsafe as primary proof.

### Provenance Boundary

Raw formula to public formula provenance may be useful for debugging `ROTR -> ROTL` and fused `NOT` normalization, but it must remain private/debug-only. Public rewrite input may include normalized public formula and public column formulas only. Published CoT must not discuss raw formula provenance.

## Rendering Plan

### Prose Reduction Requirements

The deterministic fallback should implement the compact renderer profile from `model_cot_template.md`, not copy the verbose manual exemplars literally. Token savings should come from removing repeated schema prose, not from removing evidence.

Required compacting policy:

- Use `Trace:` and `Sources:` lines instead of full visible-trace paragraphs.
- Use one `Status:` line before each `Col_N = expression` to declare evidence strength.
- Use one `Legend:` line only when table headers are not self-explanatory.
- Use one `Mapping:` or `Rule:` line for offsets, fills, selector rules, majority rules, and composition domains.
- Use `Rationale:` only for weak, partial, masked, alignment-only, fill-only, or polarity-caveat evidence.
- Do not repeat table schema explanations before every packet.
- Do not delete support rows, evidence rows, mismatch rows, materialization rows, found-formula rows, or formula-replay rows to save tokens.
- Preserve grouped materialization for same-step sibling columns; this is the main safe reduction for deep proofs.
- Preserve one evidence packet per public column even in deep proofs such as `fa3cd146`.

Weak Step_1 renderer phrases should be fixed strings where possible:

```text
partial visible support; materialize as a structured operand for later composition
weak visible support; this does not prove the unary operation alone
alignment-only; the rows fix movement/wraparound, not standalone polarity
polarity caveat; OUT shows the inverted slice, so only alignment is established here
fill-only support; carried source bits are not fully established here
```

Renderer validation should reject or flag overconfident upgrades such as `proves`, `establishes`, or `shows the operation` when the evidence packet status is weak, partial, alignment-only, fill-only, or polarity-caveat.

### Deterministic Fallback Structure

`render_deterministic_fallback()` should become a deterministic template renderer with this flow:

1. Render title.
2. Render support rows table.
3. Render query row with `query_input`.
4. Render `## Formula Search`.
5. For each step:
   - render compact `Trace:` declaration
   - render compact `Sources:` declaration
   - render each column evidence block from structured packets
   - render compact `Status:`, `Legend:`, `Mapping:`/`Rule:`, and limited `Rationale:` lines
   - render `Col_N = expression` after evidence and operation-mapping sentence
   - render support materialization, grouped when multiple sibling columns exist
   - render query computations for the step only when they materially reduce later ambiguity
   - render root validation only if the step contains the root column
6. Render `## Found formula` from public column plan.
7. Render `## Formula replay` from `target_formula_replay`/public replay values.
8. Render `## Boxed answer` with exactly one boxed answer.

### LLM Path Contract

Any LLM rewrite path must use the same `BitRewriteInput` structured contract:

- It receives support rows, query row, ordered steps, public packet data, materialization values, root validation, found formula rows, formula replay rows, and locked final answer.
- It must not infer evidence from raw report text.
- It must be validated by the same `validate_rendered_rewrite()` checks.
- Invalid LLM output falls back to deterministic template rendering.

### Materialization Grouping Rules

- Single-column step: materialization table may appear inside `#### Col_N evidence` after `Col_N = expression`.
- Multi-column step: every `#### Col_N evidence` block appears first, then one `#### Step_N materialization` block includes all sibling columns.
- Grouped materialization table uses expression-bearing `full value` headers for every sibling column.
- Grouped materialization must not compare non-root columns to support-row `OUT`.
- If root column is in a grouped step, render root validation separately with root column full value, `OUT full value`, and status.

### Deep Proof Summarization Rules

- Do not omit any public column from `## Found formula` or `## Formula replay`.
- Do not merge distinct columns with duplicate query values.
- Use compact evidence tables with grouped position labels and `/` group separators.
- For repeated subexpressions, reference the existing public `Col_N`; do not re-explain private canonical dedupe.
- If a deep proof has many Step_1 unary columns, render one evidence packet per column and then group support materialization.
- If packet data is weak, say `partial visible support`, `weak public support`, or `alignment-only evidence`; do not claim complete proof from weak support.
- If packet data is weak, partial, or masked by later composition, use materialize-for-later wording: state exactly what the visible facts show, keep mismatches and ratios visible, and materialize the operand only because later or subsequent composition evidence can test its role.

## Regression Fixture Plan

The manual exemplar files requested for reference are present under `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/` and should be used as structural snapshot references alongside fixture-level assertions.

### `01e395d0`

Expected formula family:

```text
OR(SHR_4(IN), XOR(ROTL_3(IN), NOT_SHL_7(IN)))
```

Assertions:

- Rendered sections match template order.
- No `## Column plan`, `## Target`, `## Target evaluation`, `candidate_`, raw evidence ids, or `Target_Explaining_Bundle`.
- Step_1 has evidence blocks for `SHR_4(IN)`, `ROTL_3(IN)`, and `NOT_SHL_7(IN)` before `Col_1`, `Col_2`, and `Col_3` introductions.
- `SHR_4` evidence is movement evidence with `source IN positions` and `checked OUT positions`.
- `ROTL_3` evidence includes wraparound and, if direct polarity is not available, an explicit alignment/polarity caveat.
- `NOT_SHL_7` evidence includes an inverted movement subrecord and a fixed-fill subrecord.
- Step_1 uses grouped materialization.
- Step_2 renders XOR follow and invert domains.
- Step_3 renders OR follow and force-one domains.
- Root validation compares root column full value to `OUT full value`.
- Formula replay yields final `01011101` if fixture data remains unchanged.

### `0311b798`

Expected formula family:

```text
MAJ(SHL_3(IN), SHR_4(IN), ROTL_5(IN))
```

Assertions:

- Step_1 unary operands have public OUT-facing packets, not synthetic targets.
- MAJ evidence block renders one majority table with three expression-bearing source columns, `majority OUT bits`, `OUT bits`, and status.
- `PatternEvidenceBuilder` exports renderer-ready MAJ packet data, not only internal `consensus_pattern` evidence.
- Root validation is root-only and complete.
- Formula replay includes all MAJ operands and root MAJ column.

### `034fb629`

Expected formula family:

```text
CHOICE(selector,true_source,false_source)
```

Assertions:

- CHOICE visible packet includes selector bits, true operand bits, false operand bits, selected operand bits, `OUT bits`, and status.
- Selector-zero and selector-one domains have completeness/missing-domain metadata.
- Source order preserves semantic `selector`, `true_source`, `false_source`; no commutative sorting is applied to CHOICE.
- Renderer uses `Selector-split evidence` language from `model_cot_template.md`.

### `780bf5c8`

Assertions:

- Step_1 `SHR` evidence includes fixed-fill and movement where applicable.
- Partial `NOT` evidence is marked `partial_public_support` or `weak_public_support`, not rendered as complete.
- AND evidence renders force-zero and follow domains.
- Partial Step_1 evidence does not cause operation-pattern validation to fail as a hard failure.
- Partial Step_1 materializations carry `materialization_rationale` or equivalent status explaining the later-composition dependency without overclaiming.
- Non-root materializations do not include `OUT full value` comparisons.

### `fa3cd146`

Assertions:

- Deep proof remains concise but complete.
- Grouped Step_1 materialization appears after all Step_1 evidence packets.
- Duplicate query values do not merge distinct columns in `## Formula replay`.
- Reused subexpressions are referenced by public `Col_N`; no private canonical-key language appears.
- Root vs intermediate validation distinction is preserved.
- Visible-domain completeness metadata is present for packets and omitted/capped evidence is summarized in rewrite input/debug export.
- Weak Step_1 operands and missing composition domains carry materialization rationale/status that the renderer and LLM can use without adding unstated calculations.

## Implementation Sequence

Use small safe vertical slices. Each slice should keep DTO disclosure validation and render validation green for at least one fixture before widening.

1. Add public evidence packet dataclasses in `patterns.py` without changing renderer output. Populate them for one simple Step_1 unary operation while preserving existing fields.
2. Change `dto.py:_build_steps()` to pass support-row `OUT` as evidence target for Step_1 unary public packets. Add tests proving no query `OUT` exposure.
3. Implement unary public OUT-facing detector for same-position and simple movement cases. Validate on a small synthetic test and one fixture.
4. Add fixed-fill and inverted movement subrecords. Validate on `780bf5c8` and `01e395d0`.
5. Add unary packet status, polarity, value diversity, and mismatch metadata. Ensure partial/alignment-only packets do not hard-fail validation.
6. Extend composition public packets for existing binary `XOR`, `AND`, and `OR`, preserving current branch logic but adding mismatch and domain completeness metadata.
7. Add `MAJ` and `CHOICE` public composition packet export.
8. Update `validation.py:operation_pattern_validation()` to validate packet claims according to packet status instead of treating every public observation as full materialized-to-OUT validation.
9. Extend `rewrite_input.py` dataclasses and `_rewrite_materialization()` to carry packet summaries.
10. Replace deterministic fallback report renderer with the template renderer for a single simple fixture.
11. Update `validate_rendered_rewrite()` and `_validate_ordered_coverage()` to validate natural CoT coverage by `Step_N`, `Col_N`, expression, headings, and boxed answer, not raw candidate/evidence ids.
12. Add grouped materialization rendering and root-only validation rendering.
13. Add found formula and formula replay rendering from public column plan/replay data.
14. Update `debug_export.py` to write public packet views and new render status fields.
15. Run structural regression assertions for all five fixture IDs.
16. Only after deterministic fallback is stable, wire any optional LLM rewrite prompt to the same structured packet contract.

## Risks And Open Decisions

- The manual exemplar files are available under `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/`. Implementation should use them as structural references, while keeping fixture assertions resilient to acceptable prose differences.
- Step_1 public OUT-facing evidence may be weak or misleading for some unary operands because support-row `OUT` reflects the full formula, not the isolated unary operand. The model must represent `alignment_only`, `partial_public_support`, or `polarity_inverted` rather than overclaiming.
- `ROTL_3` in `01e395d0` is the known polarity gap. Decide whether the detector can find direct positive public evidence for non-inverted `ROTL_3`; if not, the renderer must state the caveat and rely on later composition validation without making Step_1 lookahead claims.
- Packet selection thresholds can change proof phrasing. Keep thresholds deterministic and add calibration reports before changing them broadly.
- Visible-domain completeness for `MAJ` and `CHOICE` may be large if every checked bit is emitted. Use grouped positions and capped row details, but keep mismatches and missing domains visible.
- Updating render validation to stop requiring candidate/evidence ids could weaken coverage checks. Replace id checks with stronger structural checks for headings, column expressions, materialization tables, root validation, formula replay, and boxed answer.
- DTO dataclass duplication between `dto.py` and `patterns.py` for visible observation records can cause drift. Prefer one construction owner and field-compatible serialization.
- Adding public packet fields increases payload size. Keep exhaustive bit calculations out of `BitRewriteInput`; carry selected packet rows plus omission metadata.
- Raw formula provenance is useful for debugging normalization but forbidden in pure CoT. Keep provenance private/debug-only and verify disclosure validation catches leaks.
- Same-wave grouped materialization must not accidentally allow sibling columns as evidence sources before the group completes.
- Root validation and non-root diagnostic comparisons both use support-row `OUT` in current validation data. Renderer must distinguish them strictly.
