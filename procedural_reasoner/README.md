# Procedural Reasoner

`procedural_reasoner` generates procedural bit-manipulation CoT traces and writes successful results back into problem JSONL rows as `procedural_cot`.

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
- `<problem_id>/step_XX_Step_Y/semantic_state.json`: semantic step state snapshot
- `<problem_id>/step_XX_Step_Y/*_prompt.md`: raw prompts for observation, candidate, deduction, and compaction calls when that step uses the LLM
- `<problem_id>/step_XX_Step_Y/*_response.*`: raw LLM outputs for those calls
- `<problem_id>/step_XX_Step_Y/compaction_record.json`: validated compacted section record when available

The runtime uses 4 LLM calls for each narrated reasoning step that needs reasoning:

- observation
- candidate evaluation
- deduction
- compaction

The compaction call is sent without the shared system prompt.
Later final calculation-only steps skip LLM reasoning unless the whole formula has exactly one step.

Candidate labels stay bare, such as `NOT_SHL_7`, while `chosen` values use the exact visible expression such as `NOT_SHL_7(IN)`.
Final CoT headings and tables are deterministic, while the per-step prose under `#### Observations`, `#### Candidates`, and `#### Deduction` comes from validated compaction output.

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
