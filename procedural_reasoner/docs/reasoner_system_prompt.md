This file is a compatibility note for the procedural reasoner prompts and contracts.

The active runtime prompt surface is the `prompts/` directory, not this docs file.

Current source-of-truth files:
- `prompts/system_prompt.md`
- `prompts/observations_prompt_template.md`
- `prompts/candidates_prompt_template.md`
- `prompts/deduction_prompt_template.md`
- `prompts/compacting_prompt.md`
- `prompts/operator_definitions.md`

## Runtime Source Of Truth

The active runtime prompt surface is still defined by the files in `prompts/` plus the validators and orchestration in:

- `validator.py`
- `generator_v2.py`

Those runtime files still reflect the live pre-refactor contract.

## Current Runtime Schema Summary

```json
{
  "observations": {
    "pattern_definitions": [{"pattern": "", "definition": ""}],
    "current_trace_patterns": "",
    "diff_patterns": "",
    "cross_column_relationships": "",
    "row_exceptions": "",
    "current_operation_hypothesis": ""
  },
  "candidates": [
    {
      "label": "",
      "expression": "",
      "support": "strong",
      "fit": ""
    }
  ],
  "deduction": "",
  "chosen": ""
}
```

## Planned Refactor Contract

The locked next-contract docs live in:

- `plan/evidence_registry_refactor/README.md`
- `plan/evidence_registry_refactor/phase-03-observation-phase-contract-and-packets.md`
- `plan/evidence_registry_refactor/phase-04-candidate-phase-contract-and-packets.md`
- `plan/evidence_registry_refactor/phase-05-observation-informed-eligibility-and-deduction.md`

That planned contract differs from the current runtime in these key ways:

- observation output replaces the old prose buckets with structured `pattern_claims` and `operation_hypotheses`
- every operation hypothesis carries `hypothesis_id`
- example fields are standardized as `matched_examples` and `excluded_examples`
- hypothesis evidence links use `evidence_refs`
- candidate-phase LLM input uses one top-level `candidates` array and must not leak formula-membership, on-formula status, `eligible`, or `eligibility_id`
- candidate-phase output removes `support` and instead requires exact refs plus concrete example backing
- deduction-phase input also uses one top-level `candidates` array, and only that phase may include legality metadata such as `eligible` and `eligibility_id`
- deduction prompts must explicitly forbid treating legality metadata as evidence

Representative planned target shape:

```json
{
  "observations": {
    "pattern_claims": [
      {
        "claim_id": "C1",
        "pattern_refs": ["P1", "R1"],
        "matched_examples": [
          {
            "row": 0,
            "source_value": "00000110",
            "target_value": "00000000",
            "observed_bits": "00 -> 00"
          }
        ],
        "excluded_examples": [
          {
            "row": 4,
            "source_value": "10011110",
            "target_value": "00101101",
            "observed_bits": "10 -> 11"
          }
        ],
        "claim": "high input bits repeatedly reappear in middle output positions"
      }
    ],
    "operation_hypotheses": [
      {
        "hypothesis_id": "H1",
        "name": "right-shift-like behavior with zero fill",
        "family_tags": ["shift", "right", "zero_fill"],
        "parameter_guess": [2],
        "evidence_refs": ["P1", "R1", "C1"],
        "supported_rows": [0, 1, 5, 7, 8],
        "excluded_rows": [3, 4],
        "matched_examples": [
          {
            "row": 1,
            "input": "11111001",
            "output": "10111110",
            "claim": "high bits appear moved rightward into the middle"
          }
        ],
        "excluded_examples": [
          {
            "row": 4,
            "input": "10011110",
            "output": "00101101",
            "claim": "this row breaks a pure logical shift-right explanation"
          }
        ],
        "transformation_description": "Several rows support a rightward movement family, but some rows require additional mixing."
      }
    ]
  },
  "candidates": [
    {
      "label": "SHR_2",
      "expression": "SHR_2(IN)",
      "fit": "Matches several visible slice-preservation claims, but no exact row match is present.",
      "observation_refs": ["C1", "P1", "R1", "H1"],
      "candidate_refs": ["CP1", "CR1"],
      "matched_examples": [
        {
          "row": 1,
          "candidate_value": "00111110",
          "target_value": "10111110",
          "why_it_matches": "the middle six bits align exactly"
        }
      ],
      "excluded_examples": [
        {
          "row": 2,
          "candidate_value": "00010011",
          "target_value": "10010110",
          "why_it_fails": "the high bit and lower-middle positions diverge"
        }
      ],
      "limitations": "Rows 2 and 4 contradict a pure shift-right explanation."
    }
  ],
  "deduction": {
    "selection_mode": "strongest_evidence",
    "why_chosen_now": "SHR_2(IN) best matches the right-shift hypothesis and the strongest observation-backed slice relationships.",
    "observation_refs": ["H1", "C1", "P1", "R1"],
    "candidate_refs": ["CP1", "CR1"],
    "matched_examples": [
      {
        "row": 1,
        "candidate_value": "00111110",
        "target_value": "10111110",
        "why_it_matters": "the exact middle-bit preservation matches both the candidate evidence and the observation hypothesis"
      }
    ],
    "excluded_examples": [
      {
        "row": 2,
        "candidate_value": "00010011",
        "target_value": "10010110",
        "why_it_limits": "this row shows the candidate is not a complete final explanation by itself"
      }
    ],
    "limitations": "Some rows still suggest additional mixing beyond a pure shift."
  },
  "chosen": "SHR_2(IN)"
}
```

## Contract Notes

Current runtime notes:
- the runtime uses 3 system-prompted reasoning phases plus a separate user-only compaction pass;
- the compaction pass runs without the shared system prompt;
- observations stay candidate-blind;
- candidate evaluation must preserve the exact shown `(label, expression)` pairs;
- candidate comparison belongs only in deduction;
- `chosen` is the exact preferred candidate expression;
- Later final calculation-only steps skip LLM reasoning unless the whole formula has exactly one narrated step;
- fused runtime examples should use direct forms such as `NOT_SHL_7(IN)`;
- active supported operators exclude `REV`, `ZERO`, and `ONES`.

Planned refactor notes:
- candidate-phase output should be example-backed and ref-backed, not only prose-backed;
- deduction legality metadata belongs only in deduction input, not observation or candidate input;
- every claim, hypothesis, candidate evaluation, and deduction must be backed by concrete row-level examples;
- candidate-local refs should use plain phase-local IDs such as `CP1` and `CR1`, not composite IDs such as `ROTL_4:CP1`.
