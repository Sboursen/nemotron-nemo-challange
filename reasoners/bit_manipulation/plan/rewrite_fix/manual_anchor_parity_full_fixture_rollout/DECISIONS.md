# Decisions

## D1: Manual Anchors Are Frozen Read-Only Inputs

Files under `reasoners/bit_manipulation/plan/manual_cot/` must not be modified. They are behavioral anchors for parity tests, comparator rules, evidence boundaries, formula replay shape, and caveat/status semantics.

## D2: Semantic Parity Beats Exact Snapshot Matching

Tests should assert manual-anchor semantics, required snippets, table families, expression expansion, calculation substitution, caveat classes, and forbidden overclaims. Avoid brittle full-prose golden snapshots unless a small exact snippet is the behavior under test.

## D3: Public Renderer Parity Must Preserve Determinism

All fixes target procedural/deterministic compact natural CoT. Do not introduce LLM rewrite dependencies for passing anchors or canonical fixtures.

## D4: Full Fixture Coverage Is A First-Class Goal

The plan does not stop at manual parity. The final gate requires `1602/1602` canonical fixtures to render validated public outputs with no `None` cases.

## D5: Unsupported Families Are Fixed Through Public DTO And Renderer Support

The 23 `None` fixtures should be classified by public DTO/rendering gaps and fixed as public proof support, not by private debug output or old report fallbacks.

## D6: Old Report/Debug Behavior Remains Forbidden

No phase may reintroduce old headings, audit labels, raw evidence ids, candidate ids in rendered text, `Target_Explaining_Bundle`, `## Column plan`, `## Target evaluation`, or debug-style public reports.

## D7: Formula Replay Requires Source-Value Substitution

Composite formula replay rows should show calculations using substituted source values available in the query row while preserving duplicate rows and original replay order.

## D8: Symbolic Table Facts Are Comparator Oracles

Phase 01 and Phase 05 should compare renderer output against symbolic-anchor semantics, not frozen natural prose snapshots. When a frozen natural prose sentence conflicts with its own preserved evidence table, the table-derived symbolic record is authoritative. `567e3da4` therefore uses `5/9` for the top-bit inversion evidence while preserving the natural-anchor inconsistency as an audit note.

## D9: Derived-Column Checks Are Materialization Proofs

Derived-column evidence such as `e98106b7` Step 1 is valid only as proof of a materialized `Col_N`, not as direct support-row `OUT` evidence. Comparator rules must require a later composition or root validation connection back to `OUT` before accepting final-output parity.

## D10: Selected-Slice Evidence Must Not Overclaim Full Width

`fa3cd146` selected-position composition tables prove only the listed bit positions for intermediate operations. Full-output claims are valid only at explicit root validation or final materialization. Comparator and renderer wording must preserve this distinction.

## D11: Canonical Caveat Flag Spelling

Use `intermediate_column_not_required_to_match_output`. The older spelling `intermediate_Col_not_required_to_match_OUT` is non-canonical and should not be introduced in new anchors, tests, or comparator expectations.

## D12: Current 23 Non-Rendering Fixtures Fail Input Acceptance

The current 23 canonical `None` cases are rows with `validated_correct=false` that fail `build_bit_manipulation_proof_dto` at the input acceptance gate before rewrite-input or compact-renderer support. Phase 06 should start from the recorded inventory rather than rediscovering the ids, then decide whether each case belongs in solver support, fixture acceptance policy, or exclusion from the `1602/1602` target.
