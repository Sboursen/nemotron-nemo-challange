# Bit-Manipulation Synthesizer: Design Decisions

This document explains why the synthetic generator exists, what decisions were made, and how to run it safely.

## Goal

Build trusted synthetic `bit_manipulation` data where ground truth is known by construction, then measure ambiguity with the investigator as a **gauge**.

The generator is not trying to copy train labels. It creates rules first, derives outputs deterministically, and only then samples problems.

## Core Decisions

### 1) Generator defines truth, investigator does not

- Ground truth comes from a sampled byte-level rule and deterministic execution over inputs.
- Investigator outputs are used for hardness/ambiguity metadata only.
- We never treat investigator-selected witnesses as synthetic labels.

Why: this avoids turning ambiguity heuristics into pseudo-ground-truth labels.

### 2) Rule-first generation (not row-first)

- First sample a bank of unique byte rules.
- Then sample multiple prompts per rule (`problems_per_rule`).
- Split train/val/test by `rule_id`, not by row.

Why: this prevents leakage of the same underlying transformation across splits and gives better generalization evaluation.

### 3) Primitive-only per-bit labels

Reduced bit formulas are constrained to:

- atoms: `I0..I7`, `C0`, `C1`
- ops: `NOT`, `AND`, `OR`, `XOR`

Byte rules may use richer byte transforms (`ROTL`, `SHL`, `SHR`) and ternary operations (`MAJ`, `CH`), but reduced labels are projected into the primitive DSL.

Why: keep label space compact and compatible with our ambiguity analysis tooling.

### 4) Semantic uniqueness by full 256-input signatures

- Byte rules are deduped by full output-table signature over all 256 8-bit inputs.
- Bit formulas store their own 256-input bit signatures.

Why: ensures semantic uniqueness instead of relying on surface syntax.

### 4b) Simplify sampled byte rules before keeping them

- Raw sampled byte ASTs are simplified before being kept as rule bundles.
- We keep the simplified `byte_formula` as the canonical rule view and also store the original sampled formula separately.
- Rules that collapse all the way to effective depth `0` are rejected.

Why: many sampled expressions look complex but reduce to trivial identities or constants. We want stored rule complexity to reflect the effective rule, not the accidental sampled syntax.

### 5) Prompt realism from observed distribution

`n_examples` is sampled from the real bit subset distribution:

- `7: 392`
- `8: 407`
- `9: 408`
- `10: 395`

Why: synthetic prompts better match real prompt shape and context length.

### 5b) Deduplicate problems by exact normalized problem hash

- Each problem gets a normalized hash over `(examples, query, gold answer)`.
- The generator resamples if that hash duplicates an already generated synthetic problem.
- The same hash is also checked against real `bit_manipulation` competition train problems to avoid exact overlap.

Why: this prevents silent repetition inside the synthetic corpus and avoids leaking exact real problems into synthetic splits.

### 6) Hardness metadata as optional annotation

- If enabled, each synthetic problem is analyzed by the copied early-stop investigator entrypoint.
- We store ambiguity fields (`ambiguous_bits_count`, same-stage, earlier-stage, density/level).
- We map these into trust buckets (`trusted`, `weakly_trusted`, `untrusted`, `unknown`).

Current trust policy:

- `trusted`: `ambiguous_bits_count == 0`
- `weakly_trusted`: `ambiguous_bits_count <= 2` and `earlier_stage_bits_count <= 1`
- `untrusted`: all remaining cases

Why: helps curriculum and data policy without contaminating labels.

## Package Layout

- `config.py`: generation defaults and samplers
- `dsl.py`: byte-level AST and random rule sampling
- `byte_eval.py`: byte execution and full-domain table generation
- `bit_reduce.py`: byte-rule projection into primitive per-bit formulas
- `simplify.py`: primitive formula canonicalization/simplification
- `semantics.py`: 256-domain signatures for byte/bit semantics
- `rule_bank.py`: semantic dedupe + rule bundle creation
- `problem_sampler.py`: prompt/example sampling per rule + problem-hash dedupe
- `dedupe.py`: normalized problem hashing and real-competition overlap loading
- `hardness.py`: optional ambiguity gauge using investigator
- `export.py`: JSON/JSONL writing, trust buckets, split by rule id
- `generate.py`: end-to-end orchestration CLI

Synthetic investigator entrypoint used by `hardness.py`:

- `investigators/bit_replacement_self_seeded_early_stop_synth.py`

## Outputs

Each run writes under `synthesizers/bit_manipulation/artifacts/<run_id>/`:

- `config.json`
- `summary.json`
- includes `sampling_stats` and both effective `depth_counts` and `sampled_depth_counts`
- `rules/rule_bundles.jsonl`
- `problems/problems.jsonl`
- `datasets/train.jsonl`
- `datasets/val.jsonl`
- `datasets/test.jsonl`
- `datasets/metadata.jsonl`
- `gauges/hardness.jsonl` (if hardness enabled)
- `gauges/raw/<problem_id>.json` (if hardness enabled)

## Full Run Command

Default full run (includes hardness):

```bash
uv run synthesizers/bit_manipulation/generate.py
```

For long jobs, run with `nohup` and a dedicated log:

```bash
run_id=$(date +%Y%m%d-%H%M%S)
out="synthesizers/bit_manipulation/artifacts/$run_id"
mkdir -p "$out"
nohup uv run synthesizers/bit_manipulation/generate.py \
  --output-dir "$out" > "$out/run.log" 2>&1 &
```

## Test Coverage

Current tests live in `tests/synthesizers/bit_manipulation/` and validate:

- primitive-only reduction labels
- reduction correctness against byte-rule execution on all 256 inputs
- split leakage prevention by `rule_id`
- same-seed reproducibility
- hardness schema and density consistency

## Known Limits (Current v1)

- Rule sampling is random; it does not yet target specific ambiguity families.
- Trust buckets are heuristic thresholds over ambiguity counts.
- We currently avoid fully constant byte rules in rule-bank creation.

## Planned Next Iterations

1. Add targeted generators for known trap families (same-stage and earlier-stage ambiguity patterns).
2. Add per-family holdout controls in addition to random rule-id splitting.
3. Add richer summary diagnostics (operator-frequency by split and ambiguity-conditioned stats).
