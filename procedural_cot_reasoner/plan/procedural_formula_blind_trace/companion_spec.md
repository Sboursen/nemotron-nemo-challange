# Procedural Formula-Blind Trace Companion Spec

## Purpose

This document freezes the standalone public and publicly observable contract for the new solver under `procedural_cot_reasoner/`.

This spec is intentionally versionless.

Use `architecture.md` for internal architecture, ownership boundaries, private heuristics, and BDD-style implementation guidance.

Use `research.md` for architectural rationale, design history, and reuse notes.

Use this file as the normative source of truth for:

1. the standalone public observation schema,
2. the standalone public candidate schema,
3. the standalone public deduction schema,
4. the active v1 public step rule set,
5. cross-schema public invariants and namespace rules.

This file intentionally does not freeze private scoring models, private fit classes, private compact-analysis DTOs, or other internal heuristics unless they must surface through public output behavior.

## Naming And ID Conventions

Frozen public ids:

- steps: `Step_n`
- claims: `C*`
- hypotheses: `H*`
- seeds: `S*`
- candidates: `Step_n_Cand_m`
- deduction decisions: `D*`
- materialization groups: `G*`
- public observation evidence refs: `P*`, `R*`
- candidate-local refs: `CP*`, `CR*`

Public observation evidence must stay in the `P*` / `R*` namespace.

There is no public `CE*` namespace.

## Public Output Containers

`ObservationOutput` is only contract-complete when it carries the emitted public evidence payloads directly:

- `detector_records`
- `relation_records`
- `pattern_claims`
- `operation_hypotheses`
- `candidate_seeds`

`CandidateOutput` is only contract-complete when it carries any retained candidate-local payloads directly:

- `candidate_pattern_records`
- `candidate_relation_records`
- `candidates`

`GroundedProblemSummary` may carry the optional `original_prompt`, but rewrite must still depend only on grounded public content.

## Frozen V1 Step Rule Set

This section defines the active public v1 step rule set.

`architecture.md` defines the internal `StepRuleSet` owner that enforces it.

Active public v1 rule set:

1. `Step_1` is unary-only.
2. `Step_2+` is composition-only.
3. Unary search never reopens after `Step_1`.
4. `Step_2+` must not generate unary wrappers over composite expressions.

Frozen `Step_1` unary vocabulary:

- `SHL_k`
- `SHR_k`
- `ROTL_k`
- `NOT`
- fused negated unary forms such as `NOT_SHL_k`, `NOT_SHR_k`, `NOT_ROTL_k`

Normalization rule:

- `ROTR_k` is not a primary public family; normalize via `ROTL_{8-k}` when needed.

Frozen `Step_2+` composition vocabulary:

- `XOR`
- `AND`
- `OR`
- `MAJ`
- `CHOICE`

Canonicalization rule:

- preserve operand order for `CHOICE`
- canonicalize operand order for `XOR`, `AND`, `OR`, and `MAJ`

Forbidden `Step_2+` growth patterns:

- `NOT(AND(...))`
- `SHL_k(CHOICE(...))`
- any other unary wrapper applied to a composite expression

## Shared Row Example Shapes

The public contract reuses the following example-object shapes.

### Observation Matched Example

```jsonc
{
  "row_id": "Row_0",
  "source_values": {
    "IN": "00101100",
    "Col_1": "01011000"
  },
  "target_value": "01011000",
  "observed_bits": "bits 0-6 preserve order with wraparound",
  "note": "human-readable local mechanism"
}
```

### Observation Excluded Example

```jsonc
{
  "row_id": "Row_3",
  "source_values": {
    "IN": "11100010",
    "Col_1": "11000101"
  },
  "target_value": "11000100",
  "observed_bits": "high bit disagrees",
  "note": "why the public claim does not fully hold"
}
```

### Candidate Matched Example

```jsonc
{
  "row_id": "Row_0",
  "candidate_value": "01011000",
  "target_value": "01011000",
  "why_it_matches": "exact candidate output equals OUT"
}
```

### Candidate Excluded Example

```jsonc
{
  "row_id": "Row_3",
  "candidate_value": "11000101",
  "target_value": "11000100",
  "why_it_fails": "candidate differs in the lowest bit"
}
```

### Example Selection Policy

The public contract deliberately separates row coverage from illustrative witnesses.

These are observable v1 defaults. The exact private ranking machinery that selects those witnesses lives in `architecture.md`.

- `supported_rows` and `excluded_rows` carry the full row-set summary.
- `matched_examples` and `excluded_examples` carry only a small deterministic witness set.

Why examples are selective rather than exhaustive:

- full example dumps become repetitive and inflate prompt / artifact size,
- the row sets already preserve complete coverage information,
- the public CoT needs the clearest witnesses, not every redundant row,
- later rewrite quality is better when example lists stay short and high-signal.

Frozen example-count guidance:

- observation `matched_examples`: usually up to 3
- observation `excluded_examples`: usually up to 2
- candidate `matched_examples`: usually up to 3
- candidate `excluded_examples`: usually up to 2

Frozen ordering policy:

- example arrays should be sorted from strongest to weakest witness,
- ties should break by lower row index for determinism.

Recommended strongest-example policy for observation `matched_examples`:

1. prefer rows where the claimed mechanism holds most cleanly,
2. prefer rows that expose the largest clear bit-level effect,
3. for two-branch detectors such as `selector_split_pattern`, prefer branch coverage over redundant same-branch rows,
4. if multiple rows remain equally good, prefer the lower row index.

Recommended strongest-example policy for observation `excluded_examples`:

1. prefer rows with the clearest contradiction to the claimed mechanism,
2. prefer rows whose failure can be explained locally and succinctly,
3. if multiple failure modes exist, prefer diversity of failure mode before redundancy,
4. if multiple rows remain equally good, prefer the lower row index.

## Frozen Observation Schema

```jsonc
{
  "step_id": "Step_1",
  "step_kind": "unary",
  "pattern_claims": [
    {
      "claim_id": "C1",
      "claim_kind": "unary_transform",
      "evidence_refs": ["P1", "R1"],
      "source_column_ids": ["IN"],
      "target_column_id": "OUT",
      "supported_rows": ["Row_0", "Row_1"],
      "excluded_rows": ["Row_3"],
      "matched_examples": [],
      "excluded_examples": [],
      "claim_summary": "OUT often looks like a one-bit left rotation of IN",
      "search_hint": "try rotate-left-like unary operators first"
    }
  ],
  "operation_hypotheses": [
    {
      "hypothesis_id": "H1",
      "anchor_claim_id": "C1",
      "name": "rotate-left-like",
      "primary_family": "rotate_left",
      "qualifiers": ["wraparound"],
      "parameter_hint": {
        "kind": "exact",
        "value": 1
      },
      "evidence_refs": ["P1", "R1"],
      "supported_rows": ["Row_0", "Row_1"],
      "excluded_rows": ["Row_3"],
      "matched_examples": [],
      "excluded_examples": [],
      "transformation_note": "supported rows are consistent with a one-bit left rotation",
      "search_hint": "instantiate ROTL_1(IN)"
    }
  ],
  "candidate_seeds": [
    {
      "seed_id": "S1",
      "seed_kind": "hypothesis_derived",
      "inclusion_basis": "mechanism",
      "hypothesis_refs": ["H1"],
      "observation_refs": ["C1", "H1", "P1", "R1"],
      "operator": "ROTL_1",
      "arity": 1,
      "source_column_ids": ["IN"],
      "expression": "ROTL_1(IN)",
      "supported_rows": ["Row_0", "Row_1"],
      "excluded_rows": ["Row_3"]
    }
  ]
}
```

### Observation Field Rules

- `step_kind` must be `unary` for `Step_1`.
- `step_kind` must be `composition` for `Step_2+`.
- `pattern_claims`, `operation_hypotheses`, and `candidate_seeds` are all required.
- observation remains blind to shown candidates and to all materialization-role labels.
- public observation evidence may only cite `P*` and `R*` refs.

### Pattern Claim Rules

Frozen `claim_kind` enum:

- `unary_transform`
- `interaction_pattern`

- `claim_id` must be unique within the observation output.
- `claim_kind` must use the frozen enum above.
- `source_column_ids` may contain one source in `Step_1` and one or more visible sources in `Step_2+`.
- `target_column_id` is always `OUT`.
- `matched_examples` and `excluded_examples` use the observation example shapes above.
- `claim_summary` and `search_hint` should stay short, formula-blind, and human-readable.

## Frozen Step-1 / Unary Claim Grouping Policy

Scope:

- this policy applies to `Step_1` and other unary-only observation synthesis,
- `Step_2+` uses the separate frozen mechanism-grouping policy below.

Core rule:

- a unary claim must represent one coherent unary movement or polarity story rather than one raw unary `P*` record,
- unary grouping should suppress contained near-duplicate slice evidence before claim emission,
- closely related unary ambiguity should usually be preserved as multiple hypotheses anchored to one claim rather than as duplicated claims.

Recommended pre-grouping cleanup:

- run a usefulness-first containment pruning pass over unary `P*` records,
- prefer wider and sharper unary slice evidence over narrower contained duplicates,
- treat that pass as cleanup only, not as the final grouping rule.

Frozen unary clustering key:

- `(source_column_ids, target_column_id, movement_direction_family, offset_bucket, polarity_family)`.

Frozen meanings:

- `movement_direction_family`: `leftward`, `rightward`, `no_movement`, `constant`, or `invert_only`,
- `offset_bucket`: exact `k` when evidence strongly identifies one offset, otherwise one shared same-direction ambiguity bucket,
- `polarity_family`: plain or negated.

Merge gates:

- merge unary `P*` records only when they share the same source-target pair,
- they must share the same movement direction family,
- they must share the same polarity family,
- they must tell a compatible offset story,
- they must have strong supported-row overlap or one record must be a wider / sharper version of the same unary bit-movement story.

Split gates:

- do not merge leftward with rightward movement,
- do not merge plain with negated families,
- do not merge movement claims with constant-only claims,
- do not merge records whose support cores materially differ even if their slice language looks similar,
- keep separate claims when ambiguity changes the offset rather than only the family interpretation.

Claim-level recomputation rules:

- recompute grouped claim `supported_rows` and `excluded_rows` from the grouped unary story rather than taking a naive union,
- choose grouped `matched_examples` and `excluded_examples` from those recomputed row sets,
- grouped `evidence_refs` should contain the contributing unary `P*` refs plus only the compatible `R*` refs that sharpen the same movement or polarity story.

Shift / rotation ambiguity rule:

- when evidence supports the same direction, same offset, same polarity, and same row-support core, emit one claim,
- preserve shift-vs-rotation ambiguity by attaching multiple hypotheses to that one claim,
- split into separate claims only when the ambiguity changes direction, offset, polarity, or support core,
- normalize `ROTR_k` into `ROTL_{8-k}` before unary grouping.

## Frozen Step-2+ Public `P*` Detector Records

These records define the exact field shape for the six frozen mechanism-first `Step_2+` public `P*` families.

Shared detector fields:

```jsonc
{
  "pattern_id": "P8",
  "pattern_type": "conditional_follow_pattern",
  "source_column_ids": ["Col_1", "Col_2"],
  "target_column_id": "OUT",
  "supported_rows": ["Row_0", "Row_1"],
  "excluded_rows": ["Row_3"],
  "matched_examples": [],
  "excluded_examples": [],
  "relationship_text": "when Col_2 = 0, OUT tends to follow Col_1",
  "mechanism_hint": "follow under a fixed control bit"
}
```

Shared detector invariants:

- `pattern_id` must match the `P*` namespace.
- `target_column_id` is always `OUT`.
- `supported_rows` and `excluded_rows` use row ids only and summarize full coverage.
- `matched_examples` and `excluded_examples` use the observation example shapes above.
- `relationship_text` must stay mechanism-first and human-readable.
- `mechanism_hint` should stay short and formula-blind.
- detector records must not mention exact candidate expressions such as `XOR(Col_1,Col_2)`.

### `conditional_follow_pattern`

```jsonc
{
  "pattern_id": "P8",
  "pattern_type": "conditional_follow_pattern",
  "source_column_ids": ["Col_1", "Col_2"],
  "target_column_id": "OUT",
  "condition_column_id": "Col_2",
  "condition_value": 0,
  "reference_column_id": "Col_1",
  "supported_rows": ["Row_0", "Row_1"],
  "excluded_rows": ["Row_3"],
  "matched_examples": [],
  "excluded_examples": [],
  "relationship_text": "when Col_2 = 0, OUT tends to follow Col_1",
  "mechanism_hint": "follow under a fixed control bit"
}
```

### `conditional_invert_pattern`

```jsonc
{
  "pattern_id": "P9",
  "pattern_type": "conditional_invert_pattern",
  "source_column_ids": ["Col_1", "Col_2"],
  "target_column_id": "OUT",
  "condition_column_id": "Col_2",
  "condition_value": 1,
  "reference_column_id": "Col_1",
  "supported_rows": ["Row_0", "Row_2"],
  "excluded_rows": ["Row_4"],
  "matched_examples": [],
  "excluded_examples": [],
  "relationship_text": "when Col_2 = 1, OUT tends to invert relative to Col_1",
  "mechanism_hint": "invert under a fixed control bit"
}
```

### `conditional_force_zero_pattern`

```jsonc
{
  "pattern_id": "P10",
  "pattern_type": "conditional_force_zero_pattern",
  "source_column_ids": ["Col_2"],
  "target_column_id": "OUT",
  "condition_column_id": "Col_2",
  "condition_value": 0,
  "supported_rows": ["Row_0", "Row_3"],
  "excluded_rows": ["Row_4"],
  "matched_examples": [],
  "excluded_examples": [],
  "relationship_text": "when Col_2 = 0, OUT tends to be forced to 0",
  "mechanism_hint": "zero-mask behavior"
}
```

### `conditional_force_one_pattern`

```jsonc
{
  "pattern_id": "P11",
  "pattern_type": "conditional_force_one_pattern",
  "source_column_ids": ["Col_2"],
  "target_column_id": "OUT",
  "condition_column_id": "Col_2",
  "condition_value": 1,
  "supported_rows": ["Row_1", "Row_2"],
  "excluded_rows": ["Row_5"],
  "matched_examples": [],
  "excluded_examples": [],
  "relationship_text": "when Col_2 = 1, OUT tends to be forced to 1",
  "mechanism_hint": "one-mask behavior"
}
```

### `selector_split_pattern`

```jsonc
{
  "pattern_id": "P12",
  "pattern_type": "selector_split_pattern",
  "source_column_ids": ["Col_1", "Col_2", "Col_3"],
  "target_column_id": "OUT",
  "selector_column_id": "Col_1",
  "true_source_column_id": "Col_2",
  "false_source_column_id": "Col_3",
  "supported_rows": ["Row_0", "Row_1", "Row_2"],
  "excluded_rows": ["Row_4"],
  "matched_examples": [],
  "excluded_examples": [],
  "relationship_text": "when Col_1 = 1, OUT tends to follow Col_2; otherwise it tends to follow Col_3",
  "mechanism_hint": "selector-controlled branch split"
}
```

### `consensus_pattern`

```jsonc
{
  "pattern_id": "P13",
  "pattern_type": "consensus_pattern",
  "source_column_ids": ["Col_1", "Col_2", "Col_3"],
  "target_column_id": "OUT",
  "consensus_column_ids": ["Col_1", "Col_2", "Col_3"],
  "supported_rows": ["Row_0", "Row_1"],
  "excluded_rows": ["Row_5"],
  "matched_examples": [],
  "excluded_examples": [],
  "relationship_text": "when two of Col_1, Col_2, and Col_3 agree, OUT tends to follow that consensus",
  "mechanism_hint": "agreement-driven output"
}
```

Detector-specific invariants:

- `conditional_follow_pattern` and `conditional_invert_pattern` require `condition_column_id`, `condition_value`, and `reference_column_id`.
- `conditional_force_zero_pattern` and `conditional_force_one_pattern` require `condition_column_id` and `condition_value`.
- `selector_split_pattern` requires `selector_column_id`, `true_source_column_id`, and `false_source_column_id`.
- `consensus_pattern` requires `consensus_column_ids` with length exactly 3.
- `condition_value` is frozen to integer `0` or `1`.
- `source_column_ids` should contain exactly the visible columns needed to understand the mechanism.

### Observable Detector Projection Rules

Exact detector thresholding, suppression scoring, and tie-break internals are private v1 policy and live in `architecture.md`.

Public projection rules:

- `supported_rows` summarize rows with strong or near-strong support for the detector behavior,
- `excluded_rows` summarize rows with strong contradiction,
- low-applicability rows stay neutral and do not appear in either public row set,
- detector emission must stay conservative, deterministic, and mechanism-first,
- detector records must not emit from trivial single-row coincidences or otherwise tiny accidental matches.

## Frozen Step-2+ Claim Grouping Policy

Core rule:

- a `Step_2+` claim must represent one coherent visible mechanism story, not merely one shared source-column tuple,
- merge detectors when they describe complementary branches of the same visible mechanism,
- keep detectors separate when they imply different mechanism stories even if they reference the same visible columns.

Normalized detector signatures:

- `conditional_follow_pattern`: `(condition_column_id, condition_value, reference_column_id)`
- `conditional_invert_pattern`: `(condition_column_id, condition_value, reference_column_id)`
- `conditional_force_zero_pattern`: `(condition_column_id, condition_value)`
- `conditional_force_one_pattern`: `(condition_column_id, condition_value)`
- `selector_split_pattern`: `(selector_column_id, true_source_column_id, false_source_column_id)`
- `consensus_pattern`: sorted `consensus_column_ids`

Claim-construction priority:

1. build `selector_split_pattern` claims first,
2. build `consensus_pattern` claims second,
3. build two-branch conditional bundles third,
4. emit leftover single-branch conditional detectors as singleton claims only after higher-level bundles have been attempted.

Frozen merge templates:

- XOR-like controlled-flip claim:
  - `follow(cond=0, ref=A)` + `invert(cond=1, ref=A)`, or
  - `invert(cond=0, ref=A)` + `follow(cond=1, ref=A)`.
- AND-like gating claim:
  - `force_zero(cond=0)` + `follow(cond=1, ref=A)`, or
  - `follow(cond=0, ref=A)` + `force_zero(cond=1)`.
- OR-like gating claim:
  - `follow(cond=0, ref=A)` + `force_one(cond=1)`, or
  - `force_one(cond=0)` + `follow(cond=1, ref=A)`.
- CHOICE-like selection claim:
  - one surviving `selector_split_pattern` record stands as its own claim.
- MAJ-like agreement claim:
  - one surviving `consensus_pattern` record stands as its own claim.

Split rules:

- do not merge detectors merely because they share `source_column_ids`,
- do not merge detectors that disagree about control roles or reference roles,
- do not force a composite claim when only one branch survives thresholding,
- preserve singleton but high-signal branch clues when no coherent higher-level mechanism survives.

Claim-level recomputation rules:

- after grouping detectors into one claim, recompute claim-level `supported_rows` and `excluded_rows` from the grouped mechanism rather than taking a naive union of detector row sets,
- rows with too little grouped applicability stay neutral,
- claim-level `matched_examples` and `excluded_examples` must be selected from the recomputed claim row sets using the frozen strongest-example policy,
- `evidence_refs` for a grouped claim should contain all contributing `P*` detectors plus any compatible `R*` refs that sharpen the same mechanism story.

Suppression rules:

- if a stronger composite claim survives, suppress subsumed branch-fragment claims by default,
- suppress branch-only follow/invert/force claims when they merely restate the same mechanism already captured by a stronger XOR-like, AND-like, OR-like, or CHOICE-like grouped claim,
- preserve a fragment claim only when it carries materially different supported rows or ambiguity that the stronger composite claim does not already communicate.

Role of `R*` during grouping:

- use `P*` detector structure as the primary grouping key,
- let compatible `R*` evidence sharpen, weaken, or qualify the grouped claim,
- do not merge two claims only because they share the same `R*` support.

## Frozen V1 Minimal Evidence-Expansion Policy

Decision:

- the initial standalone solver uses minimal public contract width,
- richer private analysis is allowed later but is not part of the frozen v1 public expectation.

V1 public consequences:

- `Step_1` public observation may emit grouped unary claims, one or more hypotheses per claim, and concrete unary seeds,
- `Step_2+` public observation may emit only the six frozen mechanism-first detector families plus grouped claims, hypotheses, and seeds,
- exact composed-expression checks, detector thresholding, suppression scoring, private fit classes, and compact composition-analysis DTOs remain internal,
- private v1 minimal-analysis details live in `architecture.md` rather than in this public contract.

Public boundary rule:

- private analysis may help discover or rank public facts,
- but public observation should remain explainable mainly through `P*`, `R*`, `C*`, `H*`, and `S*`,
- private analysis must not create a de facto second public evidence system.

### Operation Hypothesis Rules

Frozen `primary_family` enum:

- `shift_left`
- `shift_right`
- `rotate_left`
- `invert`
- `constant`
- `xor`
- `and`
- `or`
- `choice`
- `maj`

Frozen `qualifiers` enum:

- `wraparound`
- `negated`
- `controlled_flip`
- `zero_masking`
- `one_masking`
- `selector_controlled`
- `consensus_driven`

Frozen `parameter_hint` shape:

```jsonc
{
  "kind": "exact",
  "value": 1
}
```

- every hypothesis must anchor to exactly one `pattern_claim` through `anchor_claim_id`.
- `primary_family` must use the frozen enum above.
- `qualifiers` may be empty, but if present they must use the frozen enum above.
- `parameter_hint` may be `null` when the hypothesis is qualitative or non-parameterized.
- `transformation_note` should explain the family/mechanism guess, not state a final candidate ranking.

Explanatory-field rule:

- `name`, `transformation_note`, and `search_hint` are public human-readable guidance fields.
- downstream code must not parse those explanatory strings as control-flow inputs.

### Candidate Seed Rules

Frozen `candidate_seeds` shape:

```jsonc
{
  "seed_id": "S1",
  "seed_kind": "hypothesis_derived",
  "inclusion_basis": "mechanism",
  "hypothesis_refs": ["H1"],
  "observation_refs": ["C1", "H1", "P1", "R1"],
  "operator": "ROTL_1",
  "arity": 1,
  "source_column_ids": ["IN"],
  "expression": "ROTL_1(IN)",
  "supported_rows": ["Row_0", "Row_1"],
  "excluded_rows": ["Row_3"]
}
```

Frozen seed enums:

- `seed_kind`: `hypothesis_derived | coverage`
- `inclusion_basis`: `mechanism | ambiguity_preservation | bounded_search_coverage`

Seed invariants:

- the public seed set must be exhaustive for the shown candidate set.
- every shown candidate must descend from at least one public seed.
- the same internal seed-planning boundary owns both `hypothesis_derived` seeds and fallback `coverage` seeds.
- the solver must finalize `candidate_seeds` before emitting `ObservationOutput`.
- later phases may consume and attach to public seeds, but they must treat the emitted public seed set as read-only lineage.
- a `hypothesis_derived` seed must have at least one `hypothesis_refs` entry.
- a `coverage` seed may have empty `hypothesis_refs`.
- a `coverage` seed must not cite unsupported evidence as if it were real support.
- `candidate_seeds` are bridge objects, not candidate-evaluation records.
- `candidate_seeds` must not contain fit scores, candidate-local refs, or deduction-role hints.

Private-probe boundary:

- private probing is an internal mechanism described in `architecture.md`.
- only translated public facts may appear in the public observation contract.

Public non-leakage rule:

- a private frontier probe may help discover a new public mechanism fact,
- but private probe outputs are never surfaced as a public evidence namespace,
- if a hidden probe cannot be translated into honest public `P*` / `R*` style facts, the resulting seed must remain a `coverage` seed rather than a fake `hypothesis_derived` seed.

Probe eligibility rules:

- only probe when direct observation did not already produce an honest `hypothesis_derived` seed for that candidate,
- prioritize probing must-show frontier candidates and high-value unresolved ambiguity candidates,
- `Step_1` probing should be rare,
- `Step_2+` probing is normal when later-step public mechanism clues are still incomplete.

Translation protocol:

1. start from the hidden candidate only as a private teacher,
2. erase candidate-shaped wording immediately,
3. restate the discovered behavior only through the frozen public `P*` detector families over visible columns and `OUT`,
4. rerun the active v1 `Step_2+` detector policy and claim-grouping policy on those translated public mechanism facts,
5. only then may the solver emit a normal grouped `pattern_claim`, claim-anchored `operation_hypothesis`, and `hypothesis_derived` seed.

Translation acceptance gates:

- detector reproducibility gate: translated public `P*` facts must be recomputable from visible truth-table behavior alone,
- non-leakage gate: public observation must not mention the hidden candidate expression, exact fit counts, probe status, or candidate-local evidence,
- family-consistency gate: the translated grouped claim must support a legal mechanism story under the frozen merge templates,
- seed-specificity gate: the concrete seed must be a fair downstream instantiation of the public claim and hypothesis rather than a hidden leap,
- candidate-erasure test: if the hidden candidate expression were erased after translation, the public observation packet should still honestly justify the emitted claim, hypothesis, and seed.

Translation outcomes:

- full translation: emit public `P*` -> grouped `pattern_claim` -> `operation_hypothesis` -> `hypothesis_derived` seed,
- partial translation: keep any independently strong public fragment claim, but keep the concrete candidate itself as a `coverage` seed if the public chain does not honestly justify that exact seed,
- failed translation: emit no probe-shaped public evidence and keep the candidate only as a `coverage` seed.

Family-specific translation limits:

- hidden `XOR(A,B)` may translate only through complementary follow / invert public branches,
- hidden `AND(A,B)` may translate only through force-zero plus follow public branches,
- hidden `OR(A,B)` may translate only through follow plus force-one public branches,
- hidden `CHOICE(S,T,F)` may translate only through a valid `selector_split_pattern`,
- hidden `MAJ(A,B,C)` may translate only through a valid `consensus_pattern`.

## Frozen Candidate Schema

```jsonc
{
  "step_id": "Step_2",
  "candidates": [
    {
      "candidate_id": "Step_2_Cand_1",
      "label": "Candidate 1",
      "expression": "XOR(Col_1,Col_2)",
      "seed_refs": ["S3"],
      "observation_refs": ["C5", "H6", "P8", "P9", "R4"],
      "candidate_refs": ["CP1", "CR1"],
      "matched_rows": ["Row_0", "Row_1", "Row_2"],
      "excluded_rows": ["Row_3"],
      "matched_examples": [],
      "excluded_examples": [],
      "symbolic_relation": "acts like flip-control between Col_1 and Col_2",
      "fit_explanation": "supported rows mostly follow the flip-control story and only Row_3 remains contradictory",
      "materialization_value": "would expose a useful ambiguity-bearing intermediate"
    }
  ]
}
```

### Candidate Field Rules

- `step_id` must match the observation `step_id`.
- `candidates` is required and ordered.
- candidate phase remains role-blind.
- `seed_refs` must point to `ObservationOutput.candidate_seeds` from the same step.
- `observation_refs` may cite `C*`, `H*`, `P*`, and `R*`.
- `candidate_refs` may cite only `CP*` and `CR*`.
- `matched_examples` and `excluded_examples` use the candidate example shapes above.
- `fit_explanation`, if present, must stay short, grounded, formula-blind, and human-readable.

Candidate invariants:

- candidate output must preserve the exact shown candidate order.
- candidate output must preserve the exact `(candidate_id, label, expression)` identity sequence.
- candidate phase may evaluate the seeded set only.
- candidate phase may not introduce brand-new concrete candidates not already present in `candidate_seeds`.
- every candidate must reference at least one seed.
- `symbolic_relation`, `fit_explanation`, and `materialization_value` should stay short, grounded, and formula-blind.
- explanatory candidate strings must not be parsed as control-flow inputs.

## Frozen Candidate Attachment Policy

Core rule:

- `seed_refs` are the primary public lineage for each shown candidate.
- candidate phase may strengthen already-public observation lineage.
- candidate phase may not invent brand-new public observation lineage that observation output never exposed.

Frozen attachment ladder:

1. start from `seed_refs`,
2. build seed-closure `observation_refs` from the referenced seeds' public `observation_refs`,
3. compute candidate-local `candidate_refs` from `CP*` / `CR*`,
4. run bounded augmentation against already-public same-step claims and hypotheses,
5. emit final `observation_refs` and `candidate_refs` deterministically.

Seed-closure rules:

- every candidate must reference at least one seed from the same step,
- `seed_refs` should preserve the stable seed order from `ObservationOutput.candidate_seeds`,
- if a referenced seed carries a hypothesis ref, the attached observation closure should also keep that hypothesis's anchor claim,
- seed closure may contribute `C*`, `H*`, `P*`, and `R*`, but only from the referenced seeds' own public observation lineage.

Bounded augmentation gates:

- same-step availability gate: any added `C*`, `H*`, `P*`, or `R*` must already exist in the same step's public observation output,
- row-overlap gate: the added claim or hypothesis must overlap the candidate's `matched_rows` or `excluded_rows` in a meaningful way,
- family-compatibility gate: an added hypothesis must remain compatible with the candidate's operator family,
- parameter-compatibility gate: an added hypothesis must remain compatible with the candidate's concrete parameter when the hypothesis carries a non-null `parameter_hint`,
- chain gate: additional `P*` and `R*` refs may only be attached through an attached claim / hypothesis chain rather than as free-floating public evidence.

Coverage-seed rules:

- a candidate backed by a `coverage` seed must still keep non-empty `seed_refs`,
- it may legitimately end with empty `observation_refs` when no honest public attachment survives,
- candidate-local `CP*` / `CR*` refs may explain local plausibility but must not be used to manufacture fake public `C*` / `H*` support.

Deterministic emission rules:

- `observation_refs` should be deduped and rendered in stable grounded-id order,
- `candidate_refs` should remain local-only and should be selected by strongest local support with a stable id tie-break,
- `observation_refs` may cite only public observation ids that are justified either by seed closure or by bounded augmentation,
- `candidate_refs` may not by themselves justify new public `C*` or `H*` attachment.

## Frozen Deduction Schema

```jsonc
{
  "step_id": "Step_2",
  "materialized_candidate_ids": ["Step_2_Cand_1"],
  "rejected_candidate_ids": ["Step_2_Cand_2"],
  "candidate_decisions": [
    {
      "decision_id": "D1",
      "candidate_id": "Step_2_Cand_1",
      "decision": "materialize",
      "decision_basis": "strong_fit",
      "observation_refs": ["C5", "H6", "P8", "P9", "R4"],
      "candidate_refs": ["CP1", "CR1"],
      "supported_rows": ["Row_0", "Row_1", "Row_2"],
      "excluded_rows": ["Row_3"],
      "justification": "candidate fits strongly and exposes a useful visible intermediate"
    },
    {
      "decision_id": "D2",
      "candidate_id": "Step_2_Cand_2",
      "decision": "reject",
      "decision_basis": "redundant",
      "observation_refs": [],
      "candidate_refs": ["CP2", "CR2"],
      "supported_rows": ["Row_0", "Row_1"],
      "excluded_rows": ["Row_2", "Row_3"],
      "justification": "candidate remains plausible locally but adds no new visible-trace value beyond the stronger chosen candidate"
    }
  ],
  "materialization_groups": [
    {
      "group_id": "G1",
      "candidate_ids": ["Step_2_Cand_1"],
      "group_basis": "single_best_path",
      "observation_refs": ["C5", "H6", "P8", "P9", "R4"],
      "candidate_refs": ["CP1", "CR1"],
      "justification": "this candidate carries the strongest grouped flip-control story and should anchor the next visible comparison"
    }
  ],
  "symbolic_justification": {
    "observation_refs": ["C5", "H6", "P8", "P9", "R4"],
    "candidate_refs": ["CP1", "CR1"],
    "statement": "materialize the strongest grouped flip-control candidate and reject weaker alternatives that add no new visible-trace value"
  }
}
```

### Deduction Field Rules

- `step_id` must match the candidate `step_id`.
- `materialized_candidate_ids` is required.
- `rejected_candidate_ids` is required.
- `candidate_decisions` is required and ordered in shown candidate order.
- `materialization_groups` is required; use at least one group whenever any candidate is materialized.
- `symbolic_justification` is required.

Frozen deduction enums:

- `decision`: `materialize | reject`
- `decision_basis`: `strong_fit | distinct_intermediate | useful_ambiguity | row_failures | redundant | weaker_than_alternatives`

Frozen group-basis values:

- `single_best_path`
- `useful_ambiguity_set`
- `shared_mechanism_family`
- `shared_visible_trace_value`

Deduction invariants:

- public deduction language must not rely on formula-role labels.
- `materialized_candidate_ids` preserve solver-owned materialization order.
- `rejected_candidate_ids` preserve shown-order remainder.
- every shown candidate must appear exactly once in `candidate_decisions`.
- every shown candidate must appear in exactly one of `materialized_candidate_ids` or `rejected_candidate_ids`.
- `candidate_decisions[*].candidate_id` must preserve shown candidate order.
- public deduction should justify choices using truth-table behavior, public pattern evidence, candidate-local evidence, and visible-trace value.

## Frozen Deduction Aggregation Policy

Core rule:

- deduction remains an audit of the shown candidate set rather than a fresh search step,
- decide each shown candidate first, then explain the chosen materialization set as grouped grounded output,
- public deduction stays formula-blind even if internal control flow still distinguishes mandatory coverage from exploratory ambiguity materialization.

Frozen per-candidate decision order:

1. materialize the candidate if it is mandatory for visible-trace coverage,
2. otherwise materialize it if it exposes distinct visible-trace value not already provided by a stronger chosen candidate,
3. otherwise materialize it if it belongs to a real unresolved ambiguity set worth exposing,
4. otherwise reject it.

Frozen public `decision_basis` interpretation:

- `strong_fit`: strongest grounded fit with low contradiction.
- `distinct_intermediate`: exposes a materially different useful next-step column.
- `useful_ambiguity`: remains a real unresolved alternative worth exposing.
- `row_failures`: loses because contradictions are too strong.
- `redundant`: adds no meaningful new visible-trace value beyond stronger chosen candidates.
- `weaker_than_alternatives`: competes in the same local mechanism slot but is worse supported than another shown option.

Frozen dominance and redundancy rules:

- reject a candidate as `redundant` or `weaker_than_alternatives` when it expresses the same broad mechanism story or downstream role as a stronger chosen candidate,
- do not materialize an additional candidate merely because it is another plausible expression if it adds no new supported rows, no distinct visible-trace value, and no ambiguity worth preserving,
- preserve an additional candidate as `useful_ambiguity` when it still carries a distinct plausible mechanism story, materially different supported rows, or distinct next-step comparison value.

Frozen v1 grounded ambiguity materialization rules:

- a candidate may be materialized with `decision_basis = useful_ambiguity` only after failing the earlier mandatory-coverage and distinct-visible-trace checks,
- it must not be a clearly contradicted or row-failure case,
- it must belong to an unresolved ambiguity slot with at least one other non-rejected candidate,
- it must be non-dominated within that slot,
- it must still contribute either a distinct plausible mechanism story, materially different supported rows, or distinct next-step comparison value relative to the already chosen stronger candidate.

Frozen ambiguity-slot meaning:

- an ambiguity slot is a local competition among shown candidates trying to explain the same step target from substantially the same visible source tuple or downstream role,
- slot membership should be judged by overlapping source columns, overlapping matched-row core, and comparable public / candidate-local mechanism story,
- do not create a shared ambiguity slot merely because two candidates are both plausible in the same step.

Frozen dominance rule inside an ambiguity slot:

- candidate `A` dominates `B` when `A` has at least as strong grounded support, has a supported-row set that covers `B`'s supported-row core, has no worse excluded-row behavior, and tells the same broad mechanism story or downstream role,
- dominated candidates should be rejected as `redundant` or `weaker_than_alternatives` rather than preserved as ambiguity.

Frozen v1 cap:

- preserve at most two materialized candidates per unresolved ambiguity slot in the initial standalone cut,
- if more than two non-dominated candidates survive, keep the strongest two by grounded support and contradiction behavior, then by supported-row coverage, then by stable shown order.

Frozen public interpretation:

- the first surviving candidate in a slot should normally be materialized as `strong_fit` or `distinct_intermediate`,
- the second surviving candidate, if kept, should use `useful_ambiguity`,
- do not materialize a third near-duplicate alternative in v1 merely to document that several formulas remain possible.

Frozen meaning of distinct visible-trace value:

- a candidate has distinct visible-trace value when materializing it would expose a next-step column that is not behaviorally redundant with already chosen materializations,
- behavioral redundancy is judged by visible truth-table behavior, grounded mechanism story, and next-step comparison usefulness rather than by symbolic expression difference alone.

Frozen materialization-group rules:

1. build groups only after per-candidate decisions are fixed,
2. prefer this deterministic construction order:
   - `single_best_path`
   - `useful_ambiguity_set`
   - `shared_mechanism_family`
   - `shared_visible_trace_value`
3. every materialized candidate should belong to at least one group in the initial standalone cut,
4. preserve shown order within each group's `candidate_ids`,
5. avoid groups that say nothing beyond the per-candidate decisions.

Frozen justification layering:

- `candidate_decisions` explain each candidate locally,
- `materialization_groups` explain why subsets deserve to remain together,
- `symbolic_justification` explains the chosen set as a whole rather than repeating every local decision.

## Frozen Rewrite Toggle Policy

Decision:

- rewrite requires an explicit toggle rather than running only because a client exists,
- the rewrite toggle defaults to enabled,
- disabling rewrite is a supported normal mode for local procedural-only runs.

Operational rules:

- if rewrite is enabled and a compatible client exists, run rewrite,
- if rewrite is disabled, return grounded procedural output without attempting rewrite,
- if rewrite is enabled but no compatible client exists, fail clearly or skip only under explicit caller-controlled policy rather than silently changing the pipeline shape.

Contract consequence:

- observation, candidate, deduction, and grounding outputs must remain useful even when rewrite is disabled,
- rewrite remains an optional downstream narrative-polishing phase, not a hidden requirement for phase correctness.

## Cross-Schema Invariants

1. `ObservationOutput.step_id == CandidateOutput.step_id == DeductionOutput.step_id` for a given step.
2. `ObservationOutput.step_kind` is derived from `step_id` and the active v1 step rule set.
3. `ObservationOutput.candidate_seeds` must be exhaustive for the shown candidate set.
4. Every candidate must reference at least one public seed.
5. Candidate phase cannot introduce a candidate that is absent from `candidate_seeds`.
6. Public observation evidence remains `P*` / `R*` only.
7. Public deduction may use grounded behavioral language but must not say `eligible`, `non_eligible_contrast`, `frontier`, or other formula-role labels.
8. `Step_1` seeds and candidates must be unary expressions.
9. `Step_2+` seeds and candidates must be composition expressions from the frozen composition vocabulary.
10. `Step_2+` public claims and hypotheses should remain mechanism-first rather than exact-candidate-fit-first.
11. Explanatory text fields are output-only and must not be used as control-flow inputs.

## Minimal Step-1 Example

```jsonc
{
  "step_id": "Step_1",
  "step_kind": "unary",
  "pattern_claims": [
    {
      "claim_id": "C1",
      "claim_kind": "unary_transform",
      "evidence_refs": ["P1", "R1"],
      "source_column_ids": ["IN"],
      "target_column_id": "OUT",
      "supported_rows": ["Row_0", "Row_1"],
      "excluded_rows": [],
      "matched_examples": [],
      "excluded_examples": [],
      "claim_summary": "OUT behaves like a one-bit left rotation of IN",
      "search_hint": "prefer rotate-left-like unary transforms"
    }
  ],
  "operation_hypotheses": [
    {
      "hypothesis_id": "H1",
      "anchor_claim_id": "C1",
      "name": "rotate-left-like",
      "primary_family": "rotate_left",
      "qualifiers": ["wraparound"],
      "parameter_hint": {
        "kind": "exact",
        "value": 1
      },
      "evidence_refs": ["P1", "R1"],
      "supported_rows": ["Row_0", "Row_1"],
      "excluded_rows": [],
      "matched_examples": [],
      "excluded_examples": [],
      "transformation_note": "supported rows match a one-bit left rotation story",
      "search_hint": "instantiate ROTL_1(IN)"
    }
  ],
  "candidate_seeds": [
    {
      "seed_id": "S1",
      "seed_kind": "hypothesis_derived",
      "inclusion_basis": "mechanism",
      "hypothesis_refs": ["H1"],
      "observation_refs": ["C1", "H1", "P1", "R1"],
      "operator": "ROTL_1",
      "arity": 1,
      "source_column_ids": ["IN"],
      "expression": "ROTL_1(IN)",
      "supported_rows": ["Row_0", "Row_1"],
      "excluded_rows": []
    }
  ]
}
```

## Minimal Step-2+ Example

```jsonc
{
  "step_id": "Step_2",
  "step_kind": "composition",
  "pattern_claims": [
    {
      "claim_id": "C5",
      "claim_kind": "interaction_pattern",
      "evidence_refs": ["P8", "P9", "R4"],
      "source_column_ids": ["Col_1", "Col_2"],
      "target_column_id": "OUT",
      "supported_rows": ["Row_0", "Row_1", "Row_2"],
      "excluded_rows": ["Row_3"],
      "matched_examples": [],
      "excluded_examples": [],
      "claim_summary": "Col_2 behaves like flip control over Col_1 across the visible rows",
      "search_hint": "prefer controlled-flip composition families"
    }
  ],
  "operation_hypotheses": [
    {
      "hypothesis_id": "H6",
      "anchor_claim_id": "C5",
      "name": "xor-like",
      "primary_family": "xor",
      "qualifiers": ["controlled_flip"],
      "parameter_hint": null,
      "evidence_refs": ["P8", "P9", "R4"],
      "supported_rows": ["Row_0", "Row_1", "Row_2"],
      "excluded_rows": ["Row_3"],
      "matched_examples": [],
      "excluded_examples": [],
      "transformation_note": "complementary follow and invert branches point to flip-control rather than masking or selection",
      "search_hint": "instantiate XOR over the two visible source columns"
    }
  ],
  "candidate_seeds": [
    {
      "seed_id": "S3",
      "seed_kind": "hypothesis_derived",
      "inclusion_basis": "mechanism",
      "hypothesis_refs": ["H6"],
      "observation_refs": ["C5", "H6", "P8", "P9", "R4"],
      "operator": "XOR",
      "arity": 2,
      "source_column_ids": ["Col_1", "Col_2"],
      "expression": "XOR(Col_1,Col_2)",
      "supported_rows": ["Row_0", "Row_1", "Row_2"],
      "excluded_rows": ["Row_3"]
    },
    {
      "seed_id": "S4",
      "seed_kind": "coverage",
      "inclusion_basis": "ambiguity_preservation",
      "hypothesis_refs": [],
      "observation_refs": [],
      "operator": "OR",
      "arity": 2,
      "source_column_ids": ["Col_1", "Col_2"],
      "expression": "OR(Col_1,Col_2)",
      "supported_rows": [],
      "excluded_rows": []
    }
  ]
}
```

The second seed in the `Step_2+` example illustrates the honest fallback rule:

- it is public,
- it keeps the candidate lineage explicit,
- it does not invent support that observation does not actually have.
