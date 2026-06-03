# Standalone Contract: Input, Normalization, And Failures

This file is the local source of truth for input loading and public API hard-fail behavior. A coding agent must not need parent planning documents to implement this contract.

## Canonical Artifact Source

Canonical accepted rows are loaded from:

```text
references/tonghuikang/investigations/bit_manipulation/problems.jsonl
```

Each JSONL row is the entry input to the native reasoner. The formula is not optional for accepted rows.

## Accepted Row Schema

Required fields:

- `id`: non-empty string problem id.
- `examples`: non-empty list of support rows.
- `examples[*].input_value`: exactly 8 binary characters, the support-row `IN`.
- `examples[*].output_value`: exactly 8 binary characters, the support-row `OUT`.
- `target`: exactly 8 binary characters, the query-row `IN`; normalize immediately to `target_input`.
- `chosen_formula`: non-empty formula string.
- `phase_label`: non-empty string metadata.
- `formula_replay_error`: must be `null` for accepted rows.
- `validated_correct`: must be `true` for accepted rows.

Optional or metadata fields:

- `solved_phase`: integer metadata when present.
- `correct`: if present, must be `true` for accepted rows.
- `gold_answer`: hidden evaluation-only answer; never public proof evidence.
- `prediction`: existing evaluation-only prediction; never public proof evidence.
- `original_prompt`, `prompt`, or `question`: optional prompt text, never needed for proof reconstruction.

## Normalized Input Types

Use frozen dataclasses internally. Tuples are preferred for immutable collections.

```python
@dataclass(frozen=True)
class BitInvestigationExample:
    row_id: str
    input_value: str
    output_value: str


@dataclass(frozen=True)
class BitInvestigationProblem:
    id: str
    examples: tuple[BitInvestigationExample, ...]
    target_input: str
    chosen_formula: str
    phase_label: str
    solved_phase: int | None
    original_prompt: str | None
    artifact_metadata: BitInvestigationMetadata


@dataclass(frozen=True)
class BitInvestigationMetadata:
    source_path: str
    line_number: int
    gold_answer: str | None
    prediction: str | None
    correct: bool | None
    validated_correct: bool | None
    formula_replay_error: str | None
```

`artifact_metadata` is private/debug metadata. It must not be copied into public proof DTOs, rewrite input, fallback rendering, or normal `reasoning.py` output.

## Row Identity And Query Discipline

- Assign support row ids as `Row_1`, `Row_2`, ... in artifact order.
- Assign the query row id `Query_Row`.
- Support rows are public with `input_value` and `output_value`.
- The query row is public with `target_input` as its `IN` value and has no public `OUT`.
- The query row is evaluated for every materialized column, but it is never compared to `OUT`.
- Proof-facing row values are always 8-bit binary strings, never decimal or hexadecimal.
- After loader mapping, implementation and DTO-facing code must use `target_input`, not `target`, except when documenting the artifact-field mapping.

## Public API Adapter

`reasoning_bit_manipulation(problem)` accepts two input shapes:

- Existing `reasoners.store_types.Problem` objects passed by `references/tonghuikang/reasoning.py`; use `problem.id` to select the matching canonical investigation row from `problems.jsonl`.
- Direct `BitInvestigationProblem` objects in internal tests.

Minimal compatibility contract for repo-level `Problem` objects:

- accepted object must expose `id: str`.
- `category`, `examples`, `question`, `answer`, and `prompt` may exist but are ignored by bit investigation lookup.
- repository integration may construct the object through its normal problem-loader helper; the bit adapter still reads only `problem.id` and then loads the canonical accepted row.
- missing, non-string, or empty `id` hard-fails with `input_schema_invalid`.
- do not depend on prompt, question, answer, or caller-provided examples; this avoids prompt/answer leakage and keeps public proof rows sourced from the accepted artifact.

`solver.py` receives normalized `BitInvestigationProblem` objects. It must not read JSONL directly except through the input adapter path.

## Hard-Fail Policy

Unsupported or malformed input means hard fail and skip the problem entirely. Do not emit partial public proofs. Do not downgrade unsupported formulas to weak evidence. Do not ask a rewrite layer to repair solver failures.

Hard fail applies to:

- input file missing.
- invalid JSON.
- schema violation.
- invalid 8-bit binary value.
- `chosen_formula` missing or empty.
- `formula_replay_error` not null.
- `validated_correct` not true.
- `correct` present and false.
- formula parse failure.
- unsupported operator.
- unsupported formula shape.
- formula replay mismatch on support rows.
- column-plan lowering failure.
- source-policy violation.
- pattern generation invariant failure.
- candidate calculation failure.
- validation invariant failure.
- disclosure validator failure.
- rewrite input packaging failure.

Hard fail behavior:

- no public proof DTO.
- no rewrite input.
- no natural-language proof text.
- public API returns `None` for the problem.
- structured failure metadata remains private and is persisted only in opt-in debug/export mode.

## Failure Types

```python
BitReasonerFailureCode = Literal[
    "input_file_missing",
    "input_json_invalid",
    "input_schema_invalid",
    "input_not_validated_correct",
    "formula_missing",
    "formula_parse_error",
    "unsupported_operator",
    "unsupported_formula_shape",
    "formula_replay_mismatch",
    "column_plan_error",
    "source_policy_violation",
    "pattern_generation_error",
    "candidate_calculation_error",
    "validation_invariant_failed",
    "disclosure_validator_failed",
    "rewrite_input_packaging_failed",
]

BitReasonerStage = Literal[
    "input_load",
    "input_normalize",
    "formula_parse",
    "formula_replay",
    "column_plan",
    "pattern_generation",
    "candidate_calculation",
    "validation",
    "dto_build",
    "disclosure_validation",
    "rewrite_input",
]


@dataclass(frozen=True)
class BitReasonerFailure:
    problem_id: str | None
    code: BitReasonerFailureCode
    stage: BitReasonerStage
    message: str
    details: Mapping[str, object]


class BitReasonerHardFail(RuntimeError):
    failure: BitReasonerFailure
```

Failure codes:

- `input_file_missing`
- `input_json_invalid`
- `input_schema_invalid`
- `input_not_validated_correct`
- `formula_missing`
- `formula_parse_error`
- `unsupported_operator`
- `unsupported_formula_shape`
- `formula_replay_mismatch`
- `column_plan_error`
- `source_policy_violation`
- `pattern_generation_error`
- `candidate_calculation_error`
- `validation_invariant_failed`
- `disclosure_validator_failed`
- `rewrite_input_packaging_failed`

Stages:

- `input_load`
- `input_normalize`
- `formula_parse`
- `formula_replay`
- `column_plan`
- `pattern_generation`
- `candidate_calculation`
- `validation`
- `dto_build`
- `disclosure_validation`
- `rewrite_input`

Normal public API execution may keep `BitReasonerFailure` in memory but must not persist it. Explicit debug/export private records may include `problem_id`, artifact path, line number, stage, code, formula string, compact details, private formula DAG/debug details, and stack traces.
