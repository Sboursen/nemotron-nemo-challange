# Phase 4: LLM, Validation, Generator

## Goal

Connect the procedural packet generator to a provider-agnostic narration path, validate the response structure, and cut the main generator over to the new architecture.

## Scope

- Add `llm_client.py`.
- Rewrite `prompts.py`.
- Add `validator.py`.
- Rewrite `generator.py`.

## Must Be True Before Coding

- LLM client, prompt, validator, and generator tests must be written first.
- Structural validation must be enforced before the new generator is accepted.

## Test-First Sequence

1. Add `tests/test_llm_client.py`.
2. Rewrite `tests/test_prompts.py`.
3. Add `tests/test_validator.py`.
4. Rewrite `tests/test_generator.py` or replace `test_generate_cot.py`.
5. Run the targeted tests first and confirm failure:

```sh
uv run --frozen pytest references/tonghuikang/ollama_procedural/tests/test_llm_client.py references/tonghuikang/ollama_procedural/tests/test_prompts.py references/tonghuikang/ollama_procedural/tests/test_validator.py references/tonghuikang/ollama_procedural/tests/test_generator.py
```

## Required Test Coverage

### LLM Client

- OpenAI-compatible Chat Completions request shape.
- Config handling for:
  - `base_url`
  - `api_key`
  - `model`
  - timeout
  - optional provider name
- Normalized response extraction.
- No runtime dependence on `ollama.Client()`.

### Prompts

- Prompt frames Gemma as narrator, not search agent.
- Prompt includes:
  - explicit selected winner
  - current state table
  - winner table
  - alternative positive table
  - negative table
  - structured machine summary
  - hidden JSON contract
- No citation IDs appear in visible CoT requirements.

### Validator

- Exactly four top-level blocks required:
  - `<observations>`
  - `<candidates>`
  - `<deduction>`
  - `<alignment_json>`
- Reject extra text.
- Parse hidden JSON.
- Validate winner candidate ID, mentioned candidate IDs, evidence IDs, and rationale tags.
- Do not attempt full semantic NLP fact checking.

### Generator

- End-to-end success path on mocked LLM output.
- Invalid response terminates only the current problem.
- Failed step keeps deterministic tables but no prose.
- Batch mode continues after failure.
- Output row includes failure metadata when needed.

## Implementation Tasks

1. Build the minimal provider-agnostic client.
2. Rewrite prompt construction around narration packets.
3. Implement structural validator.
4. Rewrite generator orchestration to:
   - load investigation rows
   - build procedural packets
   - call provider-agnostic LLM client
   - validate response
   - write full or partial artifacts
5. Remove direct runtime use of the old Ollama-specific path.

## Exit Criteria

- New generator no longer depends on reasoning dataset rows or `v7_steps`.
- LLM path is provider-agnostic.
- Invalid responses stop only the current problem and log useful metadata.
- End-to-end tests are green.

## Explicit Deferrals

- No prompt-optimization tuning yet.
- No retry policy unless reintroduced deliberately later.
