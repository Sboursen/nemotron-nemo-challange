# Procedural Reasoner

`procedural_reasoner` generates procedural bit-manipulation CoT traces and writes successful results back into problem JSONL rows as `procedural_cot`.

## Status

The active runtime still uses the current prompt and validator contracts under `prompts/` and `generator_v2.py`.

The next contract is documented separately in:

- `plan/evidence_registry_refactor/README.md`
- `plan/evidence_registry_refactor/phase-03-observation-phase-contract-and-packets.md`
- `plan/evidence_registry_refactor/phase-04-candidate-phase-contract-and-packets.md`
- `plan/evidence_registry_refactor/phase-05-observation-informed-eligibility-and-deduction.md`

That refactor plan locks these upcoming behavior changes:

- observation output moves from prose buckets to structured `pattern_claims` and `operation_hypotheses`
- every observation hypothesis gets a `hypothesis_id`
- example fields are standardized as `matched_examples` and `excluded_examples`
- candidate-phase LLM input stays solver-choice-blind and does not receive formula-membership or eligibility metadata
- candidate-phase output drops `support` and instead requires refs plus concrete examples
- deduction-phase input uses one `candidates` array and may add legality metadata such as `eligible` and `eligibility_id`
- deduction must not treat eligibility metadata as evidence

Until the implementation cutover lands, treat the runtime prompt files as the live source of truth and the refactor-plan docs as the source of truth for the next contract.

## Run

Run the active generator from `references/tonghuikang`.

Always launch generator runs with `nohup` so they survive terminal interruption, and always write stdout/stderr to a log file under `procedural_reasoner/.tmp/logs/`:

```sh
mkdir -p procedural_reasoner/.tmp/logs
nohup uv run --frozen python -m procedural_reasoner.generator_v2 \
  > procedural_reasoner/.tmp/logs/generator_v2.log 2>&1 &
```

The generator reads:

- `investigations/bit_manipulation/problems.jsonl`

and writes a timestamped run directory under:

- `procedural_reasoner/.tmp/procedural-reasoner-v2/<timestamp>/`

## Output Artifacts

Each run currently produces:

- `problems_with_cot.jsonl`: mixed per-problem output rows; successful rows include `procedural_cot`, failed rows include `id` and `error`
- `run_summary.jsonl`: one summary record per problem with success or failure status
- `<problem_id>/cot.md`: rendered final CoT when the problem succeeds
- `<problem_id>/result.json`: per-problem metadata, formula, and status
- `<problem_id>/error.json`: per-problem failure record when generation fails
- `<problem_id>/grounded_problem_summary.json`: deterministic grounded summary aggregated across all narrated steps
- `<problem_id>/rewrite_prompt.md`: user-only grounded rewrite prompt when the rewrite stage runs
- `<problem_id>/rewrite_response.json`: canonical parsed grounded rewrite response when JSON parsing succeeds
- `<problem_id>/rewrite_response_raw.txt`: fallback raw grounded rewrite text only when JSON parsing fails
- `<problem_id>/rewrite_response_meta.json`: provider response metadata and any explicit non-content message extras returned by the endpoint
- `<problem_id>/rewrite_record.json`: validated rewrite record when available
- `<problem_id>/step_XX_Step_Y/semantic_state.json`: semantic step state snapshot
- `<problem_id>/step_XX_Step_Y/grounded_step_summary.json`: deterministic grounded summary for that reasoning step
- `<problem_id>/step_XX_Step_Y/*_prompt.md`: raw prompts for observation, candidate, and deduction calls when that step uses the LLM
- `<problem_id>/step_XX_Step_Y/observation_response.json`, `candidate_response.json`, `deduction_response.json`: canonical parsed phase responses when JSON parsing succeeds
- `<problem_id>/step_XX_Step_Y/observation_response_raw.txt`, `candidate_response_raw.txt`, `deduction_response_raw.txt`: fallback raw phase text only when JSON parsing fails
- `<problem_id>/step_XX_Step_Y/observation_response_meta.json`, `candidate_response_meta.json`, `deduction_response_meta.json`: provider response metadata and any explicit non-content message extras returned by the endpoint

The runtime uses 3 LLM calls for each narrated reasoning step that needs reasoning:

- observation
- candidate evaluation
- deduction

After all narrated reasoning steps are complete, the runtime optionally runs 1 user-only rewrite call over the grounded problem summary.

The rewrite call is sent without the shared system prompt.
Later final calculation-only steps skip LLM reasoning unless the whole formula has exactly one step.

Candidate labels stay bare, such as `NOT_SHL_7`, while deduction materializes the exact visible candidate ids such as `Step_1_Cand_1`.
Final CoT headings, visible-trace tables, target calculation, materialized columns, and fallback prose are deterministic. The optional rewrite stage only rewrites already-grounded step narratives and formula-assembly prose.

Current runtime note:

- the live observation, candidate, deduction, grounded-summary, and rewrite contracts are defined by the runtime modules under `procedural_reasoner/`
- plan and migration notes live under `plan/evidence_registry_multi_materialization_refactor/`

If you only want successful CoT rows downstream, filter `problems_with_cot.jsonl` to rows that contain `procedural_cot`.

## Requirements

- Run from the `references/tonghuikang` project environment.
- An OpenAI-compatible chat-completions endpoint must be available for the selected `--model` and `--base-url`.
- Ollama remains the default local endpoint through the default `--base-url` and API key settings, but it is not the only supported provider.
- The generator currently defaults to model `gemma4:31b-cloud`.
- The default base URL is `http://localhost:11434/v1`.
- The default LLM request timeout is `900` seconds.
- Long-running generator runs should always be started with `nohup` and a log file redirect.

## Flags

- `--limit INT`
  - Default: `2`
  - Used only when `--id` is not provided.
  - Processes the first `limit` rows after dataset loading.

- `--model STRING`
  - Default: `gemma4:31b-cloud`
  - Model name sent to the configured LLM endpoint.

- `--id STRING`
  - Runs one specific problem ID from the dataset.
  - If the ID is missing, the run prints `Problem ID <id> not found.` and exits.

- `--base-url STRING`
  - Default: `http://localhost:11434/v1`
  - Base URL for the OpenAI-compatible LLM endpoint.

## Examples

Run the default small pass:

```sh
mkdir -p procedural_reasoner/.tmp/logs
nohup uv run --frozen python -m procedural_reasoner.generator_v2 \
  > procedural_reasoner/.tmp/logs/generator_v2_default.log 2>&1 &
```

Run more problems:

```sh
mkdir -p procedural_reasoner/.tmp/logs
nohup uv run --frozen python -m procedural_reasoner.generator_v2 --limit 10 \
  > procedural_reasoner/.tmp/logs/generator_v2_limit10.log 2>&1 &
```

Run a specific model:

```sh
mkdir -p procedural_reasoner/.tmp/logs
nohup uv run --frozen python -m procedural_reasoner.generator_v2 --model gemma4:31b-cloud \
  > procedural_reasoner/.tmp/logs/generator_v2_model.log 2>&1 &
```

Run one exact problem ID:

```sh
mkdir -p procedural_reasoner/.tmp/logs
nohup uv run --frozen python -m procedural_reasoner.generator_v2 --id 01248b76 \
  > procedural_reasoner/.tmp/logs/generator_v2_01248b76.log 2>&1 &
```

Run one exact problem ID against a custom endpoint:

```sh
mkdir -p procedural_reasoner/.tmp/logs
nohup uv run --frozen python -m procedural_reasoner.generator_v2 \
  --id 01248b76 --base-url http://localhost:11434/v1 \
  > procedural_reasoner/.tmp/logs/generator_v2_01248b76_custom_endpoint.log 2>&1 &
```
