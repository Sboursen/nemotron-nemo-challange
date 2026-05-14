# Phase 04: Candidate Local Evidence

## Goal

Keep candidate-local evidence grouped under each shown candidate while preserving candidate-phase blindness to eligibility.

## Scope

1. Rewrite or add targeted tests first.
2. Keep one top-level `candidates` array.
3. Keep candidate evaluation blind to `eligible` and `non_eligible_contrast` roles.
4. Require candidate-local explanations to be grounded in binary row examples.

## Direction

1. Each shown candidate should have one stable `candidate_id`.
2. Each shown candidate should include `expression`, `source_column_ids`, `rows`, `pattern_definitions`, and `relation_evidence`.
3. Each candidate assessment should cite both observation refs and candidate-local refs.
4. Candidate explanations should use example-backed reasoning similar in richness to the better old artifact narratives, but under structured fields rather than free-form bullets.
5. Candidate explanations should use the same five-part reasoning structure from the README and must name exact rows, columns, slices, exception rows, and exception bits where relevant.

## File Targets

1. `renderer.py`
2. `prompts/candidates_prompt_template.md`
3. `prompts.py`
4. `validator.py`
5. `generator_v2.py`
6. `tests/test_renderer.py`
7. `tests/test_prompts.py`
8. `tests/test_validator.py`

## Implementation Tasks

1. Add tests first for new candidate DTO shape.
2. Rename packet and validator expectations from `shown_candidates` to `candidates`.
3. Replace `values` with `rows` in candidate DTOs and examples.
4. Ensure multi-source candidates show enough source-column context to be interpretable.
5. Reject candidate outputs that only give a weak generic assessment without explicit row-backed evidence.
6. Ensure candidate prompts dereference all cited observation and candidate-local refs into concrete content present in the same prompt.

## Tests To Add Or Rewrite

1. Candidate input uses `candidates`, not `shown_candidates`.
2. Candidate input uses `rows`, not `values`.
3. Candidate phase does not receive eligibility metadata.
4. Candidate output requires example-backed explanation entries.
5. Candidate output preserves exact candidate ids and expressions.
6. Candidate output rejects entries missing `exception_analysis` or `implication_for_search`.
7. Candidate prompts reject dangling unresolved refs.

## Exit Criteria

1. Candidate-local evidence is grouped and grounded.
2. Candidate phase remains solver-choice-blind and legality-blind.
3. Candidate DTOs are aligned with the new row-based contract.
4. Candidate reasoning entries meet the richer five-part explanation standard.
