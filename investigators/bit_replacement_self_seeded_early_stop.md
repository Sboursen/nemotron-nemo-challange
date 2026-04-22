# Bit Replacement Self-Seeded Early-Stop Investigator

## Purpose

`investigators/bit_replacement_self_seeded_early_stop.py` is an offline investigator for the `bit_manipulation` category.

It keeps the same primitive boolean search space as `bit_replacement_self_seeded.py`, but changes the control flow to better approximate a pruned solver:

- analyze bits stage by stage
- stop a bit as soon as that stage contains a correct candidate
- stop the whole problem once all 8 bits have been finalized

This investigator is meant to answer a narrower question than the full investigator:

- what is the earliest stage at which each bit becomes usable?
- what ambiguity is already visible at that winning stage?
- how much later-stage analysis can be skipped if the goal is solver efficiency rather than exhaustive EDA?

## Relationship To The Full Investigator

This file is intentionally separate from `bit_replacement_self_seeded.py`.

The full investigator:

- builds all stages up to `max_cost`
- continues analyzing a bit even after a correct candidate already exists
- records later-stage ambiguity and later-stage negative evidence

The early-stop investigator:

- builds stages incrementally
- finalizes a bit at the first stage that contains a correct candidate
- does not inspect that bit again at later stages

So:

- first-correct costs should match the full investigator
- later-stage evidence for already-solved bits is intentionally discarded

## Primitive Search Space

The basis is unchanged.

Atoms, cost `0`:

- `I0..I7`
- `C0`
- `C1`

Unary operators:

- `NOT`

Binary operators:

- `AND`
- `OR`
- `XOR`

Formula cost is still the number of operators in the expression tree.

## High-Level Workflow

For each problem:

1. Build stage `0`.
2. Check every active output bit against stage `0`.
3. Finalize any bit that already has a correct candidate at stage `0`.
4. If unresolved bits remain, build stage `1`.
5. Repeat until all bits are finalized or `max_cost` is reached.

This means the search logic is the same as the full investigator, but the execution order is incremental instead of all-at-once.

## Bit Finalization Rule

A bit is finalized at the first stage where a correct fitting signature exists.

At that stop stage, the investigator still records:

- whether a wrong-query fitting signature also exists at the same stage
- the fitting witness samples at that stage
- the canonical correct formula at that stage
- the canonical wrong-query formula observed up to that stop point

It does not keep exploring that bit at later stages.

## Stop-Aware Field Names

This investigator uses explicit field names so its outputs are not confused with the exhaustive investigator.

### Bit-Level Fields

- `first_fit_cost`
  - earliest stage where any fitting candidate exists
- `first_correct_cost`
  - earliest stage where a fitting candidate predicts the correct query bit
- `observed_wrong_query_cost`
  - earliest stage, up to the stop point, where a fitting candidate predicts the wrong query bit
- `analysis_stopped_at_cost`
  - stage where this bit stopped being analyzed
- `status_at_stop`
  - bit status using only evidence observed up to the stop stage
- `query_predictions_seen_until_stop`
  - query predictions among fitting signatures seen before stopping
- `first_correct_witnesses`
- `first_correct_canonical`
- `observed_wrong_query_witnesses`
- `observed_wrong_query_canonical`
- `observed_costs`
  - per-stage details only for the stages that were actually inspected before stop

### Problem-Level Fields

- `fully_solved_by_cost`
  - earliest cost by which all bits have a correct candidate
- `first_correct_problem_cost`
  - same quantity as above, named explicitly for this investigator
- `max_built_cost`
  - deepest stage that was actually built for the problem
- `num_bits_first_correct_at_cost`
  - how many bits first became correct at each cost
- `num_bits_stopped_at_cost`
  - how many bits stopped analysis at each cost

## Status Meanings

Statuses are evaluated only from evidence observed before the bit stopped.

### `unsolved`

No correct fitting candidate was found up to the last stage inspected.

### `fit_but_wrong_query`

At least one fitting candidate was observed, but none predicted the correct query bit before stopping.

### `solved_unambiguous`

At stop time, fitting candidates were seen only for the correct query bit.

### `solved_ambiguous`

At stop time, both correct-query and wrong-query fitting candidates had already been observed.

Important:

- a bit marked `solved_unambiguous` here is only unambiguous under early-stop observation
- the full investigator may still find later wrong-query competitors for the same bit

## Output Files

Like the full investigator, each run writes:

- `summary.json`
- `formula_dictionary.json`
- `template_dictionary.json`
- `negative_formula_dictionary.json`
- `negative_template_dictionary.json`
- `raw/per_problem.jsonl`
- `problems/<problem_id>.json`

The default output root is:

- `investigations/bit_replacement_self_seeded_early_stop/<timestamp>/`

## Command-Line Usage

Examples:

```bash
uv run investigators/bit_replacement_self_seeded_early_stop.py
uv run investigators/bit_replacement_self_seeded_early_stop.py --problem-id 021ed764
uv run investigators/bit_replacement_self_seeded_early_stop.py --limit 25 --max-cost 4
```

Long full runs should be launched with `nohup` and a dedicated log file.

Example:

```bash
run_id=$(date +%Y%m%d-%H%M%S)
mkdir -p "investigations/bit_replacement_self_seeded_early_stop/$run_id"
nohup uv run investigators/bit_replacement_self_seeded_early_stop.py \
  --output-dir "investigations/bit_replacement_self_seeded_early_stop/$run_id" \
  > "investigations/bit_replacement_self_seeded_early_stop/$run_id/run.log" 2>&1 &
```

## How To Interpret Results

If `first_correct_cost` matches the full investigator's `minimal_correct_cost`, then early-stop preserved the earliest correct stage.

If `max_built_cost` is smaller than `max_cost`, the problem finished early and later catalogs were never built.

If `observed_wrong_query_cost` is `none`, that does not prove no wrong-query candidate exists at higher cost. It only means none was seen before the bit stopped.

This is exactly why this investigator is useful for pruning studies: it shows what the search would know at the moment a practical solver would choose to stop.

## Main Use Case

Use this investigator when the goal is:

- solver-oriented search pruning
- earliest-stage dictionary mining
- measuring ambiguity at the winning stage rather than across the full tree

Use the full investigator when the goal is:

- exhaustive ambiguity analysis
- later-stage formula growth analysis
- complete positive/negative semantic coverage up to `max_cost`
