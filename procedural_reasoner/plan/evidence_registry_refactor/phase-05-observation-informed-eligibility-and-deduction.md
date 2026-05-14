# Phase 05: Observation-Informed Eligibility And Deduction

## Goal

Replace the old single solver-`preferred` choice with an observation-informed `eligible` shortlist and let deduction choose exactly one shown on-formula candidate from that eligible set.

## Scope

1. Rewrite or add targeted tests first.
2. Keep the full immediate on-formula frontier separate from the shown eligible shortlist.
3. Use validated observation output to help the solver shortlist up to 3 eligible on-formula candidates.
4. Keep negatives as weaker contrast-only padding candidates.
5. Redesign deduction so it performs real selection, not post-hoc defense of a solver-preselected choice.

## File Targets

1. `generator_v2.py`
2. `candidates.py`
3. `prompts/deduction_prompt_template.md`
4. `prompts.py`
5. `validator.py`
6. `step_state.py`
7. `tests/test_generator_v2.py`
8. `tests/test_prompts.py`
9. `tests/test_validator.py`

## Required Runtime Shift

The runtime should stop locking one `preferred` candidate before observation and candidate evaluation.

Instead, it should follow this sequence:

1. compute the full immediate on-formula frontier,
2. run observation candidate-blind,
3. shortlist the frontier using solver evidence plus validated observation output,
4. select up to 3 shown eligible on-formula candidates,
5. add weaker negative padding candidates only if needed,
6. run candidate evaluation solver-choice-blind,
7. run deduction as the actual chooser,
8. validate that `chosen` is one of the shown eligible on-formula candidates,
9. materialize the chosen candidate and advance the DAG.

## Solver Shortlist Direction

The solver shortlist should use both:

1. evidence overlap with structured observation claims,
2. machine-usable hypothesis tags from observation hypotheses.

The exact internal shortlist policy can still be refined during implementation, but it should be deterministic and it should stay solver-side. Do not pass numeric shortlist score breakdowns to the deduction LLM.

## Observation Requirements For Shortlisting

Observation output should remain LLM-friendly while exposing enough structure for solver reranking.

At minimum, each operation hypothesis should expose:

1. `hypothesis_id`
2. free-text `name`
3. `family_tags`
4. `parameter_guess`
5. `evidence_refs`
6. `supported_rows`
7. `excluded_rows`

The solver should consume `family_tags` and evidence refs, not try to parse the free-text `name`.

## Eligibility Rules

1. Only shown on-formula immediate candidates may be eligible.
2. Shown eligible candidates should be capped at 3.
3. All shown eligible candidates are legal deduction choices.
4. Negatives are never eligible choices.
5. If fewer than 3 eligible on-formula candidates exist, negatives may be added only as padding.
6. Any shown negative should be solver-ranked below the weakest shown eligible on-formula candidate.

Eligibility metadata should first appear in deduction-phase input, not in observation-phase or candidate-phase LLM input.

## Deduction Contract Direction

Deduction should no longer defend a precommitted solver choice.

Deduction should:

1. compare the shown eligible candidates,
2. use validated observation hypotheses and candidate evidence,
3. choose exactly one eligible on-formula candidate,
4. explain whether the candidate is:
   - the strongest current local fit, or
   - the best exploratory probe for the next step.

Recommended target shape:

```json
{
  "candidates": [
    {
      "label": "ROTL_4",
      "expression": "ROTL_4(IN)",
      "eligible": true,
      "eligibility_id": "E1",
      "fit": "Candidate-local evidence aligns with the active rotation family but still has one excluded row.",
      "observation_refs": ["P2", "R1", "C2", "H1"],
      "candidate_refs": ["CP1", "CR1"],
      "matched_examples": [
        {
          "row": 2,
          "candidate_value": "11110100",
          "target_value": "10010110",
          "why_it_matches": "the middle preserved slice matches the active rotation-oriented claim"
        }
      ],
      "excluded_examples": [
        {
          "row": 4,
          "candidate_value": "11101001",
          "target_value": "00101101",
          "why_it_fails": "this row breaks a pure rotation explanation"
        }
      ],
      "limitations": "Row 4 remains a visible exception."
    }
  ],
  "deduction": {
    "selection_mode": "strongest_evidence",
    "why_chosen_now": "ROTL_4(IN) best matches the active rotation hypothesis and the strongest visible slice-preservation claims.",
    "observation_refs": ["P2", "R1", "C2", "H1"],
    "candidate_refs": ["CP1", "CR1"],
    "matched_examples": [
      {
        "row": 2,
        "candidate_value": "11110100",
        "target_value": "10010110",
        "why_it_matters": "the preserved middle slice matches both the candidate-local evidence and the active hypothesis"
      }
    ],
    "excluded_examples": [
      {
        "row": 4,
        "candidate_value": "11101001",
        "target_value": "00101101",
        "why_it_limits": "this row shows the candidate is still only a local fit"
      }
    ],
    "limitations": "Row 4 remains a visible exception."
  },
  "chosen": "ROTL_4(IN)"
}
```

If the chosen candidate is exploratory rather than the strongest current fit, `selection_mode` should make that explicit.

`eligible` and `eligibility_id` are legality metadata only. Deduction prompts must explicitly forbid using eligibility itself as evidence.

## Implementation Tasks

1. Add tests first for eligible-set construction, negative padding constraints, and deduction choice validation.
2. Replace the generator's early single-`preferred` lock with full-frontier computation plus later eligible shortlisting.
3. Make candidate evaluation prompt and packet solver-choice-blind.
4. Add deterministic solver-side shortlist attachment and ranking that consumes both observation claim overlap and `family_tags` without surfacing score components to the LLM.
5. Replace the deduction prompt so it asks the LLM to choose from the shown eligible on-formula candidates.
6. Update validation so `chosen` must match one shown eligible expression rather than one solver-preferred expression.
7. Preserve enough metadata in semantic state to debug shortlist filtering, eligibility filtering, and final chosen-step advancement.
8. Add prompt rules that require every deduction justification field to be backed by concrete `matched_examples` and/or `excluded_examples`.

## Tests To Add Or Rewrite

1. Full immediate on-formula frontier can be larger than the shown eligible set.
2. Eligible shortlist uses observation-driven scoring signals.
3. Candidate packet does not leak a solver-preselected winner.
4. Deduction may choose only from shown eligible on-formula candidates.
5. Deduction rejects negatives even when they are shown in the packet.
6. Shown negatives are weaker than the weakest shown eligible on-formula candidate.
7. Deduction prompt forbids citing `eligible` or `eligibility_id` as evidence.
8. Deduction output rejects records with no concrete `matched_examples` and `excluded_examples` total.
9. Solver advances the DAG using the chosen eligible candidate rather than a preselected winner.

## Exit Criteria

1. The runtime no longer commits to a single `preferred` candidate before deduction.
2. Up to 3 shown eligible on-formula candidates are shortlisted using solver evidence plus validated observation output.
3. Negatives act only as weaker contrast padding.
4. Deduction performs the actual legal candidate selection.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_generator_v2.py procedural_reasoner/tests/test_prompts.py procedural_reasoner/tests/test_validator.py
```
