# CoT Implementation Planning Checklist

This file tracks the deferred CoT-specific design and implementation-planning work for the bit-manipulation reasoner.

The main `additional_checklist.md` should stay focused on active implementation and test work. CoT work here remains deferred until the rewrite contract is resumed.

## Settled CoT Direction

- [x] Name the final markdown SFT target `CoT`.
- [x] Decide that CoT must not expose the problem id.
- [x] Decide that CoT must be grounded in facts from the original `data/train.csv` prompt plus calculations derived from those facts.
- [x] Decide that CoT should mimic the public solver trace: initial truth table, step observations, candidates, evidence-based materialization, materialized truth tables, root validation, and target evaluation.
- [x] Decide that CoT needs selected solver evidence converted into prose, not just tables.
- [x] Decide that final answer must appear exactly once as `\boxed{...}` in v1, without a separate strict `Answer:` line.

## Deferred CoT Contract Decisions

- [ ] Define the exact CoT section template and section ordering.
- [ ] Define the CoT-facing evidence packet shape passed through `BitRewriteInput`.
- [ ] Decide how much support-row table detail the CoT should render.
- [ ] Decide how column-plan and materialization tables should be rendered in prompt-facing language.
- [ ] Decide how selected pattern evidence should be rendered as rigorous prose without inventing evidence.
- [ ] Decide how selected validation/comparison/composition evidence should be rendered.
- [ ] Define wording rules that avoid formula provenance, hidden-answer language, artifact metadata, raw DTO ids, and rejected/off-formula framing.
- [ ] Define required CoT coverage that post-rewrite validation must enforce.
- [ ] Define deterministic fallback CoT template separately from the LLM CoT template.
- [ ] Define post-rewrite validator behavior for extra sections, missing sections, duplicate answers, unknown ids/aliases, forbidden private terms, dropped evidence, and answer mismatch.
- [ ] Refine the rewrite-dot prompt using `references/tonghuikang/prompts/bit_manipulation_reasoners/canon/cot.md` as style inspiration without copying its problem-id/search leakage.

## Deferred CoT Implementation Tests

- [ ] Add full CoT template rendering tests once the CoT contract is settled.
- [ ] Add CoT coverage-validation tests once the section template and evidence packet shape are settled.
- [ ] Add rewrite-dot prompt regression tests once the prompt contract is settled.
