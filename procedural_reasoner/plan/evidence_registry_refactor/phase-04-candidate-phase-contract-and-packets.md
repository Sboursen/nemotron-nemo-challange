# Phase 04: Candidate Phase Contract And Packets

## Goal

Redesign candidate packets around candidate-local structured evidence grouped under each shown candidate, while preserving exact shown `(label, expression)` identities.

## Scope

1. Rewrite or add targeted tests first.
2. Keep candidate evidence grouped per candidate.
3. Allow candidate-local evidence to reference observation artifact IDs.
4. Keep candidate-local namespaces separate from observation namespaces.
5. Preserve exact label/expression validation.
6. Keep candidate packets solver-choice-blind.

## File Targets

1. `renderer.py`
2. `prompts/candidates_prompt_template.md`
3. `prompts.py`
4. `generator_v2.py`
5. `validator.py`
6. `step_state.py`
7. `tests/test_renderer.py`
8. `tests/test_prompts.py`
9. `tests/test_validator.py`
10. `tests/test_generator_v2.py`

## Candidate Evidence Direction

Candidate phase should group evidence under each candidate record rather than maintain one flat registry for the whole phase.

Each candidate block should carry at minimum:

1. exact `candidate_label`,
2. exact `candidate_expression`,
3. `observation_refs`,
4. candidate-local `pattern_definitions`,
5. candidate-local `relation_evidence`,
6. any required operator definition blocks.

Candidate-local IDs should use separate namespaces such as `CP*` and `CR*`.
Candidate-local IDs should be plain phase-local IDs such as `CP1` and `CR1`, not composite names such as `ROTL_4:CP1`.
`observation_refs` may point to observation `P*`, `R*`, `C*`, and `H*` IDs when those refs are deterministically attached.

Candidate-phase input must not expose:

1. formula-membership status,
2. on-formula status,
3. eligibility state,
4. eligibility IDs,
5. any other solver-side legality hint beyond the plain shown candidate list.

## Candidate Output Direction

The candidate response may remain candidate-by-candidate in spirit, but it should be grounded in the new structured evidence model.

Preserve:

1. exact shown `(label, expression)` pairs,
2. exact-choice validation rules.

Do not let candidate output depend on packet-only prose summaries.
Do not leak any solver-side winner choice in the candidate packet or candidate prompt.

Candidate output should be example-backed and structured around:

1. exact `label`,
2. exact `expression`,
3. `fit`,
4. `observation_refs`,
5. `candidate_refs`,
6. `matched_examples`,
7. `excluded_examples`,
8. `limitations`.

Candidate output should not include a `support` field after the contract cutover.

## Implementation Tasks

1. Add tests first for candidate grouping, candidate-local evidence IDs, and cross-phase observation references.
2. Update packet rendering so candidate tables and candidate evidence are rendered from precomputed structured records.
3. Ensure candidate packets do not show illegal non-visible operand expressions.
4. Keep the candidate prompt input under one top-level `candidates` key with no eligibility split shown to the LLM.
5. Keep operator-definition rendering restricted to the candidate phase and deduction phase where needed.
6. Update stored step artifacts so candidate-local evidence and candidate responses are serialized clearly.
7. Add deterministic attachment rules for `observation_refs` so those refs are computed from evidence overlap rather than free-text guessing.

## Tests To Add Or Rewrite

1. Candidate packet groups evidence under each shown candidate.
2. Candidate packet may reference observation `P*`, `R*`, `C*`, and `H*` IDs while keeping its own `CP*` and `CR*` namespaces.
3. Candidate packet preserves exact label/expression identity.
4. Candidate packet does not expose formula-membership status, on-formula status, or eligibility metadata.
5. Candidate validation still rejects missing, extra, duplicate, or renamed `(label, expression)` pairs.
6. Candidate validation rejects outputs that omit both `matched_examples` and `excluded_examples` for a candidate.
7. Candidate packet does not leak a solver-preselected winner and does not depend on recomputed pattern extraction inside the renderer once the registry cutover is complete.

## Exit Criteria

1. Candidate packets consume grouped candidate-local evidence.
2. Candidate-local namespaces are distinct from observation namespaces.
3. Candidate phase can cite observation evidence without collapsing the phase boundary.
4. Candidate phase remains solver-choice-blind and legality-blind.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_renderer.py procedural_reasoner/tests/test_prompts.py procedural_reasoner/tests/test_validator.py procedural_reasoner/tests/test_generator_v2.py
```
