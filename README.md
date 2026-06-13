# NVIDIA Progress Prize submission

This is the Github repository to the Progress Prize winning submission for NVIDIA Nemotron Model Reasoning Challenge.

The full writeup is available on [Kaggle](https://www.kaggle.com/competitions/nvidia-nemotron-model-reasoning-challenge/discussion/689915).

## Tabs on nemotron.huikang.dev

- **[Synthetic](https://nemotron.huikang.dev/synthetic.html)** — Interactive grid of synthetic problem examples grouped by category (cryptarithm, equation, bit manipulation, cipher, gravity, unit conversion, numeral), color-coded by status (rule found, hypothesis formed, rule unknown). Click a problem to see its prompt, parsed transformations, answer, reasoning, and investigation notes.
- **[Corpus](https://nemotron.huikang.dev/corpus.html)** — Searchable, sortable table of training corpus entries with masked/unmasked token counts per problem and category. Open a row to view the token-level trace with masking highlighted.
- **[Training](https://nemotron.huikang.dev/training.html)** — Per-problem table of training logprob data across epochs, showing loss improvements and minimum logprob values. Select an epoch to see token-level logprob changes.
- **[Metrics](https://nemotron.huikang.dev/metrics.html)** — Multi-run comparison table with line charts for loss per token, min logprob, gradient norms, learning rate, and step timing. Cmd+click legend entries to filter categories.


Running the webpage locally

```sh
./serve.sh
```

Serves the static site at `http://localhost:33304/`.


## Executing training


```
uv run python3 reasoning.py
uv run python3 augmentation.py
uv run python3 corpus.py
uv run python3 train_sft.py
uv run modal run upload_adapter.py
```

## Pipeline architecture

The repository is organized as a staged data-generation and training pipeline:

```text
problem data and investigation artifacts
        -> reasoning.py
        -> reasoning/<problem_id>.txt
        -> corpus.py
        -> corpus.jsonl and corpus/<problem_id>/synthetic.jsonl
        -> train_sft.py
        -> upload_adapter.py
```

`reasoning.py` is the generator coordinator. It loads problems, dispatches each
problem to the category-specific generator registered in `GENERATORS`, validates
that the generated boxed answer matches the official answer, and writes accepted
reasoning traces to `reasoning/<problem_id>.txt`.

`corpus.py` is intentionally a pure consumer of existing reasoning files. It does
not call category reasoners or investigators. It reads `reasoning/<problem_id>.txt`,
wraps the prompt/completion, tokenizes the examples, and writes the SFT corpus.

This separation is important: refresh reasoning files first, then rebuild the
corpus. If a reasoning file is stale, `corpus.py` will consume the stale text.

## Bit-manipulation reasoning integration

The bit-manipulation reasoner is investigation-backed. The private formula search
lives in the investigation stage; the public reasoner renders a proof for accepted
investigation results.

The intended flow is:

```text
investigators/bit_manipulation/evaluator.py
        -> investigations/bit_manipulation/problems.jsonl
        -> reasoners/bit_manipulation/input.py
        -> reasoners/bit_manipulation/solver.py
        -> reasoning.py
        -> reasoning/<problem_id>.txt
        -> corpus.py
```

`reasoning.py` passes a normal `Problem` object to the bit-manipulation generator,
but the bit reasoner uses the problem id to load the corresponding accepted row
from `investigations/bit_manipulation/problems.jsonl`. That row supplies the
validated formula and replay metadata used to build the public symbolic proof.

The public entry point is registered as:

```python
GENERATORS["bit_manipulation"] = reasoning_bit_manipulation
```

Use the category-scoped refresh when updating only bit-manipulation reasoning:

```sh
uv run --frozen python reasoning.py --category bit_manipulation
```

This processes only bit-manipulation problems, preserves unrelated reasoning
files, writes a file only when the generated boxed answer validates, and removes a
stale selected-category reasoning file if generation fails or the answer is wrong.

The full unscoped command keeps the historical behavior and recreates the whole
`reasoning/` directory:

```sh
uv run --frozen python reasoning.py
```

### Integration contract

- The investigator is the private formula finder.
- The bit reasoner is the public symbolic proof renderer for accepted formulas.
- `reasoning.py` is the batch generation coordinator.
- `corpus.py` packages generated reasoning into SFT data only.

Do not move investigation or reasoner calls into `corpus.py`. If bit formulas need
to be refreshed, regenerate the investigation artifact first, then refresh bit
reasoning, then rebuild the corpus.

Recommended sequence for bit-manipulation updates:

```sh
# Refresh or verify the investigation artifact when formulas may be stale.
uv run --frozen python investigators/bit_manipulation/evaluator.py

# Refresh only bit-manipulation public reasoning traces.
uv run --frozen python reasoning.py --category bit_manipulation

# Rebuild SFT corpus from the refreshed reasoning files.
uv run --frozen python corpus.py
```

Main operational risks:

- `investigations/bit_manipulation/problems.jsonl` can become stale relative to
  the problem data.
- missing or invalid accepted investigation rows make the bit reasoner return
  `None`, so no fresh reasoning file is written for that problem.
- pre-existing `reasoning/*.txt` files may contain older reasoning text until the
  category-scoped refresh is run.
- `corpus.py` trusts whatever is already present in `reasoning/*.txt`.

## Procedural Reasoner

Run the procedural trace generator via the package entrypoint:

```sh
uv run --frozen python -m procedural_reasoner.generator_v2
```

## Procedural CoT Reasoner

Run validated bit-manipulation investigation rows through the package-native procedural CoT runtime:

```sh
uv run --frozen python -m procedural_cot_reasoner.runtime.cli --id 01e395d0 --rewrite-model nemotron-3-nano:30b-cloud --rewrite-timeout-seconds 900 --no-rewrite-think
```
