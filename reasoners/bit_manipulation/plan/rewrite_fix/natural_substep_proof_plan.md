# Natural Sub-Step Proof Rewrite Plan

## Problem Statement

The deterministic fallback CoT currently presents Phase-13-visible proof data in a report-shaped order. The issue is presentation: `rendered_cot.md` reveals the full column plan before the visible observations that should motivate those columns.

Project history matters here. Phase 1-12 implemented the native reasoner, but that evidence model diverged from the intended public proof semantics by treating pattern evidence as formula-guided candidate-self evidence. Phase 13 is the hotfix that supersedes those older semantics. This rewrite-fix plan must render Phase-13-visible observations naturally; it must not revive Phase 1-12 `Target_Explaining_Bundle_*` / candidate-self evidence in the CoT.

The clearest example is:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/compare-01e395d0/public/01e395d0/rendered_cot.md
```

The current output starts well:

- support rows
- query input

Then it immediately renders:

```md
## Column plan
- Step_1 materializes Col_1 = SHR_4(IN) from IN
- Step_1 materializes Col_2 = ROTL_3(IN) from IN
- Step_1 materializes Col_3 = NOT_SHL_7(IN) from IN
- Step_2 materializes Col_4 = XOR(Col_2,Col_3) from Col_2, Col_3
- Step_3 materializes Col_5 = OR(Col_1,Col_4) from Col_1, Col_4
```

That is logically backwards for a natural CoT. A reader should first see the visible pattern, then the operation hypothesis, then the materialized column.

## Goal

Render the same locked public proof data as a natural, locally justified proof:

```text
visible trace -> visible observation -> operation hypothesis -> materialization -> operation-pattern validation -> computed query value
```

The output should read like the solver is discovering the useful intermediate columns from visible evidence, not like an execution report that already knows the full solution graph.

General rendering rule: show, do not tell. A summary sentence such as "a visible shifted-bit observation points to a wraparound alignment" is not enough evidence. The rendered CoT must show the support-row slices/bits from the visible trace before introducing the operation hypothesis.

## Non-Goals

- Do not change solver search.
- Do not change DTO construction.
- Do not change final-answer locking.
- Do not change public/private disclosure boundaries.
- Do not remove `Step_N`, `Col_N`, or row labels needed by render validation.
- Do not require `candidate_M` to appear in rendered CoT prose; keep frontier candidate ids internal unless a local alias is explicitly useful.
- Do not render raw pattern/evidence ids such as `PB_*`, `CE_*`, `VPO_*`, `IO_VPO_*`, `OI_*`, `PE_*`, `VE_*`, or `CMP_*` in final fallback prose.
- Do not render stale Phase 1-12 candidate-self evidence such as `Target_Explaining_Bundle_*` as public CoT evidence.
- Do not make the deterministic fallback invent extra explanatory facts.
- Do not replace expanded evidence packets with summary-only pattern prose.

## Phase 13 Authority

Phase 13 supersedes older evidence contracts wherever they conflict with visible-state proof semantics.

For this rewrite plan, the important Phase 13 rules are:

- visible observations are derived from the visible public state before the operation is introduced
- Step_1 observations may reference only visible `IN`, support-row `OUT`, and the query row's `query_input` where no answer is exposed
- Step_1 observations must not compare `IN` to hidden `Col_N`, current `candidate_M`, or `Target_Explaining_Bundle_*`
- Step_2+ observations may reference `IN`, support-row `OUT`, and prior-step visible `Col_N` columns
- every introduced column needs operation-pattern validation against its linked visible observations
- the root/final column additionally needs root-output validation against support-row `OUT`
- formula replay computes the locked final answer from public query-row computed values, never from query-row `OUT`

Current debug artifacts may be mixed. If `pattern_evidence.json`, `visible_pattern_observations.json`, or nested materialization records still contain `Target_Explaining_Bundle_*` candidate-self evidence, the renderer must treat those records as stale or post-materialization audit data. They must not be used as public CoT evidence.

## Current Failure Mode

### Global Plan Leak

`## Column plan` reveals all `Col_N = expression` decisions before any observation appears. This breaks CoT causality.

Required change:

- keep `rewrite_input.column_plan` as data
- stop rendering a global `## Column plan` in fallback CoT
- introduce each column only inside the step where its motivating evidence appears

### Observation Lines Include The Hypothesis Too Early

Current Step 1 line:

```md
IO_VPO_4 | shifted_bit_equality | Col_1 = SHR_4(IN)
```

This is labeled as a visible observation, but it already names the derived column and operation.

Required change:

```md
A shifted-bit observation checks whether OUT[b1] follows IN[b5].
It matches 7 of 8 support rows.
```

Only after the observation and row evidence should the renderer introduce the operation hypothesis and result column:

```md
This supports Col_1 = SHR_4(IN), because shifting right by 4 moves the visible IN slice into the observed OUT slice position.
```

### Candidate Blocks Read Like Audit Records

Current candidate blocks use report labels:

```text
Support computations:
Query_Row computation:
Operation-pattern validation result: realized=True
Validation: computed=True, support_rows=True, query=True.
```

Required change:

Render the same data as proof consequences:

```text
Materializing Col_1 on the support rows gives ...
On the query row's `query_input`, Col_1 has computed query value 00001101.
This materialization realizes the linked OUT-facing shifted-bit observation that motivated it.
```

### Summary-Only Observation Prose Hides The Proof

The manual dry-run exposed a second failure mode:

```md
A second visible shifted-bit observation in the IN/OUT trace points to a wraparound alignment. This supports Col_2 = `ROTL_3(IN)`.
```

This is logically ordered, but it tells instead of showing. It does not show the support rows, visible source positions, checked OUT positions, exact bit values, or match status that led to the operation hypothesis.

Required change:

- every `Col_N = expression` introduction must be preceded by an expanded Phase-13-visible evidence packet
- an evidence packet must include row ids, visible source refs, evidence target refs, normalized checked-position labels, exact source-column/IN bit values, evidence-target `OUT bits`, and status
- every evidence table must have a compact legend immediately before it that names the operation source expression(s), the condition expression when applicable, and the evidence target
- every step must state that support-row `OUT` is evidence/check data only, not an operation source
- prose may label or connect tables, but it must not replace the table evidence
- reduce prose by using compact labels and tables, not by omitting evidence

### Final Sections Need Formula Replay, Not Report Status

Current output ends with separate report sections:

```md
## Composition observations
## Root validation
## Target evaluation
## Boxed answer
```

Required change:

- fold root support matching into the root step
- after reasoning, add `## Found formula` with the full selected formula
- add `## Formula replay` that recalculates every `Col_N` on `query_input` in dependency order
- keep `## Boxed answer` with exactly one boxed answer after formula replay

## Desired Render Shape

For `01e395d0`, the fallback should roughly follow this structure:

```md
# Bit manipulation proof

## Support rows
...

## Query row
query_input: 11010100

## Formula Search

### Step_1
The current visible trace has IN, support-row OUT, and query_input.
Operation source: IN. OUT is evidence/check data only, not an operation source.

#### Col_1 evidence
source: IN. evidence target: support-row OUT.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... |

The evidence checks offset -4: IN[b5] lands at OUT[b1]. A right shift by 4 moves IN[b5] into slice b1, so materialize:

Col_1 = `SHR_4(IN)`

| row | Col_1 = `SHR_4(IN)` full value |
| --- | --- |
| ... | ... |

query_input: `SHR_4(11010100)` = 00001101.

#### Col_2 evidence
source: IN. derived check: NOT IN[b3..b1] against support-row OUT[b6..b4]. evidence target: support-row OUT.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... | ... |

The evidence checks offset +3 with wraparound: IN[b3..b1] lands at checked positions b6..b4. Since OUT shows the inverted slice, this table fixes the wraparound alignment but not the non-inverted polarity by itself. Materialize the aligned source for the next visible operation check:

Col_2 = `ROTL_3(IN)`

| row | Col_2 = `ROTL_3(IN)` full value |
| --- | --- |
| ... | ... |

query_input: `ROTL_3(11010100)` = 10100110.

#### Col_3 evidence
source: IN. derived check: NOT IN[b0] against support-row OUT[b7]. evidence target: support-row OUT.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... | ... |

fill-effect check: inverted shift-left-by-7 has fixed-one region b6..b0. evidence target: checked support-row OUT positions inside that region.

This table checks fixed-fill positions. `fixed-effect region` names the operation-implied region; `checked bit positions` names the support-row OUT positions actually checked in that row.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... |

The top-slice evidence checks offset +7: IN[b0] lands at OUT[b7] after inversion. The fixed-one-region evidence checks the low region produced by NOT after SHL_7. Together they give the inverted shift, so materialize:

Col_3 = `NOT_SHL_7(IN)`

| row | Col_3 = `NOT_SHL_7(IN)` full value |
| --- | --- |
| ... | ... |

query_input: `NOT_SHL_7(11010100)` = 11111111.

### Step_2
The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, and Col_3.
Operation sources: Col_1, Col_2, Col_3. OUT is evidence/check data only, not an operation source.

#### Col_4 evidence
Follow case:

condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_3`, `Col_2`, `expected OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... | ... |

Invert case:

condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_3`, `Col_2`, `NOT Col_2`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... | ... |

When Col_3 is 0, OUT follows Col_2. When Col_3 is 1, OUT follows NOT Col_2. That is XOR controlled by Col_3, so materialize:

Col_4 = `XOR(Col_2,Col_3)`

| row | Col_4 = `XOR(Col_2,Col_3)` full value |
| --- | --- |
| ... | ... |

query_input: `XOR(10100110,11111111)` = 01011001.

### Step_3
The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, Col_3, and Col_4.
Operation sources: Col_1, Col_2, Col_3, Col_4. OUT is evidence/check data only, not an operation source.

#### Col_5 evidence
Follow case:

condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_4`, `Col_1`, `expected OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... | ... |

Force-one case:

condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_4`, `Col_1`, `forced OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... | ... |

When Col_4 is 0, OUT follows Col_1. When Col_4 is 1, OUT is forced to 1. That is OR with Col_4, so materialize:

Col_5 = `OR(Col_1,Col_4)`

| row | Col_5 = `OR(Col_1,Col_4)` full value | OUT full value | status |
| --- | --- | --- | --- |
| ... | ... | ... | ... |

Col_5 matches support output OUT on every support row.

## Found formula

Col_1 = `SHR_4(IN)`
Col_2 = `ROTL_3(IN)`
Col_3 = `NOT_SHL_7(IN)`
Col_4 = `XOR(Col_2,Col_3)`
Col_5 = `OR(Col_1,Col_4)`

Full formula:

`OR(SHR_4(IN), XOR(ROTL_3(IN), NOT_SHL_7(IN)))`

## Formula replay

query_input = `11010100`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHR_4(IN)` | `SHR_4(11010100)` | `00001101` |
| Col_2 | `ROTL_3(IN)` | `ROTL_3(11010100)` | `10100110` |
| Col_3 | `NOT_SHL_7(IN)` | `NOT_SHL_7(11010100)` | `11111111` |
| Col_4 | `XOR(Col_2,Col_3)` | `XOR(10100110,11111111)` | `01011001` |
| Col_5 | `OR(Col_1,Col_4)` | `OR(00001101,01011001)` | `01011101` |

## Boxed answer
\boxed{01011101}
```

## Rendered Identifier Policy

Keep only the ids that help the reader follow the proof:

- `Step_N`: public proof phase marker.
- `Col_N`: public materialized intermediate column.
- `Row_N`: support-row label for tables.

Keep `candidate_M` internal by default. Per `nomenclature.md`, it is a valid step-local frontier candidate alias, but it is redundant in the natural fallback CoT when `Col_N = expression` is shown at the operation-hypothesis and materialization points. If validation still needs candidate coverage, validate the rendered `Col_N` plus expression inside the producing `Step_N` span rather than requiring `candidate_M` text.

Drop raw trace/evidence ids from rendered CoT:

- `PB_*`: replace with natural pattern-bundle language such as "paired visible patterns" or operation-specific language like "XOR signature".
- `VPO_*` and `IO_VPO_*`: replace with natural observation names such as "shifted-bit observation", "inverted shifted-bit observation", "conditional-follow pattern", "conditional-invert pattern", or "conditional force-one pattern".
- `CE_*`: replace with source-availability language such as "the needed source columns are now visible", or omit when redundant.
- `OI_*`: replace with "this supports Col_N = EXPRESSION" or "the operation hypothesis is Col_N = EXPRESSION".
- `PE_*`, `VE_*`, and `CMP_*`: replace with the actual public pattern/check summary, support-row materialization, or root support match statement.

If `candidate_M` ever appears in rendered prose, it must not be described as a rejected alternative, loser, or search branch. Under the current contract and implementation, each candidate is an on-formula frontier candidate within its `Step_N`.

## Evidence Grouping Policy

Render proof blocks around evidence groups, not around raw evidence ids.

Default local flow:

```text
visible trace -> Phase-13-visible observation -> operation hypothesis -> Col_N materialization -> operation-pattern validation -> computed query value
```

If one result column has multiple patterns, group those patterns before introducing the operation hypothesis:

```text
conditional follow + conditional invert -> XOR signature -> Col_N = XOR(...)
```

If one pattern supports multiple selected materializations in the same step, state the shared pattern once, then branch into each on-formula result column:

```text
shared conditional-follow pattern -> Col_A consequence -> Col_B consequence
```

Do not frame those branches as alternatives. They are selected materializations from the public column plan.

## Expanded Evidence Policy

Every operation hypothesis needs an expanded evidence packet before the `Col_N = expression` line.

The evidence packet must show:

- support-row ids
- visible source columns
- visible target column, usually support-row `OUT`
- normalized checked-position labels
- exact source-column/IN bit values
- exact evidence-target bits, usually `OUT bits`
- derived bit-value columns when different from raw source-column/IN bits, such as `NOT IN bits`
- match/mismatch status

Every step must distinguish operation sources from evidence targets. `IN` and prior visible `Col_N` columns can be operation sources. Support-row `OUT` can be inspected as evidence/check data, but it must never be described as an operation source.

Every evidence table must have a compact legend immediately before it. Any table that references a computed column must expose the expression in the table header whenever space permits; the legend must also name the expression-bearing source or condition columns. The legend must name:

- source expression(s), such as `Col_2 = ROTL_3(IN)`
- condition expression, when the table is conditional, such as `Col_3 = NOT_SHL_7(IN)`
- evidence target, usually support-row `OUT`
- the fact that `OUT` is evidence/check data only when the table could otherwise read like an operation using `OUT`

Global table-schema rule:

```text
If all bit-valued cells in an evidence row are read at the same bit positions, add `checked bit positions` immediately after `row`. Keep every computed column expression in its header, for example `Col_4 = XOR(Col_2,Col_3) bits`.

If source positions map to different checked target positions, do not use one shared positions column. Use explicit `source IN positions` and `checked OUT positions` columns.

Materialization and root-validation tables use full values, not checked positions.
```

Canonical evidence table order for same-position evidence:

```text
| row | checked bit positions | expression-bearing source / condition columns... | derived / expected / forced OUT bits | OUT bits | status |
```

Canonical evidence table order for movement evidence:

```text
| row | source IN positions | checked OUT positions | IN bits | derived IN bits when needed | OUT bits | status |
```

All support-output-related cells should be adjacent at the end of an evidence table, immediately before `status`. This keeps the proof natural: first show how the visible source is transformed, then compare the result with support output `OUT`. Do not put OUT bits before derived, expected, or forced source columns.

Normalize evidence slice labels everywhere. Prefer compact inclusive ranges where bits are contiguous, and add standalone bits only where gaps require them:

```text
b7..b5,b3..b2,b0
```

Use `positions` for bit-position columns and `bits` for bit-value columns. Do not use a bare `slice` header; it is ambiguous. Do not use bare `expected bits`, `forced bits`, or `derived bits`; say `expected OUT bits`, `forced OUT bits`, `NOT IN bits`, or `NOT Col_N bits`.

When checked positions are non-contiguous, preserve group boundaries in every bit cell with `/`. The number of bit groups must match the number of position groups:

```md
| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| Row_3 | b6..b4,b2..b0 | 111 / 111 | 110 / 100 | 001 / 011 | 001 / 011 | match |
```

For shift and rotation hypotheses, the offset must be explicit before materialization. The evidence label or operation-mapping sentence must say which source positions land in which checked OUT positions and by how much:

```md
Visible shifted-wrap slice: OUT[b6..b4] follows NOT IN[b3..b1] on every support row.
The evidence checks offset +3 with wraparound: IN[b3..b1] lands at checked positions b6..b4.
```

This is required so the proof explains why `ROTL_3(IN)` is selected rather than another shift/rotation.

When visible OUT is inverted relative to the moved IN slice, do not claim that the table proves non-inverted polarity. For example, `OUT[b6..b4] = NOT IN[b3..b1]` fixes the +3 wraparound alignment for `ROTL_3(IN)`, but it does not by itself prove non-inverted `ROTL_3(IN)` polarity. Render that case as an alignment table and materialize the aligned source for the next visible operation check.

For fixed-fill effects, avoid unexplained projection language. Use:

```md
fill-effect check: inverted shift-left-by-7 has fixed-one region b6..b0. evidence target: checked support-row OUT positions inside that region.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
```

`checked bit positions` means the exact bit positions being checked in support-row `OUT` for that row. The fixed-effect region explains where the expected fill bits came from. If a row checks non-contiguous positions, normalize the checked positions as `b6..b4,b2,b0`, and group the corresponding expected/OUT bits as `111 / 1 / 1`.

### Evidence Table Schemas By Family

Use the following schemas when rendering public CoT evidence.

#### Step_1 Unary: Same-Slice / Inverted Same-Slice

Use this only when source and checked positions are the same. Keep raw `IN` columns before `Col_N` exists; use expression-bearing `Col_N` headers only after materialization or in a post-materialization validation table.

```md
| row | checked bit positions | IN bits | OUT bits | status |
| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |
```

If a rendered table is explicitly validating an already materialized unary column, use:

```md
| row | checked bit positions | Col_1 = `NOT(IN)` bits | OUT bits | status |
```

#### Step_1 Unary: Shift / Rotate Movement

Use separate source and checked target positions because the source and result positions differ.

```md
| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
```

Render `SHL_n(IN)`, `SHR_n(IN)`, and `ROTL_n(IN)` with the non-inverted schema when OUT follows the moved IN bits. Render `NOT_SHL_n(IN)`, `NOT_SHR_n(IN)`, and `NOT_ROTL_n(IN)` with the inverted schema when OUT follows the inverted moved IN bits. If OUT is inverted but the planned materialization is non-inverted, state that the table is alignment-only.

#### Step_1 Unary: Fixed Fill / Constant Region

Use this for shift fill regions and inverted-shift fill regions.

```md
| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
```

`fixed-effect region` is the full region implied by the operation. `checked bit positions` is the visible support-row OUT subset checked in that row.

#### Materialization Tables

Materialization tables show full computed support-row values. They are not evidence-slice tables.

```md
| row | Col_1 = `SHR_4(IN)` full value |
| row | Col_4 = `XOR(Col_2,Col_3)` full value |
```

#### Step_2+ XOR Composition

Use two domain tables.

```md
| row | checked bit positions | condition Col_B = `...` bits | reference Col_A = `...` bits | expected OUT bits | OUT bits | status |
| row | checked bit positions | condition Col_B = `...` bits | reference Col_A = `...` bits | NOT Col_A bits | OUT bits | status |
```

For the concrete `01e395d0` Step_2 table, keep the exact expressions in the headers:

```md
| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |
| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
```

#### Step_2+ AND Composition

Use force-zero and follow-domain tables.

```md
| row | checked bit positions | condition Col_B = `...` bits | reference Col_A = `...` bits | forced OUT bits | OUT bits | status |
| row | checked bit positions | condition Col_B = `...` bits | reference Col_A = `...` bits | expected OUT bits | OUT bits | status |
```

`forced OUT bits` are all `0` in the force-zero domain. `expected OUT bits` equals the reference column bits in the follow domain.

For `AND(A,B)`, either source can play the force-zero condition. Prefer the source whose zero domain gives the most readable partition, but keep the headers expression-bearing so the role is explicit. For the concrete `780bf5c8` dry run, the selected formula is `AND(SHR_7(IN), NOT(IN))`, so `Col_1 = SHR_7(IN)` is the condition and `Col_2 = NOT(IN)` is the followed reference when `Col_1` is 1:

```md
| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | forced OUT bits | OUT bits | status |
| Row_2 | b7..b0 | 00000000 | 10111101 | 00000000 | 00000000 | match |
| Row_7 | b7..b1 | 0000000 | 0101000 | 0000000 | 0000000 | match |

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | expected OUT bits | OUT bits | status |
| Row_1 | b0 | 1 | 0 | 0 | 0 | match |
| Row_7 | b0 | 1 | 1 | 1 | 1 | match |
```

Rows may have different checked-position spans inside one domain. In `780bf5c8`, rows where `Col_1` is all zero can use `b7..b0` in the force-zero table. Rows where `Col_1[b0] = 1` use `b7..b1` in the force-zero table and a separate `b0` follow table. Do not pad the follow table with rows that have no follow-domain bits.

#### Step_2+ OR Composition

Use follow and force-one-domain tables.

```md
| row | checked bit positions | condition Col_B = `...` bits | reference Col_A = `...` bits | expected OUT bits | OUT bits | status |
| row | checked bit positions | condition Col_B = `...` bits | reference Col_A = `...` bits | forced OUT bits | OUT bits | status |
```

For the concrete `01e395d0` Step_3 table, keep the exact expressions in the headers:

```md
| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | expected OUT bits | OUT bits | status |
| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
```

#### Step_2+ CHOICE / MAJ Composition

`CHOICE` and `MAJ` are supported by lower-level evidence families, but the current Phase-13 visible OUT observation renderer emits detailed composition observations only for `XOR`, `AND`, and `OR`. These schemas are now required by the manual dry runs for `034fb629` and `0311b798`; implementation should add visible OUT export for them rather than treating them as theoretical future-only families.

For `CHOICE(selector,true_source,false_source)`, split by selector domain if possible:

```md
| row | checked bit positions | selector Col_S = `...` bits | true source Col_T = `...` bits | false source Col_F = `...` bits | selected operand bits | OUT bits | status |
```

For `MAJ(A,B,C)`, show the majority result explicitly:

```md
| row | checked bit positions | Col_A = `...` bits | Col_B = `...` bits | Col_C = `...` bits | majority OUT bits | OUT bits | status |
```

Do not require these schemas from the current renderer until the exporter provides Phase-13-valid visible OUT rows for them, but treat them as target acceptance criteria for the rewrite-fix implementation.

#### Root Validation

Root validation compares full support-row values, not slices.

```md
| row | Col_5 = `OR(Col_1,Col_4)` full value | OUT full value | status |
```

Row coverage policy:

- Direct unary observations should show all support rows for the checked relation, including mismatches.
- Conditional composition observations should show the rows/positions in the condition domain, not all support rows padded with `not applicable` rows.
- Conditional evidence must include mismatches inside the condition domain if any exist.
- Root validation must show all support rows.

Every operation introduction should include one compact operation-mapping sentence before the `Col_N = expression` line. Examples:

```md
A right shift by 4 moves IN[b5] into slice b1, so materialize:
Col_1 = `SHR_4(IN)`

When Col_3 is 0, OUT follows Col_2. When Col_3 is 1, OUT follows NOT Col_2. That is XOR controlled by Col_3, so materialize:
Col_4 = `XOR(Col_2,Col_3)`
```

For Step_2+ composition evidence, split visible sources into separate columns rather than using a generic "visible sources" column:

```md
| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
```

Forbidden as sole justification:

```md
A visible shifted-bit observation points to a wraparound alignment.
An inverted shifted-bit observation is visible.
The paired patterns have XOR shape.
```

Allowed only as compact labels before tables:

```md
Visible shifted-wrap slice: OUT[b6..b4] follows NOT IN[b3..b1].
Visible top-slice inversion: OUT[b7] follows NOT IN[b0].
```

Use prose sparingly. Prefer:

```md
#### Col_2 evidence
source: IN. derived check: NOT IN[b3..b1] against support-row OUT[b6..b4]. evidence target: support-row OUT.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
```

over explanatory paragraphs.

## Manual Dry-Run: `01e395d0`

A manual dry-run of the proposed presentation was written to:

```text
../manual_cot/manual-natural-cot-01e395d0.md
```

The dry-run keeps the same public support rows, query row `query_input`, selected materializations, support-row values, computed query values, and final answer from:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/compare-01e395d0/public/01e395d0/rendered_cot.md
```

The dry-run changes only presentation:

- no global `## Column plan`
- no raw pattern/evidence ids in final prose
- no `Target_Explaining_Bundle_*` candidate-self evidence in final prose
- no `Support computations:`, `Query_Row computation:`, `Operation-pattern validation result:`, or `Validation: computed=` audit labels
- each `Col_N = expression` appears after the Phase-13-visible observation that motivates it
- Step 2 and Step 3 use operation-signature language: paired follow/invert for XOR, paired follow/force-one for OR
- root support matching is folded into Step 3, then `## Found formula` and `## Formula replay` appear before the final boxed answer

### Dry-Run Findings

The evidence-group presentation works better than grouping all patterns, all hypotheses, and all materializations separately. For `01e395d0`, Step_1 has independent OUT-facing visible observations, so each visible observation should stay next to the selected materialization it motivates. Step_2 and Step_3 each have two linked composition patterns that jointly motivate one selected materialization, so those patterns should be grouped before the operation hypothesis.

`candidate_1` appears in Step 1, Step 2, and Step 3 in the structured payload. The dry-run confirms this is easy to misread in prose. The rendered CoT should therefore hide candidate aliases by default and use `Col_N = expression` as the public handle. Renderer and tests must not assume candidate numbers globally align with step numbers.

Dropped evidence ids make the prose substantially more natural, but they require validator changes. The validator must accept expanded semantic evidence packets instead of requiring raw ids like `PB_*`, `VPO_*`, or `IO_VPO_*`. Labels such as "OUT-facing shifted-bit observation" or "XOR signature" can help identify a table, but labels alone must not satisfy evidence coverage.

The current old render expands only the first Step_1 OUT-facing observation into a row-level check table. The other Step_1 observations are present only as compact summaries plus materialized support values. That is not sufficient. The manual dry-run now requires expanded OUT-facing evidence packets for `Col_2` and `Col_3` too; if current artifacts cannot provide them without `Target_Explaining_Bundle_*`, the reasoner/export layer must be fixed.

After aligning with Phase 13 and `nomenclature.md`, the manual CoT should describe these as visible observation or `pattern evidence view` tables. For Step_1, public observations must be OUT-facing or otherwise Phase-13-visible; they must not target the result column being introduced. For Step_2+ composition evidence, support output `OUT` can appear as the comparison target when the public evidence record explicitly compares visible source columns with support-row OUT.

For Step 2 and Step 3, natural operation-signature prose should avoid overclaiming exact row/bit coverage. The renderer should show the actual follow/invert or follow/force-one evidence rows first, then use one compact label such as "XOR shape" or "OR shape" before the materialization table. Root correctness is established by the Col_5-vs-OUT support table.

The computed query value is most readable when query-row source-column values are shown inline in later steps, for example `XOR(10100110,11111111) = 01011001` and `OR(00001101,01011001) = 01011101`. The renderer should have easy access to each source column's computed query value when rendering a materialization.

The term "root column" is accurate but slightly formal. The dry-run now prefers direct support-output wording such as "Col_5 matches support output OUT" while preserving `Col_5` as the public id.

The dry-run suggests a possible length issue: support rows, visible-observation tables, and all materialization tables can still become long for a small 8-row example. This may be acceptable for deterministic fallback, but the renderer should decide whether non-root materialization tables can be compact row-value lists while root validation remains a full comparison table.

Materialization table headers should include both the result column and expression, for example ``Col_1 = `SHR_4(IN)` `` in markdown. This makes the rendered CoT readable without printing `candidate_M`.

The updated manual dry-run uses compact labels plus tables for `Col_2` and `Col_3`. For `Col_2`, the visible evidence packet shows `OUT[b6..b4] = NOT IN[b3..b1]` on every support row, exposing the rotated IN slice and the later inversion need before `Col_2 = ROTL_3(IN)` is introduced. For `Col_3`, the packet shows top-bit inversion and low-bit one slices from support-row `OUT` before `Col_3 = NOT_SHL_7(IN)` is introduced.

The latest dry-run adds expressive but compact operation introductions. The operation line should not appear as a bare assertion; it should be preceded by the bit movement or boolean-case rule that the table showed. The same dry-run also adds `## Found formula` and `## Formula replay` before `## Boxed answer`, so the model sees both the support-row proof and the exact query-input computation.

## Manual Dry-Run: `780bf5c8`

A manual dry-run for a zero-heavy `AND` case was written to:

```text
../manual_cot/manual-natural-cot-780bf5c8.md
```

The fresh single-id reasoner export used for this dry run is:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/manual-780bf5c8-artifacts
```

The locked problem formula is:

```text
AND(SHR7(IN),NOT(IN))
```

The public display formula should be normalized to:

```text
AND(SHR_7(IN), NOT(IN))
```

The solver-derived query replay is:

```md
query_input = `00100001`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHR_7(IN)` | `SHR_7(00100001)` | `00000000` |
| Col_2 | `NOT(IN)` | `NOT(00100001)` | `11011110` |
| Col_3 | `AND(Col_1,Col_2)` | `AND(00000000,11011110)` | `00000000` |
```

The boxed answer section is:

```md
## Boxed answer

\boxed{00000000}
```

### Why This Case Matters

`780bf5c8` exposes an evidence-detector problem that is easy to miss in cleaner examples. `SHR_7(IN)` has a perfect fixed-fill clue in support-row `OUT`: high output positions `b7..b1` are all zero on every support row. But the only carried movement bit for `SHR_7(IN)` is result position `b0`, sourced from `IN[b7]`, and that relation is visible in support-row `OUT` on only 5 of 8 rows because the later `AND` masks it when `NOT(IN)[b0] = 0`.

The detector and renderer must therefore treat Step_1 unary evidence as a packet with multiple sub-evidence types, not as one scalar support score. A perfect fixed-fill region is not enough to claim the whole right shift is visibly proven.

Required interpretation:

- fixed-fill evidence can establish the fill region of a shift
- movement evidence establishes the carried source-to-result bit mapping
- inverted same-position evidence can establish a `NOT(IN)` operand clue
- later composition evidence can explain why some Step_1 unary probes are partial
- the renderer must explicitly label partial evidence rather than hiding mismatches

### Step_1 Detector Recommendation: Multi-Part Unary Evidence Packets

For each selected Step_1 unary materialization, the exporter should produce a renderer-ready unary evidence packet with typed subrecords. Each subrecord should include:

- evidence kind: `fixed_fill`, `movement`, `inverted_same_position`, `inverted_movement`, or `same_position`
- source expression, usually `IN`
- evidence target, usually support-row `OUT`
- source positions when the kind reads from `IN`
- checked OUT positions
- expected bit derivation, such as raw IN, NOT IN, fill zero, or fill one
- per-row bit values
- per-row status
- aggregate match count, for example `5/8`
- whether this subrecord is complete, partial, or alignment-only
- whether later composition validation is required before the operation can be claimed as established

For `780bf5c8`, `Col_1 = SHR_7(IN)` should not export only the best-looking fixed-fill clue. It should export both fixed-fill and movement subrecords:

```md
Visible fixed-fill clue: the high seven OUT bits are zero on every support row, which is consistent with a right shift by 7.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_2 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| ... | ... | ... | ... | ... | ... |
| Row_8 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
```

That table has `8/8` support for the fill region. It must be paired with the non-fill movement bit:

```md
Visible shifted-bit check: the only non-fill bit of `SHR_7(IN)` is result b0 from IN[b7]. Support-row OUT shows that relation on 5 of 8 rows. Keep the mismatches visible; the later AND table can make the masking role evident without adding calculations here.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | b0 | 1 | 0 | mismatch |
| Row_2 | b7 | b0 | 0 | 0 | match |
| Row_3 | b7 | b0 | 1 | 0 | mismatch |
| Row_4 | b7 | b0 | 0 | 0 | match |
| Row_5 | b7 | b0 | 1 | 0 | mismatch |
| Row_6 | b7 | b0 | 0 | 0 | match |
| Row_7 | b7 | b0 | 1 | 1 | match |
| Row_8 | b7 | b0 | 1 | 1 | match |
```

The natural operation introduction should say the evidence is mixed:

```md
The fixed-fill evidence is strong, but the moved b0 evidence is partial. The table does not establish the whole right shift by itself. Materialize this operand because later AND composition evidence can test its role:

Col_1 = `SHR_7(IN)`
```

The renderer must not say the support rows fully prove `SHR_7(IN)` from OUT alone.

### Step_1 Detector Recommendation: Partial Inverted Operand Evidence

`Col_2 = NOT(IN)` also has only partial public OUT-facing evidence before the `AND` is introduced. The strongest simple clue in the dry run is the low output bit:

```md
Visible complement clue: at the low output bit, OUT follows `NOT IN` on 6 of 8 support rows. The mismatches are exactly the kind of masking that a later AND can explain.

| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | 1 | 0 | 0 | match |
| Row_2 | b0 | 0 | 1 | 0 | mismatch |
| Row_3 | b0 | 1 | 0 | 0 | match |
| Row_4 | b0 | 1 | 0 | 0 | match |
| Row_5 | b0 | 1 | 0 | 0 | match |
| Row_6 | b0 | 0 | 1 | 0 | mismatch |
| Row_7 | b0 | 0 | 1 | 1 | match |
| Row_8 | b0 | 0 | 1 | 1 | match |
```

The detector should export this as `partial` or `weak_visible_support`, not as full formula evidence. The phrasing should be:

```md
This is partial visible support for the complement operand. The table does not establish the whole operation by itself. Materialize this operand because later AND composition evidence can test both the matches and the masked rows:

Col_2 = `NOT(IN)`
```

This distinction prevents the natural CoT from claiming a root unary formula when the true root is a composition.

### Step_2 Detector Recommendation: Natural AND Domain Export

Unlike the `MAJ` and `CHOICE` dry runs, `780bf5c8` uses a standard binary composition family that the current DTO can already expose as visible observations. The remaining problem is renderer shape: the fallback should render `AND` as force-zero/follow domains rather than old report-shaped observation ids.

For `AND(SHR_7(IN), NOT(IN))`, use `Col_1 = SHR_7(IN)` as the condition and `Col_2 = NOT(IN)` as the followed reference when the condition is 1.

Force-zero domain:

```md
source condition: Col_1 = `SHR_7(IN)` is 0. evidence target: support-row OUT.

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b1 | 0000000 | 0011110 | 0000000 | 0000000 | match |
| Row_2 | b7..b0 | 00000000 | 10111101 | 00000000 | 00000000 | match |
| Row_3 | b7..b1 | 0000000 | 0011101 | 0000000 | 0000000 | match |
| Row_4 | b7..b0 | 00000000 | 11010010 | 00000000 | 00000000 | match |
| Row_5 | b7..b1 | 0000000 | 0011000 | 0000000 | 0000000 | match |
| Row_6 | b7..b0 | 00000000 | 10010001 | 00000000 | 00000000 | match |
| Row_7 | b7..b1 | 0000000 | 0101000 | 0000000 | 0000000 | match |
| Row_8 | b7..b1 | 0000000 | 0100000 | 0000000 | 0000000 | match |
```

Follow domain:

```md
source condition: Col_1 = `SHR_7(IN)` is 1. evidence target: support-row OUT.

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | 1 | 0 | 0 | 0 | match |
| Row_3 | b0 | 1 | 0 | 0 | 0 | match |
| Row_5 | b0 | 1 | 0 | 0 | 0 | match |
| Row_7 | b0 | 1 | 1 | 1 | 1 | match |
| Row_8 | b0 | 1 | 1 | 1 | 1 | match |
```

This is the point where the Step_1 mismatches become understandable. `Row_1`, `Row_3`, and `Row_5` have `IN[b7] = 1`, so `SHR_7(IN)[b0] = 1`, but `NOT(IN)[b0] = 0`, so the final AND output at b0 is 0. The renderer should use the composition table to explain those earlier mismatches rather than suppressing them.

### Evidence-Selection Policy For Zero-Heavy Outputs

`780bf5c8` has support-row `OUT` full values that are mostly zero:

```md
| Row_1 | 11000011 | 00000000 |
| Row_2 | 01000010 | 00000000 |
| Row_3 | 11000101 | 00000000 |
| Row_4 | 00101101 | 00000000 |
| Row_5 | 11001111 | 00000000 |
| Row_6 | 01101110 | 00000000 |
| Row_7 | 10101110 | 00000001 |
| Row_8 | 10111110 | 00000001 |
```

Zero-heavy output makes some evidence packets look artificially strong. A detector that scores only match count could choose a fill-zero region or force-zero table and hide the crucial non-fill bit. The evidence-selection policy should therefore score and render packets by role as well as support count.

For Step_1 unary detectors, prefer a packet set that covers all semantic parts of the operation:

- for shifts: at least one fill-region packet and at least one carried-bit movement packet when both exist
- for inverted shifts: a fill-region packet and an inverted movement packet when both exist
- for rotations: movement/wraparound packets because rotations have no fill region
- for NOT: inverted same-position packets with value diversity when available
- for weak packets: preserve mismatches and aggregate support such as `5/8`, `6/8`, or `8/9`

For Step_2+ composition detectors, prefer packets that explain Step_1 weaknesses:

- `AND`: force-zero plus follow domains
- `OR`: follow plus force-one domains
- `XOR`: follow plus invert domains
- `CHOICE`: selector true-source plus false-source domains, or a full selector-split table with `selected operand bits`
- `MAJ`: consensus/majority table with `majority OUT bits`

### Concrete Export Fields Needed

A renderer-ready unary packet for `SHR_7(IN)` should contain enough structure to render without regex-invented arithmetic:

```json
{
  "column_id": "Col_1",
  "expression": "SHR_7(IN)",
  "evidence_target": "OUT",
  "packet_status": "partial_public_support",
  "subrecords": [
    {
      "kind": "fixed_fill",
      "fixed_effect_region": "SHR_7 high fill",
      "checked_bit_positions": "b7..b1",
      "expected_fill_bits": "0000000",
      "match_count": 8,
      "total_rows": 8
    },
    {
      "kind": "movement",
      "source_in_positions": "b7",
      "checked_out_positions": "b0",
      "match_count": 5,
      "total_rows": 8,
      "status": "partial_due_to_later_composition"
    }
  ]
}
```

This is illustrative, not a required JSON schema. The required property is semantic completeness: the renderer should receive row/position/bit data and support metadata, not infer the evidence table from the expression string alone.

### Tests Added By This Dry Run

When the rewrite implementation starts, `780bf5c8` should become a regression fixture alongside `01e395d0`, `0311b798`, and `034fb629`.

Assertions to add:

- the rendered CoT links to or matches the structure of `../manual_cot/manual-natural-cot-780bf5c8.md`
- no `## Column plan` appears
- no `Target_Explaining_Bundle_*` appears as public evidence
- `Col_1 = SHR_7(IN)` is not introduced before both fixed-fill and movement evidence are shown
- the `SHR_7(IN)` movement evidence keeps mismatches visible and labels the support as partial, not full
- `Col_2 = NOT(IN)` is not introduced before inverted same-position evidence is shown
- the `NOT(IN)` evidence keeps mismatches visible and labels the support as partial
- `AND(Col_1,Col_2)` is preceded by both force-zero and follow-domain evidence tables
- the force-zero table uses `forced OUT bits`
- the follow table uses `expected OUT bits`
- same-position composition tables put `checked bit positions` immediately after `row`
- materialization/root validation tables use expression-bearing `full value` headers
- the final replay computes `AND(00000000,11011110) = 00000000`
- exactly one final `\boxed{00000000}` appears

## Manual Dry-Run: `fa3cd146`

A manual dry-run for a deep normalized proof was written to:

```text
../manual_cot/manual-natural-cot-fa3cd146.md
```

The fresh single-id reasoner export used for this dry run is:

```text
references/tonghuikang/reasoners/bit_manipulation/.tmp/manual-fa3cd146-artifacts
```

The raw V7 formula in `reasoning/bit_manipulation/problems.jsonl` is:

```text
XOR(AND(OR(ROTL_1(IN),NOT(SHR_3(IN))),XOR(ROTL_4(IN),NOT(SHL_1(IN)))),SHR_3(IN))
```

The reasoner public column plan renders a normalized proof formula:

```text
XOR(XOR(SHL_1(IN),SHR_3(IN)),AND(NOT_ROTL_4(IN),OR(ROTL_1(IN),NOT_SHR_3(IN))))
```

The solver-derived query replay is:

```md
query_input = `00111000`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `NOT_ROTL_4(IN)` | `NOT_ROTL_4(00111000)` | `01111100` |
| Col_2 | `ROTL_1(IN)` | `ROTL_1(00111000)` | `01110000` |
| Col_3 | `NOT_SHR_3(IN)` | `NOT_SHR_3(00111000)` | `11111000` |
| Col_4 | `SHL_1(IN)` | `SHL_1(00111000)` | `01110000` |
| Col_5 | `SHR_3(IN)` | `SHR_3(00111000)` | `00000111` |
| Col_6 | `OR(Col_2,Col_3)` | `OR(01110000,11111000)` | `11111000` |
| Col_7 | `XOR(Col_4,Col_5)` | `XOR(01110000,00000111)` | `01110111` |
| Col_8 | `AND(Col_1,Col_6)` | `AND(01111100,11111000)` | `01111000` |
| Col_9 | `XOR(Col_7,Col_8)` | `XOR(01110111,01111000)` | `00001111` |
```

The boxed answer section is:

```md
## Boxed answer

\boxed{00001111}
```

### Why This Case Matters

`fa3cd146` exercises a deeper proof than the earlier dry runs. It has five Step_1 unary operands, two Step_2 binary compositions, one Step_3 intermediate `AND`, and one Step_4 root `XOR`. The old report-shaped fallback is especially hard to read for this case because it exposes all operations in `## Column plan`, restarts `candidate_1` numbering across steps, and shows many partial IO observations before the reader knows which columns will matter.

This case adds five implementation constraints:

- preserve formula provenance when the reasoner public proof formula differs structurally from the raw V7 formula
- allow grouped materialization tables for multi-operand steps
- keep weak Step_1 public evidence explicit instead of forcing all unary introductions to sound equally strong
- preserve distinct column identities even when two query-row values collide
- distinguish partial intermediate OUT-facing evidence from root full equality to OUT

### Formula Provenance Recommendation

The renderer should not silently replace the raw V7 formula with the public normalized proof formula. It should have enough metadata to say, internally or in debug-facing artifacts, that:

```text
raw V7 formula:
XOR(AND(OR(ROTL_1(IN),NOT(SHR_3(IN))),XOR(ROTL_4(IN),NOT(SHL_1(IN)))),SHR_3(IN))

reasoner public proof formula:
XOR(XOR(SHL_1(IN),SHR_3(IN)),AND(NOT_ROTL_4(IN),OR(ROTL_1(IN),NOT_SHR_3(IN))))
```

The public CoT can render only the proof formula, but export/debug artifacts should preserve a provenance bridge. Without that bridge, a reviewer cannot tell whether a structural difference is an intentional normalization, a formula-rewrite bug, or a stale artifact.

Acceptance implications:

- public final output should be internally consistent with its own `Col_N` formula replay
- debug export should preserve raw formula, public proof formula, and normalization status
- validation should check that the public proof formula replay yields the required final answer
- renderer tests should not compare only raw formula text when the reasoner intentionally normalizes the proof

### Grouped Materialization Recommendation

`fa3cd146` has five sibling Step_1 columns. One full materialization table per operand is technically valid but too verbose. The manual CoT uses one grouped table with expression-bearing `full value` headers:

```md
| row | Col_1 = `NOT_ROTL_4(IN)` full value | Col_2 = `ROTL_1(IN)` full value | Col_3 = `NOT_SHR_3(IN)` full value | Col_4 = `SHL_1(IN)` full value | Col_5 = `SHR_3(IN)` full value |
| --- | --- | --- | --- | --- | --- |
| Row_1 | 11000101 | 01000111 | 11101011 | 01000110 | 00010100 |
| Row_2 | 01001000 | 11110110 | 11110000 | 11110110 | 00001111 |
| Row_3 | 10111100 | 01101000 | 11111001 | 01101000 | 00000110 |
```

The renderer should allow grouped materialization when all columns are introduced in the same step and their evidence has already been shown. Constraints:

- every grouped column header must be expression-bearing
- every grouped column header must include `full value`
- the grouping must not hide individual operation introductions
- query replay still lists each column separately in dependency order
- root validation must remain separate and must include `OUT full value`

### Weak Step_1 Evidence Examples

The Step_1 public evidence is weaker than the internal formula evidence. The renderer must keep this difference visible.

`NOT_SHR_3(IN)` has only weak direct support before later composition:

```md
| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | NOT_SHR_3 high fill | b7 | 1 | 1 | match |
| Row_4 | NOT_SHR_3 high fill | b7 | 1 | 0 | mismatch |
| Row_7 | NOT_SHR_3 high fill | b7 | 1 | 0 | mismatch |

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b3 | b0 | 0 | 1 | 1 | match |
| Row_2 | b3 | b0 | 1 | 0 | 1 | mismatch |
| Row_6 | b3 | b0 | 1 | 0 | 1 | mismatch |
```

The intended wording is:

```md
Support status: weak public support, 5/8 for the selected fill bit and 4/8 for the moved inverted bit. Keep the mismatch rows visible and materialize this operand because later OR composition evidence can test its role:

Col_3 = `NOT_SHR_3(IN)`
```

`SHL_1(IN)` is even more dangerous because its fill-zero bit is mostly hidden by later composition:

```md
| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHL_1 low fill | b0 | 0 | 1 | mismatch |
| Row_3 | SHL_1 low fill | b0 | 0 | 0 | match |
| Row_7 | SHL_1 low fill | b0 | 0 | 0 | match |
```

This should not block the solver from materializing `SHL_1(IN)` when later XOR evidence validates the composition, but it must block the renderer from claiming that support-row OUT directly proves `SHL_1(IN)`.

### Duplicate Query-Value Recommendation

For query input `00111000`, two distinct Step_1 columns have the same query value:

```md
| Col_2 | `ROTL_1(IN)` | `ROTL_1(00111000)` | `01110000` |
| Col_4 | `SHL_1(IN)` | `SHL_1(00111000)` | `01110000` |
```

The support-row values differ, so these columns must not be merged or deduplicated by query value. Column identity must be based on expression/dependency, not query output.

Acceptance implications:

- renderer keeps both `Col_2` and `Col_4`
- replay includes both calculations even if values match on the query row
- evidence packets remain attached to the correct expression and column id
- tests should include an assertion that both `ROTL_1(IN)` and `SHL_1(IN)` appear in `fa3cd146`

### Reused Subexpression Recommendation

`SHR_3(IN)` appears both as a standalone operand (`Col_5`) and inside `NOT_SHR_3(IN)` (`Col_3`). The current public column plan does not derive `Col_3` from `Col_5`; both are Step_1 materializations from IN.

The renderer must not imply this dependency unless the DTO explicitly exports it:

```md
Col_3 = `NOT_SHR_3(IN)`
Col_5 = `SHR_3(IN)`
```

Two future implementation choices are valid, but they should not be mixed silently:

- keep both as independent Step_1 columns from IN and render them separately
- add a shared base column, for example `Col_5 = SHR_3(IN)`, then derive `Col_3 = NOT(Col_5)` if the solver/exporter explicitly supports that dependency

Until the second option is implemented, render the first option.

### Intermediate Composition Evidence Recommendation

Step_2 and Step_3 columns are not root columns. Their public visible observations are OUT-facing positions, but their materialized full values are not expected to equal full support-row OUT. The renderer must not attach `OUT full value` status to intermediate materializations.

Good intermediate materialization:

```md
Col_6 = `OR(Col_2,Col_3)`

| row | Col_6 = `OR(Col_2,Col_3)` full value |
| --- | --- |
| Row_1 | 11101111 |
| Row_2 | 11110110 |
```

Bad intermediate materialization:

```md
| row | Col_6 = `OR(Col_2,Col_3)` full value | OUT full value | status |
```

Only the root validation should compare full values against OUT:

```md
| row | Col_9 = `XOR(Col_7,Col_8)` full value | OUT full value | status |
```

### Partial Intermediate AND Export Gap

The current `fa3cd146` export exposes only a follow-domain public observation for `Col_8 = AND(Col_1,Col_6)`:

```md
| row | checked bit positions | Col_1 = `NOT_ROTL_4(IN)` bits | Col_6 = `OR(Col_2,Col_3)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7,b5,b3,b2,b0 | 10011 | 11111 | 10011 | 10011 | match |
| Row_2 | b2,b1 | 00 | 11 | 00 | 00 | match |
```

The force-zero family exists internally for `AND`, but this intermediate column does not currently export a renderer-ready force-zero public table. The renderer should say the visible evidence has a missing domain and that the table does not establish the whole AND operation by itself.

Implementation implication:

- export both `conditional_force_zero_pattern` and `conditional_follow_pattern` when both are Phase-13-visible
- if only one domain is visible against support-row OUT, include a structured `missing_visible_domains` or `materialization_rationale` field
- renderer phrasing should distinguish `visible clue for AND` from standalone AND validation

### Tests Added By This Dry Run

When the rewrite implementation starts, `fa3cd146` should become a deep-proof regression fixture.

Assertions to add:

- the rendered CoT links to or matches the structure of `../manual_cot/manual-natural-cot-fa3cd146.md`
- no `## Column plan` appears
- no `Target_Explaining_Bundle_*` appears as public evidence
- raw formula and public proof formula provenance are preserved in debug/export artifacts
- all nine columns `Col_1` through `Col_9` appear in dependency order
- grouped Step_1 materialization is allowed only with expression-bearing `full value` headers
- both `ROTL_1(IN)` and `SHL_1(IN)` appear even though their query values both equal `01110000`
- `NOT_SHR_3(IN)` weak evidence keeps mismatch rows visible and does not claim complete public support
- `SHL_1(IN)` fill-zero mismatches remain visible
- intermediate materialization tables for `Col_6`, `Col_7`, and `Col_8` do not compare full values to OUT
- root validation table for `Col_9` does compare `OUT full value`
- `Col_8 = AND(Col_1,Col_6)` either renders both AND domains or explicitly labels the missing force-zero public domain
- the final replay computes `XOR(01110111,01111000) = 00001111`
- exactly one final `\boxed{00001111}` appears

## Additional Manual Template-Test Fixtures

The newer manual CoT fixtures live beside the earlier dry runs and should be used as template stress tests:

- [`manual-natural-cot-ffce9e31.md`](../manual_cot/manual-natural-cot-ffce9e31.md): weak unary evidence that should introduce a materialized operand only for later composition testing.
- [`manual-natural-cot-ffa4e736.md`](../manual_cot/manual-natural-cot-ffa4e736.md): partial visible support where mismatch rows and support ratios must remain visible.
- [`manual-natural-cot-f5d096da.md`](../manual_cot/manual-natural-cot-f5d096da.md): compact-converted simple unary `ROTL_5(IN)` anchor with complete visible support and no composition caveat.
- [`manual-natural-cot-e98106b7.md`](../manual_cot/manual-natural-cot-e98106b7.md): Step_1 evidence masked by subsequent composition; renderer must not turn the visible clue into standalone proof.
- [`manual-natural-cot-d6f4e854.md`](../manual_cot/manual-natural-cot-d6f4e854.md): multi-part unary support where fill-region and movement evidence have different strengths.
- [`manual-natural-cot-567e3da4.md`](../manual_cot/manual-natural-cot-567e3da4.md): materialize-for-later wording plus replay-safe column identity.

Shared assertions for these fixtures:

- weak Step_1 tables state exactly what the visible facts show
- mismatch rows, support ratios, missing domains, and partial support statuses remain visible
- prose does not add calculations beyond shown evidence, materialization, or formula replay data
- partial Step_1 evidence is not upgraded into standalone proof
- the operation introduction uses materialized-operand wording when later or subsequent composition evidence is needed to test the operand's role

## Reasoner / Export Fix Plan

Renderer changes are not enough if the exported public evidence still lacks expanded Phase-13-visible packets.

Current code hazards:

- `dto.py` sets `visible_target_ref="OUT"` only for root columns and `Step_2`/`Step_3`, not for `Step_1`
- `patterns.py` falls back to `Target_Explaining_Bundle_*` for unary Step_1 observations when no visible target is passed
- `rewrite_input.py` synthesizes direct IO observations for unary expressions, but `_render_visible_io_observation()` expands only `SHR`/`SHL`, not `ROTL`/`ROTR`
- `NOT_SHL_7(IN)` currently hits an invalid/simple bit heuristic in the fallback renderer instead of rendering valid visible evidence positions
- unary evidence currently behaves like a single best-looking clue instead of a typed packet; `780bf5c8` shows why this is dangerous because `SHR_7(IN)` has perfect fixed-fill support but only partial carried-bit movement support
- weak Step_1 public support is not represented with explicit match-count metadata such as `5/8` or `6/8`
- existing binary `AND` visible observations are available, but fallback rendering still presents them as report records instead of natural force-zero/follow domains
- `CHOICE` and `MAJ` have lower-level evidence families but no Phase-13-visible renderer-ready OUT observation export
- deep normalized proofs such as `fa3cd146` can have a raw V7 formula that differs structurally from the reasoner public column plan; current rendered output does not explain that provenance
- multi-operand steps can produce too many separate materialization tables; renderer lacks an explicit grouped-materialization mode with expression-bearing `full value` headers
- query-row value collisions can occur for distinct expressions, such as `ROTL_1(IN)` and `SHL_1(IN)` both yielding `01110000` in `fa3cd146`; column identity must not be inferred from query value
- repeated subexpressions can appear both standalone and inside another unary expression, such as `SHR_3(IN)` and `NOT_SHR_3(IN)`; current output does not define whether shared bases should be factored or kept separate
- intermediate composition observations are OUT-facing partial clues, not full equality to OUT; renderer must not use root-validation table shapes for non-root materializations
- intermediate `AND` export can expose only one public domain, as in `fa3cd146` where follow evidence is visible but force-zero is not renderer-ready

Required reasoner/export changes:

- add Phase-13-valid unary OUT-facing observation extraction for Step_1
- support shifts, rotations, inverted shifts/rotations, NOT, and fill-region clues where they are visible against support-row `OUT`
- emit Step_1 unary evidence as typed packets, not one scalar observation; packet subrecords should distinguish `fixed_fill`, `movement`, `same_position`, `inverted_same_position`, and `inverted_movement`
- include aggregate support metadata on each packet/subrecord: match count, total comparable rows, mismatch row ids, mapping kind, value diversity where available, and a status such as `complete`, `partial`, `weak_visible_support`, or `alignment_only`
- for shift expressions, export both fixed-fill evidence and carried-bit movement evidence when both exist; do not let a perfect fill region hide weak movement evidence
- for `NOT(IN)`, export inverted same-position probes with explicit `NOT IN bits` and match counts
- emit structured row/position evidence for each selected Step_1 materialization before operation introduction
- quarantine candidate-self `Target_Explaining_Bundle_*` records as local structural/post-materialization audit data, not public CoT evidence
- update debug export so CoT-facing artifacts contain expanded visible evidence packets for every introduced `Col_N`
- export `AND` composition evidence in renderer-ready force-zero/follow domain form, with expression-bearing headers and `forced OUT bits` / `expected OUT bits`
- export `CHOICE` selector-split visible observations and `MAJ` consensus visible observations as first-class composition families
- preserve formula provenance fields for raw problem formula, reasoner-normalized public proof formula, and any rewrite/normalization status
- export enough dependency metadata to distinguish independent sibling columns from factored/shared subexpressions
- preserve column identity by `Col_N` plus expression/dependency; never merge columns solely because query-row computed values are equal
- add grouped materialization metadata or renderer guidance for steps with many sibling columns
- mark intermediate composition evidence as partial OUT-facing evidence unless the column is root or has explicit full-row OUT equality
- include visible-domain completeness metadata for composition families, for example whether `AND` has both force-zero and follow domains visible, or only one domain visible

Required renderer changes after export repair:

- consume structured `VisiblePatternObservation` row/position data instead of inventing raw `IO_VPO_*` labels
- render each evidence packet table-first
- fail validation when a `Col_N = expression` has only summary prose as justification
- render partial unary packets honestly, including mismatch rows and support ratios such as `5/8`
- render multi-part unary packets as multiple tables when one operation has multiple semantic evidence roles, for example `SHR_7(IN)` fixed-fill plus carried-bit movement
- render zero-heavy examples without overclaiming: a perfect fixed-fill table can support only the fill region, not the whole shift
- render existing `AND` visible observations as natural force-zero/follow tables before `Col_N = AND(...)`
- render `CHOICE` and `MAJ` from structured visible observation rows once export exists
- when public proof formula differs from raw formula, render the public proof formula consistently and keep the provenance bridge in debug/export artifacts
- allow grouped materialization tables for many sibling columns only after each grouped column has already received visible evidence and an operation introduction
- keep distinct columns separate when query values collide
- do not imply a dependency from `NOT_SHR_3(IN)` to `SHR_3(IN)` unless the DTO explicitly exports that dependency
- for intermediate columns, render expression-bearing full-value materialization tables without `OUT full value`; reserve `OUT full value` comparisons for root validation
- if a composition family has only partial public domains visible, say so before materializing the column

## Implementation Scope

### Contract

Update:

```text
references/tonghuikang/reasoners/bit_manipulation/plan/phased_implementation/contracts_rewrite_export_calibration.md
```

Replace the fixed report section order with proof-order requirements:

- `# Bit manipulation proof`
- `## Support rows`
- `## Query row`
- `## Formula Search`
- each `Step_N` renders visible state first
- visible observations appear before operation hypotheses
- operation hypotheses introduce materialized `Col_N` result columns
- materializations show support-row values and query-row computed values
- root materialization states support-row match before final answer
- `## Found formula` lists each `Col_N = expression` and the composed full formula
- `## Formula replay` recomputes every `Col_N` on `query_input` in dependency order
- raw pattern/evidence ids are omitted from final prose when represented by natural family/check summaries
- `## Boxed answer` contains exactly one boxed answer

Add an explicit rule:

```text
Fallback CoT must not render a global `## Column plan`, because it exposes operation hypotheses before their motivating observations.
```

### Renderer

Update:

```text
references/tonghuikang/reasoners/bit_manipulation/rewrite_input.py
```

Expected renderer changes:

- remove the `## Column plan` block from `render_deterministic_fallback()`
- rename `## Steps` to `## Formula Search`
- change visible observation rendering so observation lines do not include `Col_N = expression`
- render each materialization immediately after its motivating expanded Phase-13-visible evidence packet
- render expanded evidence packets before every `Col_N = expression`; summaries alone are not valid motivation
- render a compact source/condition/evidence-target legend immediately before every evidence table
- render expressions either in the legend immediately before each table or in the table header; materialization tables should keep expression-bearing headers
- state operation sources for each step and explicitly state that `OUT` is evidence/check data only, not an operation source
- order same-position evidence tables as `row`, `checked bit positions`, expression-bearing source/condition columns, expected/forced/derived OUT bits, `OUT bits`, and `status`
- order movement evidence tables as `row`, `source IN positions`, `checked OUT positions`, `IN bits`, optional derived bit-value columns such as `NOT IN bits`, `OUT bits`, and `status`
- render fixed-fill evidence with `fixed-effect region`, `checked bit positions`, `expected fill bits`, `OUT bits`, and `status`; when a shift also has carried movement bits, render those separately rather than implying the fill table proves the whole operation
- render partial Step_1 evidence with match counts and mismatch rows; do not hide mismatches before later composition validation explains them
- render weak Step_1 introductions with hypothesis language, for example `materialize the operand for later composition validation`, when public OUT-facing support is weak
- normalize bit-position labels to compact position groups, such as `b7..b5,b3..b2,b0`
- use `positions` for bit-position columns and `bits` for bit-value columns; reserve `full value` for materialization/root validation tables
- use `checked bit positions` plus `fixed-effect region` for non-contiguous fill-region evidence; do not use unexplained projection terminology
- state shift/rotation offset before materializing a shift/rotation column
- split Step_2+ condition/source/derived columns instead of using generic `visible sources`
- add one compact operation-mapping sentence before each `Col_N = expression`
- allow grouped materialization tables for steps with many sibling columns, provided every grouped column has an expression-bearing `full value` header and has already been introduced by evidence
- keep intermediate materialization tables separate from root validation; do not add `OUT full value` to non-root `Col_N` full-value tables
- keep columns separate when query-row values collide; never deduplicate by computed query value
- do not render implicit subexpression factoring unless the DTO explicitly exports the dependency
- ignore or quarantine stale candidate-self `Target_Explaining_Bundle_*` records when rendering public CoT evidence
- replace audit labels with proof-language sentences
- add `## Found formula` and `## Formula replay` after reasoning and before `## Boxed answer`
- keep required public ids inside the correct step spans for `validate_rendered_rewrite()`
- hide `candidate_M` in rendered CoT by default; validate `Col_N` plus expression coverage instead

### Validation

Likely keep `_validate_ordered_coverage()` unchanged if `### Step_N` headings remain.

Recheck these validation constraints after changing the renderer:

- every required `Step_N` appears in order
- every required `Col_N` appears inside its producing step span
- every required materialization is represented by its `Col_N` and expression inside its producing `Step_N` span
- raw evidence ids may be omitted if their expanded Phase-13-visible evidence packets appear before the final answer
- every operation hypothesis has expanded row/position/bit evidence before the `Col_N = expression` line
- every evidence table has a preceding legend with source expression(s), condition expression when applicable, and evidence target
- every `Step_N` states operation sources and that `OUT` is evidence/check data only
- every shift/rotation materialization has an explicit source-position to checked-output-position offset statement before `Col_N = expression`
- every shift with a visible fill region and visible carried bit distinguishes fixed-fill evidence from movement evidence
- every partial unary evidence packet exposes its support ratio and mismatch rows before later composition validation
- weak unary evidence introductions use hypothesis/validation language rather than proof-complete language
- same-position evidence tables include `checked bit positions` immediately after `row`
- movement evidence tables include both `source IN positions` and `checked OUT positions`
- evidence tables place support-output bit-value columns such as `expected OUT bits`, `forced OUT bits`, and `OUT bits` immediately before `status`
- non-contiguous checked positions preserve bit grouping with `/` in every corresponding bit cell
- fixed-fill evidence uses `fixed-effect region` and `checked bit positions` terminology rather than unexplained projection language
- zero-heavy examples such as `780bf5c8` do not allow perfect fixed-fill support to satisfy full unary operation evidence by itself
- deep normalized examples such as `fa3cd146` preserve raw-formula to public-proof-formula provenance in debug/export artifacts
- grouped materialization tables are valid only for sibling columns whose operation introductions already appeared
- duplicate query values do not merge columns or remove replay rows
- non-root materialization tables do not include `OUT full value` status columns
- root materialization/root validation tables do include `OUT full value` status columns
- materialization and root-validation tables use expression-bearing `full value` headers
- `## Found formula` appears after reasoning and before `## Formula replay`
- `## Formula replay` appears before `## Boxed answer` and recomputes every `Col_N` in dependency order with columns `column`, `expression`, `calculation`, and `value`
- stale candidate-self evidence must not satisfy visible-observation coverage
- exactly one boxed answer appears
- boxed answer is the last answer-like expression

### Tests

Update:

```text
references/tonghuikang/reasoners/bit_manipulation/tests/test_fallback_render.py
references/tonghuikang/reasoners/bit_manipulation/tests/test_debug_export.py
```

Replace report-shape expectations with logical ordering expectations.

Assertions to add or preserve:

- `## Column plan` is absent
- `Support computations:` is absent or no longer required
- `Validation: computed=` is absent or no longer required
- `Operation-pattern validation result:` is absent or no longer required
- raw pattern/evidence ids such as `PB_4`, `CE_1`, `VPO_1`, and `IO_VPO_4` are absent from rendered CoT prose
- support rows appear before query row
- query row appears before formula search
- the OUT-facing shifted-bit observation appears before `Col_1 = SHR_4(IN)`
- `Col_1 = SHR_4(IN)` appears after that OUT-facing observation
- `Col_1 = SHR_4(IN)` appears before computed query value `00001101`
- expanded OUT-facing row/position evidence appears before `Col_2 = ROTL_3(IN)`
- expanded OUT-facing row/position evidence appears before `Col_3 = NOT_SHL_7(IN)`
- expanded conditional follow/invert evidence appears before `Col_4 = XOR(Col_2,Col_3)`
- expanded conditional follow/force-one evidence appears before `Col_5 = OR(Col_1,Col_4)`
- Step_2+ evidence tables split condition/source/derived columns and do not use a generic `visible sources` column
- evidence position labels use compact normalized ranges, such as `b7..b5,b3..b2,b0`
- non-contiguous evidence rows preserve slash-separated bit groups, such as `001 / 011` for `b6..b4,b2..b0`
- evidence headers use `positions` and `bits`, not bare `slice`, `bit`, or `value`
- materialization/root-validation headers use `full value`, such as ``Col_5 = `OR(Col_1,Col_4)` full value``
- every evidence table has a source/condition/evidence-target legend immediately before it
- each step states that `OUT` is evidence/check data only, not an operation source
- shift/rotation evidence explicitly names the offset before `Col_N = expression`
- conditional composition evidence uses condition-domain rows/positions, while direct unary evidence and root validation show all support rows
- `780bf5c8` renders `SHR_7(IN)` with both fixed-fill evidence and carried-bit movement evidence before `Col_1 = SHR_7(IN)`
- `780bf5c8` keeps the `SHR_7(IN)` carried-bit mismatches visible and labels the movement evidence as partial rather than full support
- `780bf5c8` renders `NOT(IN)` with inverted same-position evidence before `Col_2 = NOT(IN)` and keeps its mismatches visible
- `780bf5c8` renders `AND(Col_1,Col_2)` with force-zero and follow-domain tables before `Col_3 = AND(Col_1,Col_2)`
- `780bf5c8` uses `forced OUT bits` for the AND force-zero domain and `expected OUT bits` for the AND follow domain
- `fa3cd146` keeps all nine public columns in dependency order from `Col_1` through `Col_9`
- `fa3cd146` preserves raw-formula to public-proof-formula provenance in debug/export artifacts
- `fa3cd146` allows grouped Step_1 materialization only with expression-bearing `full value` headers
- `fa3cd146` renders both `ROTL_1(IN)` and `SHL_1(IN)` even though both query computations equal `01110000`
- `fa3cd146` keeps weak Step_1 mismatches visible for `NOT_SHR_3(IN)` and `SHL_1(IN)`
- `fa3cd146` does not compare non-root `Col_6`, `Col_7`, or `Col_8` full values against `OUT full value`
- `fa3cd146` does compare root `Col_9 = XOR(Col_7,Col_8)` full values against `OUT full value`
- `fa3cd146` labels missing/partial public domains when `AND(Col_1,Col_6)` exposes only the follow domain
- `fa3cd146` final replay computes `XOR(01110111,01111000) = 00001111`
- root support match appears before `\boxed{01011101}`
- `## Formula Search` appears before `## Found formula`
- `## Found formula` appears before `## Formula replay`
- `## Formula replay` appears before `## Boxed answer`
- exactly one boxed answer remains

## Important Open Questions For Refinement

1. Should Step_1 render full OUT-facing pattern evidence view tables for every selected materialization when Phase-13 row/position evidence is available, or should long examples use capped evidence packets with omission metadata?
2. Candidate aliases are internal by default; rendered CoT should emphasize `Col_N` and expression unless a specific ambiguity requires a local `Candidate M` alias.
3. Should composition source-availability checks be mentioned naturally in the step text, or omitted when the materialized expression already makes source visibility obvious?
4. How much operation-specific explanation should be generated deterministically for XOR, OR, shifts, rotations, and negated shifts?
5. Should non-root materialization tables include support-row calculation columns, or should full explicit calculation be reserved for `## Formula replay` to control length?

## Minimal Acceptance Criteria

For `compare-01e395d0/public/01e395d0/rendered_cot.md`, the new fallback should satisfy:

- starts with support rows and the query row's `query_input`
- does not contain `## Column plan`
- does not render raw pattern/evidence ids such as `PB_*`, `CE_*`, `VPO_*`, `IO_VPO_*`, `OI_*`, `PE_*`, `VE_*`, or `CMP_*`
- does not render `Target_Explaining_Bundle_*` or candidate-self evidence as public CoT evidence
- does not name `Col_1 = SHR_4(IN)` before the OUT-facing shifted-bit observation that motivates it
- does not name `Col_2 = ROTL_3(IN)` before expanded OUT-facing evidence that motivates it
- does not name `Col_3 = NOT_SHL_7(IN)` before expanded OUT-facing evidence that motivates it
- does not name `Col_4 = XOR(Col_2,Col_3)` before expanded conditional follow/invert evidence that motivates it
- does not name `Col_5 = OR(Col_1,Col_4)` before expanded conditional follow/force-one evidence that motivates it
- same-position evidence tables put `checked bit positions` immediately after `row`
- movement evidence tables put `source IN positions` and `checked OUT positions` immediately after `row`
- evidence tables put OUT bit-value columns such as `expected OUT bits`, `forced OUT bits`, and `OUT bits` immediately before `status`
- evidence tables do not use a bare `slice` header
- non-contiguous evidence rows preserve slash-separated bit groups matching the checked position groups
- evidence tables normalize position labels and use `bits` rather than `value` headers
- materialization/root-validation tables use expression-bearing `full value` headers
- fixed-fill evidence uses `fixed-effect region` and `checked bit positions`, not ambiguous one-fill/projection language
- conditional composition tables use condition-domain rows/positions and include any mismatches in that domain
- operation introductions include one compact mapping sentence before each `Col_N = expression`
- includes `## Found formula` with the composed full formula
- includes `## Formula replay` with query-input recomputation for every `Col_N`
- does not render `candidate_M` unless needed, and never treats candidates as alternatives or rejected branches
- reads as sub-step proof flow, not a validation report
- still passes `validate_rendered_rewrite()`
- still has exactly one final `\boxed{01011101}`
