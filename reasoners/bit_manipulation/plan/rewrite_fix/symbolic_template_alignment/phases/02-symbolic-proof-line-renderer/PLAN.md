# Phase 02 - Symbolic Proof-Line Renderer

Status: ready-for-agent

## Goal

Replace prose-only evidence annotations with symbolic proof-key lines that follow `SYMBOLIC_COT_LANGUAGE.md`.

## Scope

- Emit public symbolic proof lines from generalized renderer state.
- Cover allowed keys: `visible`, `sources`, `policy`, `evidence`, `source`, `target`, `check`, `read_rule`, `infer`, `caveat_flags`, `decision`, `materialize`, `validate`, `replay`.
- Keep output public: no problem ids, hidden query-row `OUT`, gold answers, private formula DAG ids, raw evidence ids, candidate ids, or debug/report/provenance labels.
- Prefer generalized evidence/table data and expression/source refs; do not branch by fixture id.

## Non-Goals

- Do not complete all table-row parity in this phase.
- Do not copy frozen anchor files into generated output.
- Do not edit manual anchors.

## Acceptance

- Focused tests show generated output contains symbolic proof keys in the expected places.
- Strict comparator failure count/classes improve from Phase 01 by reducing missing `proof_keys` / `proof_lines` discrepancies.
- Existing public-output validation remains green where applicable.
