# Phase 11: Response Artifacts And Provider Investigation

## Goal

Normalize saved LLM response artifacts so every phase persists one canonical parsed JSON surface for normal debugging plus enough provider metadata to investigate prompt or validator failures without reopening the live endpoint.

## Why This Phase Exists

Phase 10 hardened contracts, but the runtime still made investigation harder than necessary:

1. step-phase response artifacts were saved as `*.txt` even when the response had already parsed as JSON,
2. rewrite response artifacts were also named as JSON while still storing raw text,
3. provider metadata such as `model`, `usage`, `finish_reason`, and explicit extra message fields were discarded from on-disk artifacts,
4. prompt and validator disagreement cases were harder to inspect because the saved artifact surface mixed parsing state with raw transport text.

The response artifact layer should now make these cases obvious:

1. parse succeeded and semantic validation succeeded,
2. parse succeeded but semantic validation failed,
3. JSON parsing itself failed,
4. the provider returned extra non-content message fields worth preserving for investigation.

## Locked Decisions

1. Canonical parsed phase outputs are saved as `*_response.json`.
2. Raw fallback text is saved only when JSON parsing fails, using `*_response_raw.txt`.
3. Provider metadata is saved separately as `*_response_meta.json`.
4. The canonical JSON artifact should be written whenever parsing succeeds, even if later semantic validation rejects the payload.
5. The runtime should preserve only explicit provider-returned non-content extras. It should not ask the model for additional hidden chain-of-thought.
6. The same artifact policy applies to observation, candidate, deduction, and rewrite responses.

## Required Artifact Surface

For each step phase:

1. `observation_response.json`, `candidate_response.json`, `deduction_response.json`
   - Write when JSON parsing succeeds.
   - These are the canonical investigation artifacts.
2. `observation_response_raw.txt`, `candidate_response_raw.txt`, `deduction_response_raw.txt`
   - Write only when JSON parsing fails.
3. `observation_response_meta.json`, `candidate_response_meta.json`, `deduction_response_meta.json`
   - Always prefer a small structured metadata artifact over a transport dump.
   - Preserve fields such as `id`, `object`, `created`, `model`, `usage`, `finish_reason`, and any explicit provider-returned non-content message extras.

For the rewrite stage:

1. `rewrite_response.json`
2. `rewrite_response_raw.txt`
3. `rewrite_response_meta.json`

Use the same rules as the step phases.

## Runtime Rules

1. Parsing success and semantic validity are different states. Do not collapse them.
2. If a validator returns parsed JSON plus a semantic error, keep the parsed payload as the canonical `*.json` artifact.
3. If parsing fails, do not fabricate JSON from raw text. Save only the raw fallback text plus metadata.
4. Provider metadata should be stored outside `semantic_state.json` so semantic state remains focused on solver and validated phase data.
5. Prompt packets and prompt templates remain separate artifacts. This phase does not move prompt text into response metadata.

## Scope

1. Update runtime artifact writing.
2. Preserve provider metadata needed for investigation.
3. Update runtime docs and targeted tests.
4. Do not broaden the LLM request to ask for extra reasoning text.
5. Do not weaken validators just to make artifact writing easier.

## File Targets

1. `generator_v2.py`
2. `README.md`
3. `tests/test_generator_v2.py`
4. `tests/test_runtime_docs.py`

## File-By-File Checklist

### `generator_v2.py`

1. Preserve parsed JSON separately from raw text so parsed-but-invalid payloads still write canonical `*.json` artifacts.
2. Save provider response metadata separately from phase semantic state.
3. Change step artifact paths from `*_response.txt` to `*_response.json` plus `*_response_raw.txt` fallback.
4. Apply the same canonical/fallback split to the rewrite response artifact.

### `README.md`

1. Document canonical parsed response artifacts.
2. Document raw-text fallback artifacts.
3. Document provider metadata artifacts.

### `tests/test_generator_v2.py`

1. Assert canonical parsed response artifacts exist on the happy path.
2. Assert raw fallback text appears only when a response is unparsed.
3. Assert provider metadata artifacts preserve explicit non-content message extras.

### `tests/test_runtime_docs.py`

1. Update the runtime-doc contract assertions to match the new artifact names.

## Exit Criteria

1. Parsed phase responses are no longer saved under misleading `*.txt` names.
2. Raw fallback text is written only when parsing fails.
3. Provider metadata is preserved in separate `*_response_meta.json` artifacts.
4. Semantic-state artifacts stay free of transport-envelope noise.
5. Runtime docs and targeted tests match the new artifact contract.
