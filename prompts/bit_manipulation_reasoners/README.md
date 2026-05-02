# Bit Manipulation Reasoners

## Active Runtime

The live solver now runs through the project-local Pi extension at `references/tonghuikang/.pi/extensions/nemotron-bit-reasoner/`.

Runtime contract:
- Model target: `ollama/nemotron-3-nano:30b-cloud`
- Read allowlist: `problem_prompt.md`, `v7_vocabulary.md`
- Blocked hint file: `v7_formula.md`
- Visible output: exactly one `<reasoning>...</reasoning>` block followed by one final `\boxed{...}`
- Model-facing tooling: built-in `read` plus custom `bit_ops`

The old OpenCode assets under `references/tonghuikang/.opencode/` remain reference-only. They are no longer the active runtime.

## DSL Expectations

The reasoning trace is a compact Python-like DSL, not conversational prose.

Required characteristics:
- All concrete bitstrings come from `bit_ops`
- Every validation pass checks all 8 examples
- Reasoning stays inside `<reasoning>` rather than `<thinking>`
- `\boxed{...}` appears once and only once, after `</reasoning>`
- `v7_vocabulary.md` is an operator vocabulary, not a hidden formula oracle

## Important Files

- Active extension: `references/tonghuikang/.pi/extensions/nemotron-bit-reasoner/index.ts`
- Active runner: `references/tonghuikang/scripts/run_all.sh`
- Prompt notes: `references/tonghuikang/prompts/bit_manipulation_reasoners/prompt_strategy/`
- Example library: `references/tonghuikang/prompts/bit_manipulation_reasoners/examples/`

## Example Inputs

Each example directory still contains the same problem artifacts:
- `problem_prompt.md`
- `v7_vocabulary.md`
- `v7_formula.md` for offline reference only
- `gold_answer.md`
- `cot.md` / `cot_v*.md` traces

## Batch Usage

Run from `references/tonghuikang/`:

```bash
bash scripts/run_all.sh
bash scripts/run_all.sh 5
```

The runner invokes Pi in JSON mode, extracts the assistant text into `cot_v*.md`, and reports the final boxed answer plus `bit_ops` call count.
