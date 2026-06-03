# Standalone Contract: Public DTO And Disclosure Validation

This file is the local source of truth for public proof DTO schemas, serialization, id families, and disclosure validation.

## Serialization Rules

- Use frozen dataclasses internally.
- Serialize with explicit stable dict/list payloads at output boundaries.
- Tuples in dataclasses serialize as lists.
- Do not add DTO versioning for v1.
- Use empty tuples/lists for absent collections.
- Use `None` only for genuinely unavailable scalar values, such as query-row `output_value` or non-root `root_outcome`.
- Every major DTO object has `dto_kind`.
- Public proof records use `dto_kind="public"`.
- Private/debug records use `dto_kind="private"` and must never enter public proof DTOs, rewrite input, fallback rendering, or final output.

## Public Proof Root

```python
@dataclass(frozen=True)
class BitProofDTO:
    dto_kind: Literal["public"]
    problem_id: str
    support_rows: tuple[BitProofRow, ...]
    query_row: BitProofRow
    column_plan: tuple[ColumnPlanNode, ...]
    steps: tuple[BitProofStep, ...]
    root_column_id: str
    final_answer_path: FinalAnswerPath
    final_answer: str
    validation_summary: ProofValidationSummary
```

`BitProofDTO` is the exhaustive public proof and replay/audit source of truth. It is structured and prose-free.

`validation_summary` uses this public schema:

```python
@dataclass(frozen=True)
class ProofValidationSummary:
    dto_kind: Literal["public"]
    root_column_id: str
    root_comparison_id: str
    support_row_count: int
    all_support_rows_match: bool
    mismatched_support_rows: tuple[str, ...]
    query_row_evaluated: bool
    final_answer_locked: bool
    disclosure_validated: bool
    evidence_id_count_by_family: Mapping[str, int]
    support_level_counts: Mapping[str, int]
    omitted_public_evidence_counts: Mapping[str, int]
    validation_warnings: tuple[str, ...]
```

`validation_warnings` may name public validation conditions such as capped evidence or diagnostic-only evidence. It must not include private formula ids, artifact metadata, stack traces, hidden/gold answers, or query-row `OUT` facts.

## Public Rows

```python
@dataclass(frozen=True)
class BitProofRow:
    dto_kind: Literal["public"]
    row_id: str
    row_role: Literal["support", "query"]
    input_value: str
    output_value: str | None
```

Support rows have `output_value`. The query row always has `output_value=None`. Public DTOs must not expose `gold_answer`, query-row `OUT`, or any alias that implies the query output was observed.

## Required Included Public Facts

The proof DTO must include:

- problem id.
- original support examples as parsed `IN -> OUT` rows.
- query row with `target_input` represented as its input value and no `OUT`.
- ordered public column plan.
- ordered public steps.
- step-local candidate ids for pre-materialization validation where needed.
- replayable visible trace deltas.
- Step_1 unary materializations.
- Step_2+ composition materializations.
- public pattern evidence for each operation hypothesis.
- native `OperationHypothesis` objects.
- candidate validation for every materialized column.
- candidate-frontier composition evidence for multi-candidate steps when emitted.
- full computation matrices for every materialized column.
- full root support-row equality checks.
- query-row calculation for every materialized column.
- final root column and final computed answer.
- validation summary.

## Forbidden Public Content

The public proof DTO, rewrite input, fallback render, and normal API output must not include:

- `chosen_formula`.
- formula provenance.
- private formula DAG node ids.
- private canonical structural keys.
- hidden oracle fields such as `gold_answer`.
- prediction metadata.
- `correct`, `validated_correct`, or `formula_replay_error`.
- artifact path, source line, raw JSONL metadata, or private debug metadata.
- query-row `OUT`.
- query-row comparison to `OUT`.
- legacy `pattern_claims`.
- standalone deduction/search objects.
- private ids.
- future result ids inside candidate-frontier composition evidence.
- uncapped debug artifacts.
- prose-only labels such as `strong_fit`, `weak_fit`, `near_match`, or `good_candidate`.
- prose fields such as `transformation_note`, `search_hint`, `claim_summary`, `relationship_text`, `mechanism_hint`, `explanatory_note`, or `why_it_matches`.
- any nested object with `dto_kind="private"`.

## Id Families

Allowed public id families:

- `Row_N`
- `Query_Row`
- `Step_N`
- `Col_N`
- `candidate_N` only as step-local pre-materialization ids scoped by `step_id`
- `PE_N` for pattern evidence
- `PB_N` for pattern bundles
- `VE_N` for validation/local structural evidence
- `CE_N` for composition evidence
- `CMP_N` for comparison records

Evidence ids are globally unique within a `BitProofDTO` and assigned deterministically in traversal order.

Forbidden legacy procedural public id families include:

- `P*`
- `C*`
- `H*`
- `S*`
- `CP*`
- `CR*`
- `D*`
- `G*`
- `Step_N_Cand_*`

## Disclosure Validator

The disclosure validator runs after proof construction and before rewrite input or rendering.

It must verify:

- root object is a valid `BitProofDTO` with `dto_kind="public"`.
- every major nested public DTO object has `dto_kind="public"`.
- no nested `dto_kind="private"` appears anywhere in public payloads.
- query row has `output_value=None`.
- no query-row `OUT` or query-row comparison-to-`OUT` appears in any public record.
- all ids use allowed current public id families.
- no forbidden legacy id prefixes appear.
- references are internally valid: rows, steps, columns, candidates, evidence ids, and source refs resolve in their legal scopes.
- materialization source refs are legal public sources under the visible-trace source policy.
- future columns and same-wave candidate refs are not used as materialization sources.
- private formula ids, canonical keys, hidden/evaluation metadata, old prose/search/deduction fields, and artifact/debug metadata are absent.
- final answer path references a public materialized root column.

Disclosure validation failure is a hard fail. Public API returns `None` and writes no artifacts in normal execution.
