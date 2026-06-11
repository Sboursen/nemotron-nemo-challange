# Model CoT Template For Bit Manipulation

This is the canonical model output template for the bit-manipulation natural CoT renderer or LLM rewrite prompt. It describes the published proof response shape: the ordered markdown sections, allowed prose, evidence table schemas, materialization rules, formula replay rules, and final answer contract.

This is not a debug report, audit export, implementation plan, code-change checklist, or raw evidence dump. Manual CoT exemplar files should be pure CoT responses that follow this template.

## Scope

The natural CoT presents a public proof from the visible prompt state:

- support rows with visible `IN` and support-row `OUT`
- the query row's visible `query_input`
- step-local visible observations
- operation hypotheses introduced only after their visible evidence
- materialized public columns `Col_N`
- root support-output validation
- deterministic formula replay on `query_input`
- exactly one boxed final answer

The proof may use local public labels `Row_N`, `Step_N`, and `Col_N`. It must not expose private formula search machinery or artifact provenance.

## Non-Goals And Forbidden Published CoT Content

Manual and published CoT must not contain:

- problem id metadata
- raw formula source, raw/public formula provenance, or debug artifact paths
- DTO, export, renderer, fallback, function, class, or validation function names
- `Manual Run Notes`
- edge-case analysis sections
- code recommendations or implementation instructions
- `Target_Explaining_Bundle`
- candidate ids such as `candidate_1`
- `## Column plan`
- `## Target evaluation`
- private evidence ids, debug ids, raw node ids, or artifact-local identifiers

Use only public proof language. If raw formula provenance differs from the normalized public proof formula, preserve that outside pure CoT artifacts; do not discuss it in the manual or published CoT.

## Canonical Section Order

Use this exact section order and these exact headings.

```md
# Bit manipulation proof

## Support rows

## Query row

## Formula Search

### Step_N

#### Col_N evidence

#### Step_N materialization

## Found formula

## Formula replay

## Boxed answer
```

`#### Step_N materialization` is optional for single-column steps and required when materializing multiple sibling columns in one grouped table. For single-column steps, a materialization table may appear directly after the `Col_N = expression` line inside `#### Col_N evidence`.

Do not add extra top-level sections between these sections. Operation-family subheadings inside a `#### Col_N evidence` block are allowed only when they make a multi-domain evidence packet clearer, for example `#### Force-zero domain` and `#### Follow domain` in an `AND` block.

## Standard Step Declarations

Every step starts by declaring the visible trace and valid operation sources. A renderer may use either the verbose declaration form or the compact renderer profile. The compact profile is preferred for the deterministic fallback because it removes repeated prose while preserving the public proof contract.

For `Step_1`:

```md
The current visible trace has IN, support-row OUT, and query_input.
Operation source: IN. OUT is evidence/check data only, not an operation source.
```

For `Step_2+`, enumerate all columns visible before the step. Use `Operation sources:` plural when more than one source is visible.

```md
The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, and Col_3.
Operation sources: Col_1, Col_2, Col_3. OUT is evidence/check data only, not an operation source.
```

For long visible traces, use compact range wording only after `Col_1` through the last visible column are truly visible:

```md
The current visible trace has IN, support-row OUT, query_input, and Col_1 through Col_7.
Operation sources: Col_1, Col_6. OUT is evidence/check data only, not an operation source.
```

Do not include same-wave columns in the visible trace declaration. Columns become visible only after the step materialization.

## Compact Renderer Profile

The compact profile is the preferred low-token form for generated CoT. It reduces repeated prose but must not remove evidence rows, mismatch rows, support ratios, operation-source declarations, materialization values, formula replay rows, or the final boxed answer.

Use this normalized skeleton:

```md
# Bit manipulation proof

## Support rows

## Query row

## Formula Search

### Step_N
Trace: IN, support-row OUT, query_input[, Col_1..Col_K].
Sources: IN|Col_X[, Col_Y]. OUT is check data only.

#### Col_N evidence
Status: <complete|partial|weak|alignment-only|fill-only|polarity caveat>; <match summary>.
Legend: <one compact source/target sentence>.

<evidence table>

Mapping: <offset/fill/domain rule in one sentence>.
Rationale: <only when weak, partial, masked, alignment-only, or polarity caveat>.

Col_N = `<expression>`

#### Step_N materialization
<grouped full-value table when the step materializes multiple columns>

## Found formula

## Formula replay

## Boxed answer
```

Compact line meanings:

- `Trace:` replaces the verbose current-visible-trace sentence.
- `Sources:` replaces the verbose operation-source sentence and must still say that `OUT` is check data only.
- `Status:` records the evidence strength before the column is materialized.
- `Legend:` replaces repeated table-schema explanations. Do not repeat long descriptions such as "In each row..." when the table headers are clear.
- `Mapping:` states only the visible offset, fill rule, selector rule, majority rule, or composition domain rule needed to justify the table.
- `Rationale:` appears only when the evidence is limited and must explain why materialization is still allowed without upgrading the evidence claim.

Compact stock status phrases:

```md
Status: complete visible support; all checked rows match.
Status: partial visible support; materialize as a structured operand for later composition.
Status: weak visible support; this does not prove the unary operation alone.
Status: alignment-only; the rows fix movement/wraparound, not standalone polarity.
Status: polarity caveat; OUT shows the inverted slice, so only alignment is established here.
Status: fill-only support; carried source bits are not fully established here.
Mismatches are retained; later composition resolves the operand role.
Root check: Col_N matches OUT on all support rows.
```

Compact composition rule lines:

```md
Rule: condition 0 -> follow source; condition 1 -> invert source.
Rule: condition 0 -> force 0; condition 1 -> follow source.
Rule: condition 0 -> follow source; condition 1 -> force 1.
Rule: selector 1 -> true operand; selector 0 -> false operand.
Rule: output bit is 1 iff at least two source bits are 1.
```

Forbidden compacting behavior:

- Do not delete evidence rows just to save tokens.
- Do not hide mismatch rows or support ratios.
- Do not replace an evidence table with summary prose when row/position/bit evidence is available.
- Do not say `proves`, `establishes`, or `shows the operation` for weak, partial, fill-only, alignment-only, or polarity-caveat Step_1 evidence.
- Do not derive hidden arithmetic outside the shown evidence tables, materialization tables, and formula replay.

## General Evidence Rules

Every `Col_N = expression` line must be preceded by visible evidence. Summary-only prose is not enough.

Evidence tables must:

- show support-row ids
- name source expressions and evidence target in a compact legend
- show normalized bit positions
- show exact bit strings
- show `match` or `mismatch` status
- keep mismatches visible when support is partial or weak
- place support-output comparison columns immediately before `status`

Use `positions` for bit-position columns, `bits` for evidence bit cells, and `full value` for complete 8-bit materialization or root-validation columns.

For non-contiguous positions, preserve group boundaries in every bit cell with `/`:

```md
| Row_3 | b6..b4,b2..b0 | 111 / 111 | 110 / 100 | 001 / 011 | 001 / 011 | match |
```

Use public formula spelling everywhere, such as `SHR_7`, `ROTL_5`, and `NOT_SHR_3`.

## Step_1 Evidence Schemas

Step_1 tables use raw `IN` because no `Col_N` exists yet. A future `Col_N` may be named only after its evidence packet and operation-mapping sentence.

### Same-Position And Inverted Same-Position

Use when source and checked positions are the same.

Non-inverted schema:

```md
source: IN. evidence target: support-row OUT.

This table checks a same-position relation. `checked bit positions` names one shared bit-position scheme. `IN bits` and `OUT bits` are read at those same positions.

| row | checked bit positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- |
| Row_1 | b0 | 1 | 1 | match |
```

Inverted schema:

```md
source: IN. derived check: NOT IN against support-row OUT. evidence target: support-row OUT.

This table checks an inverted same-position relation. `checked bit positions` names one shared bit-position scheme. `IN bits`, `NOT IN bits`, and `OUT bits` are read or derived at those same positions.

| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | 1 | 0 | 0 | match |
```

If the support is partial, say so before materializing:

```md
This is partial visible support for the complement operand. The table does not establish the whole operation by itself. Materialize the operand as a structured column because later composition evidence can test this operand's role.

Col_2 = `NOT(IN)`
```

### Movement And Inverted Movement

Use when source `IN` positions differ from checked support-row `OUT` positions.

Non-inverted movement schema:

```md
source: IN. evidence target: support-row OUT.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5 | b1 | 1 | 1 | match |
```

Inverted movement schema:

```md
source: IN. derived check: NOT IN[b3..b1] against support-row OUT[b6..b4]. evidence target: support-row OUT.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |
```

Always state the offset before materialization:

```md
The checked offset is -4: IN[b5] lands at OUT[b1]. A right shift by 4 moves IN[b5] into checked position b1.

Col_1 = `SHR_4(IN)`
```

For rotations, say `with wraparound` when applicable. If support-row `OUT` follows inverted moved bits but the materialized column is non-inverted, state that the table fixes alignment but not non-inverted polarity by itself.

### Fixed-Fill

Use for operation-implied fill regions in shifts and inverted shifts.

```md
fill-effect check: `SHR_7(IN)` has a high zero-fill region. evidence target: checked support-row OUT positions inside that region.

This table checks fixed-fill positions. `fixed-effect region` names the operation-implied region; `checked bit positions` names the support-row OUT positions actually checked in that row.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
```

The fixed-fill table proves only the fill region. It does not prove the carried source bits unless movement evidence is also shown.

### Multi-Part Unary Packets For Shifts And Inverted Shifts

When a shift has both an operation-implied fill region and carried source bits, render a multi-part packet before materialization.

Required packet order:

1. fixed-fill subcheck, if visible
2. movement or inverted movement subcheck, if visible
3. support-strength sentence
4. operation-mapping sentence
5. `Col_N = expression`

Example support-strength sentence:

```md
The fixed-fill evidence is strong, but the moved b0 evidence is partial. Keep the mismatch rows visible and materialize the operand as a structured column because later AND composition evidence can test this operand's role.
```

For inverted shifts, pair fixed fill with inverted movement when available:

```md
Fixed-fill subcheck:

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | NOT_SHR_3 high fill | b7 | 1 | 1 | match |

Moved inverted-bit subcheck:

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b3 | b0 | 0 | 1 | 1 | match |
```

If either subcheck is weak, say `weak public support` or `partial visible support`; do not claim complete support from support-row `OUT` alone.

### Materialize For Later Composition Without Overclaiming

When Step_1 unary evidence is weak, partial, or masked by later composition, render exactly what the visible facts show. Do not upgrade partial Step_1 evidence into standalone proof. Keep mismatch rows and support ratios visible, then materialize the column only as a structured operand whose role can be tested by later or subsequent composition evidence.

Rules:

- state the visible clue, match ratio, and mismatch rows before `Col_N = expression`
- say `partial visible support`, `visible clue`, or `materialized operand` instead of proof-complete language
- state that the table does not establish the whole operation by itself when only a fill region, one bit, one polarity, or one composition domain is visible
- materialize because the next or subsequent composition step can test this operand's role
- prose may derive complementarity or further insight only from shown facts; do not add calculations that are not in the evidence table, materialization table, or formula replay

Examples:

```md
The low-bit complement table shows 6/8 partial visible support and leaves the mismatch rows visible. It is a visible clue for a complement operand, not standalone proof that OUT is `NOT(IN)`. Materialize the operand because the later AND composition can test this column's role:

Col_2 = `NOT(IN)`
```

```md
The fixed-fill rows support only the high fill region, while the carried b0 movement rows are partial. The table does not establish the whole right shift by itself. Materialize this operand because the subsequent composition evidence can test how the carried bit participates:

Col_1 = `SHR_7(IN)`
```

## Step_2+ Evidence Schemas

Step_2+ tables use already-visible `Col_N` columns. Headers should be expression-bearing whenever a computed column appears.

### XOR Follow And Invert

Use two domain tables. One table checks where the condition/source bit is `0` and output follows the reference. The other checks where the condition/source bit is `1` and output follows the inverse reference.

```md
Follow-domain evidence: where Col_3 is 0, support output OUT follows Col_2.

condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_3`, `Col_2`, `expected OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_3 | b7 | 0 | 0 | 0 | 0 | match |

Invert-domain evidence: where Col_3 is 1, support output OUT follows the inverse of Col_2 on the supported positions.

condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_3`, `Col_2`, `NOT Col_2`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b1 | 1111111 | 1110010 | 0001101 | 0001101 | match |
```

Operation sentence:

```md
When Col_3 is 0, OUT follows Col_2. When Col_3 is 1, OUT follows NOT Col_2. That is XOR controlled by Col_3, so materialize:

Col_4 = `XOR(Col_2,Col_3)`
```

### AND Force-Zero And Follow

Use force-zero and follow-domain tables.

```md
AND evidence has two visible domains: when Col_1 is 0, OUT is forced to 0; when Col_1 is 1, OUT follows Col_2.

source condition: Col_1 = `SHR_7(IN)` is 0. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `forced OUT bits`, and `OUT bits` are all read or derived at those same positions.

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_2 | b7..b0 | 00000000 | 10111101 | 00000000 | 00000000 | match |

source condition: Col_1 = `SHR_7(IN)` is 1. evidence target: support-row OUT.

In these rows, the checked positions are where Col_1 is 1, so AND should follow Col_2.

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_7 | b0 | 1 | 1 | 1 | 1 | match |
```

Operation sentence:

```md
That is an AND operation, so materialize:

Col_3 = `AND(Col_1,Col_2)`
```

### OR Follow And Force-One

Use follow and force-one-domain tables.

```md
Follow-domain evidence: where Col_4 is 0, support output OUT follows Col_1.

condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b5,b2,b0 | 000 / 0 / 0 | 000 / 0 / 1 | 000 / 0 / 1 | 000 / 0 / 1 | match |

Force-one-domain evidence: where Col_4 is 1, support output OUT is forced to 1 on the supported positions.

condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_2 | b7,b4..b1 | 1 / 1111 | 0 / 0001 | 1 / 1111 | 1 / 1111 | match |
```

Operation sentence:

```md
When Col_4 is 0, OUT follows Col_1. When Col_4 is 1, OUT is forced to 1. That is OR with Col_4, so materialize:

Col_5 = `OR(Col_1,Col_4)`
```

### MAJ Majority

Use one majority table over shared checked positions.

```md
Majority evidence: support output OUT equals the bitwise majority of Col_1, Col_2, and Col_3 on every checked support-row bit.

sources: Col_1 = `SHL_3(IN)`, Col_2 = `SHR_4(IN)`, Col_3 = `ROTL_5(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `Col_3`, `majority OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_1 = `SHL_3(IN)` bits | Col_2 = `SHR_4(IN)` bits | Col_3 = `ROTL_5(IN)` bits | majority OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 10101000 | 00001101 | 10111010 | 10101000 | 10101000 | match |
```

Operation sentence:

```md
When at least two source bits are 1, OUT has bit 1; when at least two source bits are 0, OUT has bit 0. That is a bitwise majority operation, so materialize:

Col_4 = `MAJ(Col_1,Col_2,Col_3)`
```

### CHOICE Selector Split

Use one selector-split table when the selector, true operand, and false operand can be shown together.

```md
Selector-split evidence: support output OUT equals the bitwise value selected by Col_1. Where Col_1 has bit 1, OUT follows Col_2; where Col_1 has bit 0, OUT follows Col_3.

sources: Col_1 = `ROTL_2(IN)` as selector, Col_2 = `ROTL_5(IN)` as true source, Col_3 = `SHR_3(IN)` as false source. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `Col_3`, `selected operand bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_1 = `ROTL_2(IN)` selector bits | Col_2 = `ROTL_5(IN)` true operand bits | Col_3 = `SHR_3(IN)` false operand bits | selected operand bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 00110100 | 10100001 | 00000001 | 00100001 | 00100001 | match |
```

Operation sentence:

```md
That is a bitwise selector operation, so materialize:

Col_4 = `CHOICE(Col_1,Col_2,Col_3)`
```

## Materialization Rules

Materialization tables show complete support-row values. They are not evidence-position tables.

Use expression-bearing `full value` headers:

```md
| row | Col_4 = `XOR(Col_2,Col_3)` full value |
| --- | --- |
| Row_1 | 00011010 |
```

Rules:

- materialize only after evidence and the operation-mapping sentence
- use one materialization block at the end of each step
- if the step has one column, the block may appear inside that column's evidence section
- if the step has multiple sibling columns, use one grouped `#### Step_N materialization` block after all sibling evidence sections
- grouped materialization must include every sibling column as an expression-bearing `full value` header
- grouped materialization must not hide individual evidence packets or `Col_N = expression` introductions
- non-root materializations must not compare full values to support-row `OUT`
- root validation must compare to support-row `OUT` with headers `OUT full value` and `status`

Grouped sibling example:

```md
#### Step_1 materialization

Materializing the Step_1 columns on the support rows gives:

| row | Col_1 = `NOT_ROTL_4(IN)` full value | Col_2 = `ROTL_1(IN)` full value | Col_3 = `NOT_SHR_3(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 11000101 | 01000111 | 11101011 |
```

Root validation example:

```md
| row | Col_9 = `XOR(Col_7,Col_8)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 10010111 | 10010111 | match |
```

If grouped steps need query computations before final formula replay, use a compact query computations table after the support materialization block:

```md
Query computations for this step:

| column | calculation | value |
| --- | --- | --- |
| Col_1 | `NOT_ROTL_4(00111000)` | `01111100` |
| Col_2 | `ROTL_1(00111000)` | `01110000` |
```

Do not use this table to replace `## Formula replay`; replay remains mandatory and complete.

## Found Formula Rules

After the formula search, list every public column in order and then the full normalized formula.

Use `Full formula:`, not `Public proof formula:`.

```md
## Found formula

Col_1 = `SHR_4(IN)`
Col_2 = `ROTL_3(IN)`
Col_3 = `NOT_SHL_7(IN)`
Col_4 = `XOR(Col_2,Col_3)`
Col_5 = `OR(Col_1,Col_4)`

Full formula:

`OR(SHR_4(IN), XOR(ROTL_3(IN), NOT_SHL_7(IN)))`
```

## Formula Replay Rules

Formula replay is the final deterministic computation on `query_input`.

Rules:

- replay all columns in order
- keep distinct columns even if query values collide
- do not merge columns by value
- do not imply subexpression dependencies unless represented in the public column sequence
- use columns `column`, `expression`, `calculation`, and `value`
- calculate from the query input and prior replay values only
- do not compare query-row output to support-row `OUT`
- place exactly one boxed answer in `## Boxed answer`

Example:

```md
## Formula replay

query_input = `00111000`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `NOT_ROTL_4(IN)` | `NOT_ROTL_4(00111000)` | `01111100` |
| Col_2 | `ROTL_1(IN)` | `ROTL_1(00111000)` | `01110000` |
| Col_4 | `SHL_1(IN)` | `SHL_1(00111000)` | `01110000` |
```

If `Col_2` and `Col_4` both compute to `01110000`, both rows must remain because they are distinct expressions and distinct proof columns.

Final answer section:

```md
## Boxed answer

\boxed{00001111}
```

There must be exactly one authoritative boxed answer in the entire CoT.

## Normalization And Nomenclature Rules

Use these exact terms in table headers and prose:

- `checked bit positions`
- `source IN positions`
- `checked OUT positions`
- `expected OUT bits`
- `forced OUT bits`
- `majority OUT bits`
- `selected operand bits`
- `OUT bits`
- `full value`

Use public formula spelling:

- `SHR_7`, not `SHR7`
- `ROTL_5`, not `ROTL5`
- `NOT_SHR_3`, not `NOT(SHR_3(...))` when the public proof column is fused

Negative terminology guidance: do not use stale headers or phrases such as `source slice`, `checked OUT slice`, bare `expected bits`, bare `forced bits`, `OUT value`, `selected source bits`, or bare `majority bits` in active CoT prose or tables.

## Problem-Family Coverage Map

Use the manual exemplars as coverage anchors for this template:

- [`manual-natural-cot-01e395d0.md`](../manual_cot/manual-natural-cot-01e395d0.md): XOR then OR, `ROTL` polarity caveat, and grouped Step_1 materialization.
- [`manual-natural-cot-0311b798.md`](../manual_cot/manual-natural-cot-0311b798.md): `MAJ` majority evidence and root validation.
- [`manual-natural-cot-034fb629.md`](../manual_cot/manual-natural-cot-034fb629.md): `CHOICE` selector split with selected operand evidence.
- [`manual-natural-cot-780bf5c8.md`](../manual_cot/manual-natural-cot-780bf5c8.md): `SHR` fixed-fill plus movement, partial `NOT` evidence, materialize-for-later wording, and `AND` force/follow domains.
- [`manual-natural-cot-fa3cd146.md`](../manual_cot/manual-natural-cot-fa3cd146.md): deep normalized proof, grouped Step_1 materialization, weak Step_1 evidence, duplicate query values, reused subexpression caution, and non-root versus root validation distinction.
- [`manual-natural-cot-ffce9e31.md`](../manual_cot/manual-natural-cot-ffce9e31.md): materialized operand wording for weak unary support and subsequent composition evidence.
- [`manual-natural-cot-ffa4e736.md`](../manual_cot/manual-natural-cot-ffa4e736.md): partial visible support with visible mismatch rows and ratio-preserving prose.
- [`manual-natural-cot-f5d096da.md`](../manual_cot/manual-natural-cot-f5d096da.md): compact-converted simple unary `ROTL` anchor where the template should not add unnecessary composition language.
- [`manual-natural-cot-e98106b7.md`](../manual_cot/manual-natural-cot-e98106b7.md): masked Step_1 unary evidence that must not be promoted to standalone proof.
- [`manual-natural-cot-d6f4e854.md`](../manual_cot/manual-natural-cot-d6f4e854.md): multi-part unary evidence with fill/movement support split across visible clues.
- [`manual-natural-cot-567e3da4.md`](../manual_cot/manual-natural-cot-567e3da4.md): later-composition dependency wording and replay-safe materialization.

## Acceptance Checklist

A generated natural CoT is acceptable when all of these are true:

- starts with `# Bit manipulation proof`
- uses the canonical section order exactly
- has no problem id metadata or debug artifact provenance
- has no raw formula source/provenance in pure CoT
- has no DTO/export/renderer/fallback/function names
- has no `Manual Run Notes`, edge-case sections, or code recommendations
- has no `Target_Explaining_Bundle`, candidate ids, `## Column plan`, or `## Target evaluation`
- each `Step_N` starts with the standard visible-trace and operation-source declarations
- every `Col_N = expression` appears after visible evidence for that column
- Step_1 evidence uses `IN` and support-row `OUT`, not future columns
- Step_2+ evidence uses only prior visible columns as operation sources
- movement tables use `source IN positions` and `checked OUT positions`
- same-position tables use `checked bit positions`
- fixed-fill tables use `fixed-effect region`, `checked bit positions`, `expected fill bits`, `OUT bits`, and `status`
- composition tables use expression-bearing source headers and the approved family schemas
- partial or weak evidence keeps mismatch rows visible and is phrased as partial or weak
- weak or masked Step_1 evidence uses materialize-for-later wording and does not upgrade partial evidence into standalone proof
- materialization tables use expression-bearing `full value` headers
- grouped materialization appears only after all sibling evidence has appeared
- non-root materialization tables do not include `OUT full value` or `status` comparisons to support-row `OUT`
- root validation includes `OUT full value` and `status`
- `## Found formula` lists all columns and uses `Full formula:`
- `## Formula replay` replays every column in order on `query_input`
- duplicate query values do not merge distinct columns
- replay does not imply dependencies that are not represented by the public column sequence
- `## Boxed answer` contains exactly one boxed answer
- active CoT terminology uses the normalized public terms listed above
