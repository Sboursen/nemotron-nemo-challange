# Questions

## Non-Blocking

- Should `BitRewriteInput` keep its class name with a schema-version bump, or should implementation introduce a new public rewrite DTO class? Non-blocking: phase 03 requires the public field contract and allows the subagent to choose the smallest implementation shape.
- Which existing required fixture ids should be expanded into compact natural assertions first after `01e395d0` and `0ec17d2e` are converted? Non-blocking: phases prioritize frozen manual anchors before broad fixture expansion.

## Answered By Existing Docs

- The compact target shape is authoritative in `model_cot_template.md`.
- The `f5d096da` compact slice is the baseline public behavior.
- Weak or partial evidence must not be overstated.
- `OUT` is evidence/check data only.
- Evidence rows and mismatch rows must not be removed to save tokens.
- The orchestrator coordinates/reviews/records; subagents implement sequentially with TDD.
- The old report/debug renderer is removed from procedural final CoT paths; no retained old renderer is part of this rollout.
- Manual CoT fixtures under `reasoners/bit_manipulation/plan/manual_cot/` are frozen anchors unless the user explicitly unfreezes them.
- Phase 03 defines the DTO/public-evidence contract before complete unary renderer expansion.
