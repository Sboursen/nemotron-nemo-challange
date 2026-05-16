# Phase 07: Final CoT Boundary And Cleanup

## Goal

Preserve the final CoT boundary, remove packet-era assumptions from active code paths, and align tests and docs with the new evidence-registry architecture before the dedicated compaction phase lands.

## Scope

1. Rewrite or add targeted tests first.
2. Ensure final CoT rendering stays independent from packet-oriented evidence presentation.
3. Remove obsolete observation schema assumptions, renderer helpers, and duplicated evidence formatting paths.
4. Align docs and runtime examples with the new contracts.

## File Targets

1. `cot_renderer.py`
2. `renderer.py`
3. `llm_renderer.py`
4. `prompts/`
5. `README.md`
6. `docs/`
7. `tests/test_cot_renderer.py`
8. any now-obsolete packet or validator tests

## Cleanup Direction

At the end of this phase:

1. final CoT should consume validated semantic outputs only,
2. no final CoT path should depend on packet tables, packet headings, packet metadata, or packet-only evidence layouts,
3. old observation string-field assumptions should be gone from active code,
4. duplicated evidence-formatting code that existed only to support the old packets should be removed.

## Implementation Tasks

1. Add tests first that prove final CoT rendering does not depend on packet presentation details.
2. Remove or simplify packet-era helpers that are no longer needed after the evidence-registry cutover.
3. Update runtime docs so they describe the structured evidence registry, candidate visible-operand invariant, and packet/final-CoT boundary accurately.
4. Keep stored artifacts under `.tmp` aligned with the new architecture.

## Tests To Add Or Rewrite

1. Final CoT rendering remains stable after the packet contract changes.
2. Final CoT does not depend on observation or candidate packet headers or packet-only metadata.
3. Runtime docs and prompt docs reflect the new architecture and invariants.

## Exit Criteria

1. Final CoT remains decoupled from prompt packet presentation.
2. Old observation schema assumptions are removed from active code.
3. Packet renderers are purely packet-facing and do not act as hidden evidence extractors.
4. Docs and tests reflect the shared-data-layer, separate-presentation-layer architecture.

## Recommended Narrow Test Commands

```sh
uv run --frozen python -m pytest procedural_reasoner/tests/test_cot_renderer.py procedural_reasoner/tests/test_renderer.py procedural_reasoner/tests/test_generator_v2.py
```
