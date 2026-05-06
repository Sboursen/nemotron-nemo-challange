# Ollama Procedural

`ollama_procedural` generates procedural bit-manipulation CoT traces and writes them back into problem JSONL rows as `procedural_cot`.

## Run

Run it as a module from `references/tonghuikang`:

```sh
uv run --frozen python -m ollama_procedural.generator
```

This reads:

- `references/tonghuikang/reasoning/bit_manipulation/problems.jsonl`

and writes a timestamped run directory under:

- `references/tonghuikang/.tmp/ollama-procedural/<timestamp>/`

Each run produces:

- `problems_with_cot_smoke.jsonl`: output rows with `procedural_cot`
- `process.log`: redirected stdout/stderr for the run

## Requirements

- Run from the `references/tonghuikang` project environment.
- An Ollama-accessible model must be available for the selected `--model`.
- The generator currently defaults to `gemma4:31b-cloud`.

## Flags

- `--limit INT`
  - Default: `2`
  - Used only when `--id` is not provided.
  - After filtering to `v7_correct` and supported problems, only the first `limit` rows are processed.

- `--model STRING`
  - Default: `gemma4:31b-cloud`
  - Model name passed to `ollama.Client().chat(...)` for each reasoning step.

- `--id STRING`
  - Runs one specific problem ID from the dataset.
  - When present, it bypasses the normal filtered-sample flow.
  - If the ID is missing, the run logs `Problem ID <id> not found in dataset.` and exits.
  - If the problem exists but is not `v7_correct` or uses unsupported operators, the run logs a warning and still attempts generation for that problem.

## Examples

Run the default small smoke pass:

```sh
uv run --frozen python -m ollama_procedural.generator
```

Run more filtered problems:

```sh
uv run --frozen python -m ollama_procedural.generator --limit 10
```

Run a specific model:

```sh
uv run --frozen python -m ollama_procedural.generator --model gemma4:31b-cloud
```

Run one exact problem ID:

```sh
uv run --frozen python -m ollama_procedural.generator --id 01248b76
```

Run one exact problem ID with a chosen model:

```sh
uv run --frozen python -m ollama_procedural.generator --id 01248b76 --model gemma4:31b-cloud
```
