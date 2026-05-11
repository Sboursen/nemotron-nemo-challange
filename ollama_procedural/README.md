# Ollama Procedural

`ollama_procedural` generates procedural bit-manipulation CoT traces and writes them back into problem JSONL rows as `procedural_cot`.

## Run

Run the active generator from `references/tonghuikang`.

Always launch generator runs with `nohup` so they survive terminal interruption, and always write stdout/stderr to a log file under `ollama_procedural/.tmp/logs/`:

```sh
mkdir -p ollama_procedural/.tmp/logs
nohup uv run --frozen python -m ollama_procedural.generator_v2 \
  > ollama_procedural/.tmp/logs/generator_v2.log 2>&1 &
```

The generator reads:

- `investigations/bit_manipulation/problems.jsonl`

and writes a timestamped run directory under:

- `ollama_procedural/.tmp/ollama-procedural-v2/<timestamp>/`

## Output Artifacts

Each run currently produces:

- `problems_with_cot.jsonl`: output rows with `procedural_cot`
- `all_llm_responses.jsonl`: run-level LLM responses for each problem
- `cot_<problem_id>.md`: rendered CoT for one problem
- `phase_responses_<problem_id>.md`: per-step observation, candidate, deduction, and compacted responses

## Requirements

- Run from the `references/tonghuikang` project environment.
- An Ollama-compatible endpoint must be available for the selected `--model` and `--base-url`.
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
mkdir -p ollama_procedural/.tmp/logs
nohup uv run --frozen python -m ollama_procedural.generator_v2 \
  > ollama_procedural/.tmp/logs/generator_v2_default.log 2>&1 &
```

Run more problems:

```sh
mkdir -p ollama_procedural/.tmp/logs
nohup uv run --frozen python -m ollama_procedural.generator_v2 --limit 10 \
  > ollama_procedural/.tmp/logs/generator_v2_limit10.log 2>&1 &
```

Run a specific model:

```sh
mkdir -p ollama_procedural/.tmp/logs
nohup uv run --frozen python -m ollama_procedural.generator_v2 --model gemma4:31b-cloud \
  > ollama_procedural/.tmp/logs/generator_v2_model.log 2>&1 &
```

Run one exact problem ID:

```sh
mkdir -p ollama_procedural/.tmp/logs
nohup uv run --frozen python -m ollama_procedural.generator_v2 --id 01248b76 \
  > ollama_procedural/.tmp/logs/generator_v2_01248b76.log 2>&1 &
```

Run one exact problem ID against a custom endpoint:

```sh
mkdir -p ollama_procedural/.tmp/logs
nohup uv run --frozen python -m ollama_procedural.generator_v2 \
  --id 01248b76 --base-url http://localhost:11434/v1 \
  > ollama_procedural/.tmp/logs/generator_v2_01248b76_custom_endpoint.log 2>&1 &
```
