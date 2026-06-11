# Manual CoT Template Session Progress Report

## Scope

This report summarizes the current manual-CoT/template session for the bit manipulation reasoner rewrite work under:

`references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/`

The session focused on aligning manual natural CoT exemplars, the canonical model response template, and the planned reasoner/LLM rewrite contracts so future implementation can preserve the evidence discipline shown in the gold manual CoT.

## Major Work Completed

### Drift audit against gold manual CoT

The session audited newer manual CoT examples against the gold exemplar:

`references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-01e395d0.md`

The audit treated `manual-natural-cot-01e395d0.md` as the reference for response shape, evidence boundaries, and how to narrate bit-column reasoning without adding unsupported calculations. The main drift found was that some newer drafts risked overstating what weak or partial Step_1 evidence proves, especially when a column's role only becomes evident after later/subsequent composition evidence.

### Manual CoT exemplar normalization

Manual CoT exemplars were normalized into pure target reasoner responses. The normalized form removes planning/meta commentary and keeps the files as direct examples of what the reasoner should emit to the model/user-facing reasoning stream.

The normalization target is a natural, evidence-grounded solution with explicit final-answer behavior, not an implementation note, critique, or edit trace.

### Canonical template document

A canonical template document was created at:

`references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/model_cot_template.md`

This file captures the intended response structure and language pattern for future generated CoT. It gives implementers a stable template for model-facing reasoning and for validating whether generated responses drift away from the gold manual style.

### Reasoner implementation plan

A detailed reasoner implementation plan was created at:

`references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/reasoner_code_change_plan.md`

This plan translates the manual-template findings into concrete implementation expectations for the bit manipulation reasoner rewrite. It should be the main implementation handoff for code changes after the manual/template work is reviewed.

### Public DTO and LLM prompt contract

A public DTO plus LLM prompt contract was created at:

`references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/llm_rewrite_dto_prompt_contract.md`

This document defines the public structured data and prompt contract needed for LLM-assisted rewriting while preserving the evidence constraints discovered in the manual exemplars.

### Six additional manual dry-runs

Manual dry-runs were created for six additional problems:

- `ffce9e31`
- `ffa4e736`
- `f5d096da`
- `e98106b7`
- `d6f4e854`
- `567e3da4`

These were added to broaden coverage beyond the original exemplars and expose stress points in the template and DTO contract.

## Gold Rule From Stress Points

The key rule discovered during the stress-point review is:

Weak or partial Step_1 evidence must not be overstated. Materialize the column as a structured operand because later/subsequent composition evidence can make the role evident. Derive only complementarity or insight that is visible from the shown evidence, with no extra calculations.

Practical meaning for implementation:

- If Step_1 only partially supports a role, the reasoner should not claim certainty from that step alone.
- The relevant bit column should still be represented as a structured operand so later composition evidence can resolve or clarify its role.
- The explanation may state complementarity or observed insight only when it is directly visible in the displayed evidence.
- The response must avoid introducing unstated arithmetic, hidden transforms, or extra calculations that are not shown in the evidence trail.

This rule was folded back into the nomenclature, template, and prompt-contract direction so future code generation and LLM rewriting are aligned with the gold evidence discipline.

## Documentation Updates From This Session

The session updated the working documentation set for the rewrite to encode the gold rule and related evidence constraints:

- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/model_cot_template.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/reasoner_code_change_plan.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/llm_rewrite_dto_prompt_contract.md`

The updates should be read together: the template defines the target response, the implementation plan defines the code-change direction, and the DTO/prompt contract defines the public structured interface and rewrite constraints.

## Manual CoT File Movement

All manual CoT files from this work were moved from the temporary project scratch area into the canonical plan location:

`references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/`

The temporary `.tmp` location should be treated only as historical context for where drafts originated, not as the canonical path for any current manual CoT artifact.

## Current Manual CoT Inventory

The manual CoT files now under `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/` are:

- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-01e395d0.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-0311b798.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-034fb629.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-780bf5c8.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-fa3cd146.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-ffce9e31.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-ffa4e736.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-f5d096da.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-e98106b7.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-d6f4e854.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-567e3da4.md`

## Current Artifact Inventory

Current rewrite-fix planning artifacts:

- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/model_cot_template.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/reasoner_code_change_plan.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/llm_rewrite_dto_prompt_contract.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/natural_substep_proof_plan.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/manual_cot_template_session_progress_report.md`

Canonical manual CoT artifact directory:

`references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/`

## Prose Reduction Follow-Up

A follow-up orchestration pass analyzed every canonical manual CoT for token sinks and normalized compacting rules. The resulting direction is:

- Keep all support rows, evidence rows, mismatch rows, materialization rows, found-formula rows, formula-replay rows, and the boxed final answer.
- Remove repeated table-schema prose and long operation explanations.
- Prefer compact table-first sections with `Trace:`, `Sources:`, `Status:`, `Legend:`, `Mapping:`, `Rule:`, and limited `Rationale:` lines.
- Group same-step sibling materialization tables rather than repeating full-value tables per column.
- Use fixed weak/partial Step_1 phrases so limited evidence cannot be upgraded into standalone proof.
- Defer LLM rewriting until the deterministic fallback can produce this compact response shape with acceptable token count.

The compact renderer profile was added to:

- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/model_cot_template.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/reasoner_code_change_plan.md`
- `references/tonghuikang/reasoners/bit_manipulation/plan/rewrite_fix/llm_rewrite_dto_prompt_contract.md`

### Compact Manual Fixture Orchestration Run

The first compact manual fixture conversion updated:

- `references/tonghuikang/reasoners/bit_manipulation/plan/manual_cot/manual-natural-cot-f5d096da.md`

This fixture is the low-risk compact anchor: a single `ROTL_5(IN)` root proof with complete visible support and no weak/partial/composition caveat. The conversion replaced repeated schema prose with `Trace:`, `Sources:`, `Status:`, `Legend:`, `Mapping:`, and `Root check:` lines while preserving every support row, evidence row, root-validation row, formula-replay row, and the single boxed final answer.

Tokenizer check with `references/tonghuikang/tokenizer.json`: the reconstructed pre-conversion `f5d096da` manual CoT was 1,171 tokens; the compact version is 1,112 tokens. This first anchor saves 59 tokens, or 5.04%. The low percentage is expected for this short proof because table rows dominate the token count; larger weak/composition fixtures should show more savings from prose normalization.

`tests/fixtures.py` was intentionally not expanded in this run. Its `REQUIRED_FIXTURE_IDS` tuple drives broad parametrized regression coverage, so adding `f5d096da` should be handled in a separate test-expansion run with synchronized expected-answer updates.

### First Reasoner Code Slice

The first reasoner code modification implemented the compact deterministic fallback vertically for the `f5d096da` anchor without expanding global required fixture coverage.

Changed implementation/test files:

- `references/tonghuikang/reasoners/bit_manipulation/rewrite_input.py`
- `references/tonghuikang/reasoners/bit_manipulation/tests/test_fallback_render.py`

The renderer now has a narrowly gated compact natural branch for the simple complete root case `ROTL_5(IN)`. It emits the template sections `## Query row`, `## Formula Search`, `## Found formula`, `## Formula replay`, and the then-current final-answer section; uses `Trace:`, `Sources:`, `Status:`, `Legend:`, `Mapping:`, and `Root check:` lines; and avoids the old report/debug terms `## Column plan`, `## Target evaluation`, `candidate_`, and `Target_Explaining_Bundle` for this slice.

Validation was updated narrowly so compact natural summaries can satisfy required materialization/evidence coverage without exposing raw candidate/evidence ids. Existing old-style fallback output remains unchanged for the current `REQUIRED_FIXTURE_IDS` regression set, including the one-step `ROTL_6(IN)` fixture.

Verification run from `references/tonghuikang`:

- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py::test_f5d096da_compact_natural_fallback_rendering -q` passed.
- `uv run --frozen pytest reasoners/bit_manipulation/tests/test_fallback_render.py -q` passed with 35 tests.

## Next Implementation Recommendations

Recommended next steps for future implementers:

1. Next-session priority: focus on the procedural deterministic fallback rewrite before the LLM rewrite. Token counts for the current canonical manual CoTs are too high for practical prompt rewriting in their present style, especially the larger deep-proof examples. The fallback renderer should first prove that the target response can be generated compactly and deterministically.
2. Reduce fallback prose and repetition aggressively while preserving the evidence contract. Prefer compact table-first output, one trace/source declaration per step, grouped materialization tables, concise weak/partial support wording, and no repeated explanations of the same schema.
3. Treat `llm_rewrite_dto_prompt_contract.md` as deferred until the procedural fallback has a much smaller, validated response shape. Revisit LLM rewriting only after the fallback output token budget is acceptable.
4. Use `model_cot_template.md` as the output-style source of truth before changing reasoner code, but implement a compact renderer profile rather than copying the verbose manual exemplar prose literally.
5. Implement from `reasoner_code_change_plan.md`, keeping changes focused on producing the documented target response shape.
6. Add verification that weak or partial Step_1 evidence is not converted into an overconfident claim.
7. Validate generated reasoner responses against the canonical manual CoT files in `plan/manual_cot/`, with special attention to cases where later/subsequent composition evidence clarifies the role of a structured operand.
8. Avoid adding hidden calculations to explanations; only derive complementarity or insight visible from shown evidence.

No reasoner code or manual CoT files were changed by this progress-report update. The follow-up changed only rewrite-fix planning/template documents.
