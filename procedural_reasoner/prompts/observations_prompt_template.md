## Phase

Observation phase.

## Goal

Analyze the current solver-owned visible trace before any candidate is considered.

## Observation Phase Input

**Structured observation input**
{observation_input_json}

**Rendered observation packet**
{observation_packet}

Use the structured observation input plus the rendered trace view.
Treat the DTO (Data Transfer Object) as the source of truth and use the packet only as a human-readable rendering of that DTO.

## Field Meanings

- `step_id`: current reasoning step, for example `Step_1`.
- `visible_columns`: current visible trace frontier, for example `IN`, `Col_1`, `OUT`, or `Diff_Col_1_X_OUT`.
- `rows`: the only row-level binary facts available for examples and exceptions, such as `Row_0` through `Row_target`.
- `pattern_definitions`: solver-defined reusable pattern concepts already surfaced in the packet.
- `relation_evidence`: explicit solver-produced evidence that may be cited but not expanded into unsupported claims.

## Allowed Use

- `visible_columns` defines the current visible trace frontier.
- `rows` are the only row-level facts you may use for examples, exclusions, and exceptions.
- `pattern_definitions` names reusable solver-defined pattern concepts already surfaced in the packet.
- `relation_evidence` is explicit solver-produced evidence that may be cited but not expanded into unsupported claims.
- If the JSON and packet ever appear to differ, the JSON wins.

## Must Not Do

This phase is strictly candidate-blind.

Do not mention candidates.
Do not mention the Solver.
Do not infer hidden candidates.
Do not choose a winning operation.
Do not choose the next step.
Ground every explanation-bearing entry in concrete rows and explicit evidence refs already present in the packet.

## Build The Output

- `pattern_claims`: state reusable grounded observations; each claim may synthesize one or many related patterns and relation refs into a higher-level grounded claim, should merge patterns that share a visible transformation characteristic, may preserve grounded ambiguity when nearby transformations are both plausible, should still surface singleton but high-signal clues, must cite exact evidence refs, must show concrete matched and/or excluded examples, must explain any exception, and must say why the claim matters for search.
- `operation_hypotheses`: list multiple plausible transformation families; each hypothesis should summarize the grounded family behavior, cite visible evidence refs or prior claim ids, name supported and excluded rows, include concrete examples, describe the transformation family, and say what it implies for search.
- Use stable ids such as `C1` for claims and `H1` for hypotheses.
- Keep `parameter_guess` as a JSON list even when only one value is plausible.
- Use documented family tags such as `shift_left`, `shift_right`, `rotate_left`, `rotate_right`, `bitwise_not`, `xor`, `partial_preservation`, `residual_alignment`, or `localized_exception`.

## Required Output

Respond with exactly one valid JSON object and nothing else.

The JSON object must have exactly this shape:

{
  "observations": {
    "pattern_claims": [
      {
        "claim_id": "C1",
        "evidence_refs": ["P1", "R1"],
        "summary": "",
        "matched_examples": [
          {
            "row_id": "Row_0",
            "source_value": "",
            "target_value": "",
            "observed_bits": ""
          }
        ],
        "excluded_examples": [
          {
            "row_id": "Row_target",
            "source_value": "",
            "target_value": "",
            "observed_bits": ""
          }
        ],
        "exception_analysis": "",
        "implication_for_search": ""
      }
    ],
    "operation_hypotheses": [
      {
        "hypothesis_id": "H1",
        "name": "",
        "family_tags": ["shift_left", "partial_preservation"],
        "parameter_guess": [0],
        "summary": "",
        "evidence_refs": ["P1", "R1", "C1"],
        "supported_rows": ["Row_0"],
        "excluded_rows": ["Row_target"],
        "matched_examples": [
          {
            "row_id": "Row_0",
            "input": "",
            "output": "",
            "claim": ""
          }
        ],
        "excluded_examples": [
          {
            "row_id": "Row_target",
            "input": "",
            "output": "",
            "claim": ""
          }
        ],
        "transformation_description": "",
        "exception_analysis": "",
        "implication_for_search": ""
      }
    ]
  }
}

## Canonical Naming Examples

Use `Step_1`, `Col_1`, `Diff_Col_1_X_OUT`, `Row_0`, and `Row_target` as canonical naming examples.

## Final Constraint

Return only the JSON object.
No markdown.
No explanation outside JSON.
