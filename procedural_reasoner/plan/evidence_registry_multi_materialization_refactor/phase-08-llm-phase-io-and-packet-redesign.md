# Phase 08: LLM Phase IO And Packet Redesign

## Goal

Redesign phase DTOs and packet rendering so the new runtime stays token-feasible while preserving richer grounded explanations.

## Scope

1. Rewrite or add targeted tests first.
2. Standardize row-based DTOs for all phases.
3. Render human-readable packets from those DTOs.
4. Keep all examples in full binary strings only.
5. Avoid generic one-line explanation fields.

## Global DTO Rules

1. Use `rows`, not `values`.
2. Each row uses a common structure for example rows and the target row.
3. Use `?` for unknown target outputs or diff cells.
4. Never use hexadecimal or decimal examples.
5. Output DTOs should prefer ids over copied expressions where possible.
6. Candidate phase uses top-level `candidates`.
7. Deduction phase is the only phase that sees eligibility roles.
8. `Step_1` observation input contains no `Col_N` or `Diff_Col_N_X_OUT` columns.
9. Any id referenced in a prompt payload must resolve to concrete content inside that same payload.
10. All DTOs reject unknown fields.
11. `candidate_id` uses flat step-qualified ids such as `Step_2_Cand_1`.
12. Remove old fields such as `fit`, `limitations`, `preferred`, `support`, and singular `chosen` from the new contracts.

## Required Id And Cell Rules

1. `step_id` matches `Step_\\d+`.
2. derived `column_id` matches `Col_\\d+`.
3. diff ids match `Diff_Col_\\d+_X_OUT`.
4. `candidate_id` matches `Step_\\d+_Cand_\\d+`.
5. row ids match `Row_\\d+` or `Row_target`.
6. known binary cells match `[01]{8}`.
7. only target `OUT` and target diff cells may be `?`.

## Row Shape

Recommended shared row shape:

```json
{
  "row_id": "Row_1",
  "kind": "example",
  "cells": {
    "IN": "11111001",
    "OUT": "10111110",
    "Col_1": "00111110",
    "Diff_Col_1_X_OUT": "10000000"
  }
}
```

Target row example:

```json
{
  "row_id": "Row_target",
  "kind": "target",
  "cells": {
    "IN": "01011011",
    "OUT": "?",
    "Col_1": "00010110",
    "Diff_Col_1_X_OUT": "?"
  }
}
```

## Prompt And Packet Direction

1. Observation packet should render the shared trace once.
2. Candidate packet should avoid repeating large full tables unless necessary.
3. Deduction input should focus on ids, grounded summaries, and explicit eligibility roles.
4. Explanation entries should carry full row examples similar in richness to the better parts of the old artifact narratives, not generic short statements.
5. Prompts should explicitly ask for example-backed explanations.
6. Prompt renderers must inline or attach the actual content behind any referenced ids so the LLM never sees a dangling ref.
7. Prompt renderers should treat DTOs as source of truth and should not reconstruct semantic meaning from markdown or ad hoc packet text.

## Explanation Contract Direction

Minimum rule for explanation-bearing entries in all phase outputs:

1. include `summary`,
2. include `evidence_refs` when applicable,
3. include concrete `matched_examples` and/or `excluded_examples`,
4. include `exception_analysis`,
5. include `implication_for_search`,
6. explain why the cited binary rows support the entry.

Reject generic entries such as:

1. "a small rotation may reduce the mismatch",
2. "this candidate is plausible",
3. "the residual looks smaller".

Accept only entries that name explicit row behavior and why it matters.

## File Targets

1. `prompts/system_prompt.md`
2. `prompts/observations_prompt_template.md`
3. `prompts/candidates_prompt_template.md`
4. `prompts/deduction_prompt_template.md`
5. `prompts.py`
6. `renderer.py`
7. `validator.py`
8. `tests/test_prompts.py`
9. `tests/test_renderer.py`
10. `tests/test_validator.py`

## Implementation Tasks

1. Add tests first for row-based DTOs and binary-only examples.
2. Redesign prompt templates around the new DTOs.
3. Remove stale references to `support`, `preferred`, `chosen`, and similar old-contract terms.
4. Ensure prompt examples use full binary strings and `?` only.
5. Trim packet repetition while preserving enough grounded detail for reasoning quality.
6. Add renderer rules or helper structures so referenced evidence is always dereferenced inside the rendered prompt.
7. Lock deduction input to explicit `eligible_candidate_ids`, optional `non_eligible_contrast_candidate_id`, and role-labeled candidates.
8. Use exact `candidate_id` plus `expression` preservation in candidate and deduction outputs.

## Tests To Add Or Rewrite

1. Prompt examples contain no hexadecimal or decimal numbers.
2. Prompt examples use `rows` and `candidates`.
3. Deduction prompt uses `materialized_candidate_ids` rather than a singular `chosen` field.
4. Prompt instructions require example-backed explanations.
5. Packet renderers remain downstream of DTOs rather than discovering facts themselves.
6. Rendered prompt payloads reject dangling unresolved refs.
7. Prompt instructions require the five-part reasoning structure in explanation-bearing outputs.
8. Prompt examples use `Step_N_Cand_M` ids.

## Exit Criteria

1. All phase IO contracts are row-based and binary-only.
2. Prompt examples are consistent with the new runtime semantics.
3. Prompt scale remains acceptable for the expected frontier size.
4. Every prompt payload resolves all cited evidence ids into concrete content.
