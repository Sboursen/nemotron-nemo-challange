# Standalone Contract: Rewrite Input, Rendering, Export, And Calibration

This file is the local source of truth for rewrite packaging, deterministic fallback rendering, public API text behavior, opt-in debug/export, and calibration. This contract is sufficient for implementation without other planning context.

## Rewrite Boundary

The rewrite boundary has three distinct layers:

```text
BitProofDTO
  -> disclosure validation
  -> BitRewriteInput
  -> optional LLM CoT renderer
      -> if valid: return CoT markdown
      -> if unavailable/invalid: return deterministic fallback CoT
```

- `BitProofDTO`: exhaustive public proof and replay/audit source of truth.
- `BitRewriteInput`: pruned public structured payload derived only from `BitProofDTO` for rewrite/rendering.
- rewrite renderer/adapter: downstream text renderer that may use an LLM or deterministic fallback.

Do not collapse these layers. `rewrite_input.py` owns structured packaging only. It does not generate proof prose, call an LLM, or decide the answer.

## BitRewriteInput Schema

```python
@dataclass(frozen=True)
class BitRewriteInput:
    dto_kind: Literal["public"]
    support_rows: tuple[BitProofRow, ...]
    query_row: BitProofRow
    target_input: str
    column_plan: tuple[RewriteColumnPlanNode, ...]
    steps: tuple[RewriteStep, ...]
    root_column_id: str
    final_answer_path: RewriteFinalAnswerPath
    final_answer: str
    boxed_final_answer: str
    validation_summary: RewriteValidationSummary
    rewrite_contract: RewriteValidationContract


@dataclass(frozen=True)
class RewriteColumnPlanNode:
    dto_kind: Literal["public"]
    column_id: str
    step_id: str
    expression: str
    source_refs: tuple[str, ...]
    is_root: bool


@dataclass(frozen=True)
class RewriteStep:
    dto_kind: Literal["public"]
    step_id: str
    visible_columns_before: tuple[str, ...]
    frontier_summary: RewriteFrontierSummary | None
    materializations: tuple[RewriteMaterializationSummary, ...]
    visible_columns_after: tuple[str, ...]


@dataclass(frozen=True)
class RewriteMaterializationSummary:
    dto_kind: Literal["public"]
    candidate_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    computed_support_values: tuple[RewriteRowValue, ...]
    computed_query_value: str
    pattern_bundles: tuple[RewritePatternBundleSummary, ...]
    validation: RewriteColumnValidationSummary
    omitted_detail: RewriteOmissionSummary


@dataclass(frozen=True)
class RewriteFinalAnswerPath:
    dto_kind: Literal["public"]
    source: Literal["materialized_public_root_column"]
    step_id: str
    root_column_id: str
    root_expression: str
    computed_query_value: str
    final_answer: str
    boxed_final_answer: str
```

Rewrite helper summaries use these public schemas. They are compact CoT-facing views derived from `BitProofDTO`; they are not a replacement for the full proof DTO.

```python
@dataclass(frozen=True)
class RewriteFrontierSummary:
    dto_kind: Literal["public"]
    step_id: str
    candidate_ids: tuple[str, ...]
    visible_sources_before: tuple[str, ...]
    composition_evidence_ids: tuple[str, ...]
    omitted_composition_evidence_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class RewriteRowValue:
    dto_kind: Literal["public"]
    row_id: str
    row_role: Literal["support", "query"]
    input_value: str
    computed_value: str
    output_value: str | None


@dataclass(frozen=True)
class RewritePatternBundleSummary:
    dto_kind: Literal["public"]
    bundle_id: str
    evidence_ids: tuple[str, ...]
    operator_supported: str
    expression: str
    required_families: tuple[str, ...]
    present_families: tuple[str, ...]
    missing_families: tuple[str, ...]
    support_level: Literal["direct", "partial", "diagnostic", "fallback"]
    coverage_summary: Mapping[str, int]
    selected_slice_count: int
    omitted_slice_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class RewriteColumnValidationSummary:
    dto_kind: Literal["public"]
    candidate_id: str
    column_id: str
    computation_valid: bool
    all_support_rows_computed: bool
    query_row_computed: bool
    local_evidence_ids: tuple[str, ...]
    comparison_ids: tuple[str, ...]
    composition_evidence_refs: tuple[str, ...]
    root_comparison_id: str | None
    root_all_support_rows_match: bool | None
    mismatched_support_rows: tuple[str, ...]
    support_level_counts: Mapping[str, int]


@dataclass(frozen=True)
class RewriteOmissionSummary:
    dto_kind: Literal["public"]
    omitted_row_detail_count: int
    omitted_bit_detail_count: int
    omitted_pattern_slice_count: int
    omitted_validation_detail_count: int
    omitted_composition_detail_count: int
    omitted_reasons: tuple[str, ...]


@dataclass(frozen=True)
class RewriteValidationSummary:
    dto_kind: Literal["public"]
    root_column_id: str
    root_expression: str
    all_support_rows_match: bool
    final_answer: str
    boxed_final_answer: str
    disclosure_validated: bool
    deterministic_order_validated: bool
    pruning_preserved_required_fields: bool
    support_level_counts: Mapping[str, int]
    omitted_detail_counts: Mapping[str, int]
    validation_warnings: tuple[str, ...]


@dataclass(frozen=True)
class RewriteValidationContract:
    dto_kind: Literal["public"]
    required_step_ids: tuple[str, ...]
    required_column_ids: tuple[str, ...]
    required_materialization_ids: tuple[str, ...]
    required_evidence_ids: tuple[str, ...]
    required_root_column_id: str
    required_final_answer: str
    required_boxed_final_answer: str
    require_exactly_one_boxed_answer: bool
    require_ordered_steps: bool
    require_no_private_fields: bool
    forbidden_terms: tuple[str, ...]
```

`final_answer` is the locked raw 8-bit binary string. `boxed_final_answer` is exactly `f"\\boxed{{{final_answer}}}"`. Both values are public and locked before any rewrite/rendering.

`BitRewriteInput` intentionally omits `problem_id`. Debug/export paths may carry problem ids outside the payload, but the rewrite renderer and final CoT do not need the problem id.

## Rewrite Included And Excluded Fields

Rewrite input includes:

- support rows and query row with 8-bit binary values.
- target input.
- locked raw and boxed final answer.
- final-answer path.
- ordered public column plan.
- ordered step summaries.
- ordered materialization summaries.
- selected pattern bundles and selected pattern slices.
- selected local structural evidence.
- selected comparison summaries.
- selected candidate-frontier composition summaries.
- compact selected summaries already represented by the schemas in this file.
- support-level and validation summaries.
- cap/omission metadata from compact evidence views.
- a `rewrite_contract` used to validate rendered markdown.

Rewrite input excludes:

- private formula DAG ids.
- private canonical structural keys.
- hidden/gold answers.
- problem id.
- query-row `OUT` or query-row comparison to `OUT`.
- raw artifact/debug metadata.
- full `BitCalculation` matrices by default.
- full repeated visible-trace snapshots.
- rejected/off-formula candidate framing.
- old public search/deduction fields.
- natural-language proof prose.

Evidence ordering passed to rewrite is deterministic:

- support rows in artifact order, then query row.
- column plan by ascending `Col_N`.
- steps by ascending `Step_N`.
- candidate-frontier composition summaries before materializations for their step.
- materializations within a step by ascending assigned `Col_N`.
- pattern bundles by deterministic evidence id/family order.
- selected slices by compactness order.
- validation summaries by local structural, comparison, composition refs, then root outcome.
- final-answer path repeated at the end as locked result context.

## Rewrite Pruning And Validation

Pruning rules:

- Pruning mutates only `BitRewriteInput`, never `BitProofDTO`.
- Full public DTO remains the replay/audit/disclosure source of truth.
- Pruning may remove redundant row/bit detail already available in the public DTO.
- Pruning must preserve final-answer path, root equality status, validation failures, support levels, selected evidence ids, cap omission counts, and omitted reasons.
- Pruning must not hide validation failures, alter support levels, alter root equality status, or change the locked answer.

Rendered output validation:

- rendered output must be non-empty markdown-like text.
- rendered output must not be JSON-shaped.
- rendered output must contain exactly one authoritative `\boxed{...}` final-answer rendering.
- a separate strict `Answer:` line is not part of v1 because `reasoning.py` extracts from boxed answers.
- the rendered boxed value must equal `BitRewriteInput.boxed_final_answer`.
- substring-only answer mentions do not count.
- conflicting answer renderings fail validation.
- required step/materialization/evidence coverage from `rewrite_contract` must appear in expected order when the contract requires it.
- rendered output must not expose private/artifact language or forbidden fields.

Allowed public aliases in rendered text:

- support rows: `Row_1`, `Row_2`, ... only.
- query row: `Query_Row` or `target row`.
- columns: public `Col_N` only.
- steps: public `Step_N` only.
- candidates: public `candidate_N` only when present in `BitRewriteInput`.
- evidence: public `PE_N`, `PB_N`, `VE_N`, `CMP_N`, and `CE_N` only when those ids appear in `rewrite_contract.required_evidence_ids` or selected summaries.

Forbidden raw-id and private terms include `problem_id`, `chosen_formula`, `formula_dag`, `canonical_key`, `node_id`, `artifact_metadata`, `validated_correct`, `gold_answer`, `prediction`, `query OUT`, `target OUT`, `private`, `.tmp/`, `debug`, and JSON object delimiters as the outer output shape. Validators should match case-insensitively for terms and should reject raw formula/debug ids that do not match the allowed public alias families.

Coverage matching rules:

- every `required_step_ids` entry must appear once or more in ascending order.
- every `required_column_ids` entry must appear once or more after its producing step and before the final answer section.
- every `required_materialization_ids` entry must appear once or more in its step context.
- every `required_evidence_ids` entry must appear once or more unless the deterministic fallback intentionally omits raw evidence ids; in that case it must mention the corresponding family and support level from the selected summary.
- the root validation section must state whether all support rows match and must list mismatched support rows when any exist.
- the target evaluation section must state `target_input`, root column id, and final raw answer.
- exactly one boxed answer is allowed, and it must be the last answer-like expression in the output.

## Public API Text Behavior

- `build_bit_manipulation_proof_dto(problem)` returns `BitProofDTO` for internal/tests/debug use.
- `build_bit_rewrite_input(dto)` returns `BitRewriteInput` for rewrite/rendering.
- `reasoning_bit_manipulation(problem)` returns markdown text with exactly one `\boxed{answer}` when solved.
- `reasoning_bit_manipulation(problem)` returns `None` when proof construction, root validation, disclosure validation, or rewrite input packaging hard-fails.
- `reasoning_bit_manipulation(problem)` accepts the existing `reasoners.store_types.Problem` object passed by `reasoning.py` and normalizes it internally; internal tests may pass a normalized `BitInvestigationProblem` directly.

Deterministic fallback rendering belongs in the rewrite boundary, not in the proof DTO or procedural evidence core. It consumes `BitRewriteInput` and mechanically emits minimal CoT-style markdown from locked public fields and selected public summaries. It must not invent facts, add private details, alter order-sensitive evidence, or create old-style private search prose.

If optional LLM rewrite is disabled, unavailable, times out, returns JSON-shaped output, omits required coverage, includes forbidden language, changes order, omits the boxed answer, duplicates the boxed answer, or changes the answer, return deterministic fallback CoT generated from valid `BitRewriteInput`. Never ask the LLM to repair a failed proof.

## CoT Scope For Standalone Phases

Exact optional LLM prompt text and rewrite-dot prompt are out of scope for phases 1-12. The standalone requirement for these phases is deterministic fallback plus strict render validation.

The deterministic fallback uses this fixed markdown section order:

- `# Bit manipulation proof`
- `## Support rows`: markdown table with `row`, `IN`, and `OUT` for support rows only.
- `## Target`: one line with `target_input`.
- `## Column plan`: ordered `Col_N`, expression, and source refs.
- `## Steps`: for each `Step_N`, list visible sources, candidate/materialized column, computed support values, computed query value, selected pattern bundle family/support summaries, and validation summary.
- `## Composition observations`: only when selected composition summaries exist.
- `## Root validation`: root `Col_N`, root expression, support-row match status, and mismatch list if non-empty.
- `## Target evaluation`: root `Col_N` applied to `target_input` gives the locked raw final answer.
- `## Final answer`: exactly `\boxed{answer}` and no other boxed expression.

Fallback output must not expose problem id, artifact paths, `chosen_formula`, hidden/gold answers, predictions, validation metadata such as `validated_correct`, private formula DAG ids, private canonical keys, raw debug records, formula provenance, raw DTO/evidence ids unless intentionally mapped to local aliases, or rejected/off-formula candidate framing.

## Opt-In Debug And Export

Normal `reasoning.py` execution writes no artifacts. Debug/export must be explicit.

Default export root is package-local and timestamped unless the caller passes `export_root`:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/<YYYYMMDDTHHMMSSZ>/
```

Explicit `export_root` values are treated as exact output roots for tests/custom runs.

Artifact layout:

```text
public/
  {problem_id}/
    bit_proof_dto.json
    rewrite_input.json
    rendered_cot.md
    render_status.json
    steps/
      Step_N/
        step_dto.json
        visible_trace_before.json
        materializations.json
        pattern_evidence.json
        calculations.json
        validation.json
        visible_trace_delta.json
        frontier_composition_evidence.json  # Step_2+ only when emitted
private/
  {problem_id}/
    failure.json
    formula_debug.json
    formula_dag.json
    solver_debug.json
    calibration_debug.json
    steps/
      Step_N/
        formula_nodes.json
        lowering_debug.json
        raw_detector_debug.json
        raw_composition_debug.json
        raw_calculation_debug.json
status/
  {problem_id}.json
batches/
  {batch_id}/
    batch_request.json
    run_summary.jsonl
    failure_summary.json
    skipped.jsonl
    solved.jsonl
```

`bit_proof_dto.json` is the authoritative complete public proof artifact. Public per-step files are derived views for inspection and calibration; they must not become a second source of truth. Their `source_bit_proof_dto_path` field is export metadata for locating the authoritative DTO and is not part of `BitProofDTO`, `BitRewriteInput`, or rendered CoT text.

Public proof artifacts may include visible trace state, public column plan, patterns, operation hypotheses, candidate validations, materialization steps, row/bit/slice evidence, query-row calculation, final-answer path, rewrite input, rendered fallback/CoT text, and render status. Public artifacts must not include `chosen_formula`, hidden/gold answers, prediction metadata, formula replay metadata, private formula DAG ids, canonical structural keys, query-row `OUT`, query-row comparison to `OUT`, or `dto_kind="private"` objects.

Private/debug artifacts may include chosen formula, formula DAG, parser debug data, canonical structural keys, raw detector candidates, cap losers, raw calibration matrices, validation failures, hard-fail details, and stack traces. Private artifacts are for development only and must never feed `rewrite_input.py`, optional LLM rewrite, deterministic fallback rendering, public DTO construction, or final `reasoning.py` output.

Explicit debug/batch skipped records belong in `skipped.jsonl`; they include problem id, stage, code, compact message, and optional source line. A skipped problem must not get a public proof DTO or rewrite input. Batch failure summaries aggregate counts by failure code and stage.

Artifact payload schemas:

```python
@dataclass(frozen=True)
class RenderStatusArtifact:
    dto_kind: Literal["public"]
    problem_id: str
    renderer: Literal["deterministic_fallback", "llm_validated"]
    rendered: bool
    valid: bool
    validation_errors: tuple[str, ...]
    boxed_final_answer: str
    required_step_ids: tuple[str, ...]
    required_column_ids: tuple[str, ...]
    required_evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class ProblemStatusArtifact:
    dto_kind: Literal["public"]
    problem_id: str
    status: Literal["solved", "skipped", "failed"]
    stage: str
    code: str | None
    public_artifact_dir: str | None
    private_artifact_dir: str | None
    boxed_final_answer: str | None
    created_public_dto: bool
    created_rewrite_input: bool
    created_private_debug: bool


@dataclass(frozen=True)
class BatchRequestArtifact:
    dto_kind: Literal["public"]
    batch_id: str
    mode: Literal["debug_export", "calibration"]
    requested_problem_ids: tuple[str, ...]
    export_public: bool
    export_private: bool
    calibration_mode: str | None
    created_at_utc: str


@dataclass(frozen=True)
class BatchRunSummaryRecord:
    dto_kind: Literal["public"]
    batch_id: str
    problem_id: str
    status: Literal["solved", "skipped", "failed"]
    stage: str
    code: str | None
    boxed_final_answer: str | None
    public_artifact_dir: str | None


@dataclass(frozen=True)
class FailureSummaryArtifact:
    dto_kind: Literal["public"]
    batch_id: str
    total_requested: int
    solved_count: int
    skipped_count: int
    failed_count: int
    counts_by_stage: Mapping[str, int]
    counts_by_code: Mapping[str, int]


@dataclass(frozen=True)
class SkippedRecord:
    dto_kind: Literal["public"]
    batch_id: str
    problem_id: str
    stage: str
    code: str
    message: str
    source_line: int | None


@dataclass(frozen=True)
class SolvedRecord:
    dto_kind: Literal["public"]
    batch_id: str
    problem_id: str
    boxed_final_answer: str
    root_column_id: str
    public_artifact_dir: str
    render_valid: bool


@dataclass(frozen=True)
class PrivateDebugArtifact:
    dto_kind: Literal["private"]
    problem_id: str
    stage: str
    code: str | None
    chosen_formula: str | None
    private_formula_node_ids: tuple[str, ...]
    canonical_keys: tuple[str, ...]
    raw_records: Mapping[str, object]
    stack_trace: str | None


@dataclass(frozen=True)
class PublicStepDerivedView:
    dto_kind: Literal["public"]
    problem_id: str
    step_id: str
    source_bit_proof_dto_path: str
    visible_trace_before: Mapping[str, object]
    materializations: tuple[Mapping[str, object], ...]
    pattern_evidence: tuple[Mapping[str, object], ...]
    calculations: tuple[Mapping[str, object], ...]
    validation: tuple[Mapping[str, object], ...]
    visible_trace_delta: Mapping[str, object]
    frontier_composition_evidence: tuple[Mapping[str, object], ...]
```

`render_status.json`, `status/{problem_id}.json`, `batch_request.json`, `failure_summary.json`, private debug files, and public per-step derived views each store one JSON object matching the corresponding schema. `run_summary.jsonl`, `skipped.jsonl`, and `solved.jsonl` store one schema object per line. `bit_proof_dto.json` and `rewrite_input.json` store the public DTO and public rewrite input schemas. `rendered_cot.md` stores validated markdown text only.

## Calibration

Calibration thresholds are evidence-quality controls, not materialization gates. Calibration must preserve final-answer correctness, public/private boundaries, deterministic ordering, cap accounting, and full computation matrices.

Calibration must support:

- seven-fixture sweep from `README.md`.
- configurable accepted-sample subset for fast iteration.
- full accepted artifact-set run before threshold/cap lock-in.

Calibration configuration and modes:

```python
CalibrationMode = Literal["seven_fixture", "accepted_sample", "accepted_full"]


@dataclass(frozen=True)
class CalibrationConfig:
    dto_kind: Literal["private"]
    mode: CalibrationMode
    problem_ids: tuple[str, ...]
    sample_size: int | None
    random_seed: int | None
    include_private_debug: bool
    export_report: bool
    proposed_thresholds: Mapping[str, int | float]
    proposed_caps: Mapping[str, int]
    lock_in_requested: bool
    full_accepted_problem_ids: tuple[str, ...]
```

Mode behavior:

- `seven_fixture`: exactly the seven fixture ids from the phased README; valid for CI and fast regression.
- `accepted_sample`: deterministic sampled subset of accepted rows using `random_seed`; valid for iteration only. If `random_seed` is `None`, sampling still uses the fixed default seed `0` while preserving `config.random_seed = None` to show the caller did not supply a seed.
- `accepted_full`: every accepted row in the authoritative canonical inventory; required before threshold or cap lock-in.

Authoritative accepted inventory proof:

- The only authoritative proof for `accepted_full` lock-in is the canonical accepted inventory loaded from `investigations/bit_manipulation/problems.jsonl` and filtered to rows with both `correct = true` and `validated_correct = true`.
- Caller-supplied full accepted inventories are non-authoritative metadata. They may be recorded for diagnostics and mismatch detection, but they cannot self-certify that a partial run covered the full accepted set.
- `accepted_full` lock-in is allowed only when the requested problem ids exactly match the canonical accepted inventory, all pass/fail checks pass, lock-in is requested, and at least one threshold or cap change is proposed.

Calibration report schema:

```python
@dataclass(frozen=True)
class CalibrationReport:
    dto_kind: Literal["private"]
    mode: CalibrationMode
    config: CalibrationConfig
    total_requested: int
    total_solved: int
    total_skipped: int
    total_failed: int
    records: tuple[CalibrationReportRecord, ...]
    aggregate_counts: Mapping[str, int]
    support_level_distribution: Mapping[str, Mapping[str, int]]
    fallback_use: Mapping[str, int]
    cap_omissions: Mapping[str, int]
    mismatch_counts: Mapping[str, int]
    examples: Mapping[str, Mapping[str, tuple[Mapping[str, object], ...]]]
    rewrite_payload_size: Mapping[str, int | float]
    pass_fail: CalibrationPassFail
    lock_in: CalibrationLockInDecision


@dataclass(frozen=True)
class CalibrationReportRecord:
    dto_kind: Literal["private"]
    problem_id: str
    status: Literal["solved", "skipped", "failed"]
    final_answer: str | None
    final_answer_changed: bool
    disclosure_valid: bool
    operation_columns_evaluated: int
    counts_by_pattern_family: Mapping[str, int]
    local_structural_counts: Mapping[str, int]
    root_comparison_count: int
    composition_evidence_count: int
    records_emitted_by_family: Mapping[str, int]
    average_selected_records_per_column: float
    empty_local_evidence_columns: int
    cap_omissions: Mapping[str, int]
    overlap_suppression_omissions: int
    single_bit_record_counts: Mapping[str, int]
    support_levels_by_family: Mapping[str, Mapping[str, int]]
    root_vs_non_root_distribution: Mapping[str, int]
    no_local_evidence_operator_distribution: Mapping[str, int]
    fallback_use: Mapping[str, int]
    mismatch_counts: Mapping[str, int]
    rewrite_payload_bytes: int
    examples: Mapping[str, Mapping[str, tuple[Mapping[str, object], ...]]]


@dataclass(frozen=True)
class CalibrationPassFail:
    dto_kind: Literal["private"]
    passed: bool
    reasons: tuple[str, ...]
    final_answers_preserved: bool
    disclosure_preserved: bool
    deterministic_order_preserved: bool
    no_private_public_leakage: bool


@dataclass(frozen=True)
class CalibrationLockInDecision:
    dto_kind: Literal["private"]
    lock_in_allowed: bool
    mode: CalibrationMode
    full_accepted_run_completed: bool
    full_accepted_inventory_proven: bool
    threshold_changes: Mapping[str, int | float]
    cap_changes: Mapping[str, int]
    reasons: tuple[str, ...]
```

Required report fields include:

- total accepted problems and parse failures.
- operation-like columns evaluated.
- Step_1 pattern family counts.
- Step_2+ pattern family counts.
- local structural validation counts.
- root comparison counts.
- composition-evidence counts.
- records emitted per family.
- average selected records per column.
- empty local-evidence columns.
- cap omissions and overlap-suppression omissions.
- single-bit record counts by family.
- support-level distribution by family.
- examples for each family and suppression reason.
- root versus non-root distributions.
- formula/operator distributions for columns receiving no local evidence.
- fallback use.
- mismatch counts.
- rewrite payload size impact after pruning.

Pass/fail and lock-in criteria:

- fail if any solved baseline final answer changes.
- fail if any public DTO, rewrite input, fallback render, or public artifact leaks private fields.
- fail if deterministic ordering, cap accounting, or root validation semantics change.
- fail if threshold changes alter materialization decisions or final-answer paths; thresholds control evidence quality only.
- CI may pass on `seven_fixture`; threshold/cap lock-in is not allowed from `seven_fixture` or `accepted_sample`.
- threshold/cap lock-in is allowed only after `accepted_full` completes against the authoritative canonical accepted inventory, all pass/fail checks pass, and report deltas are reviewed.
- lock-in records must name exact threshold/cap changes and must not contain private formula ids in public artifacts.

Re-run equivalent calibration for pattern detectors:

- Step_1 unary body/fill/wrap slice grouping.
- Step_1 `constant_region` shift fill-edge evidence versus rotate wraparound coincidental constants.
- Step_2+ `XOR`, `AND`, and `OR` branch evidence.
- `CHOICE` selector splits.
- `MAJ` consensus evidence.
- fallback families.
- `MAX_PATTERN_SLICES_PER_FAMILY = 6` omissions.
- rewrite pruning sufficiency without duplicating full computation matrices.

Calibration summaries can be private debug artifacts if they contain raw unpruned evidence or parser/formula metadata. Public DTOs contain only selected public evidence and public omission metadata.
