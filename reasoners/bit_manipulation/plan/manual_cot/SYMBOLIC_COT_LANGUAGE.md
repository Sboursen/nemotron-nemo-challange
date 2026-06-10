# Symbolic CoT Language

This document defines the normalized symbolic language for
`manual-symbolic-cot-*.md` golden anchor variants.

The symbolic anchors are still public markdown CoTs. They are not DTOs, schemas,
YAML, debug reports, renderer payloads, or private artifacts. They preserve the
same public proof skeleton and evidence tables as the natural anchors while
normalizing proof lines into compact symbolic records.

## Preservation Rules

- Preserve support rows, query row, row order, binary values, bit-position labels,
  group separators, formulas, materialized values, replay values, table headers,
  table rows, match/mismatch statuses, support ratios, and boxed answers unless a
  conversion explicitly records a source-anchor inconsistency.
- Preserve exactly one boxed answer.
- For every evidence table, put the table before its symbolic evidence block.
  The table is the observed public fact; the following proof lines classify that
  table.
- Preserve support-row `OUT` as check/evidence data only. It is never an
  operation source.
- Preserve weak, partial, alignment-only, polarity, fixed-fill, selected-slice,
  derived-column, and composition-masked caveats as explicit flags.
- Do not introduce problem ids, hidden query-row answers, raw evidence ids,
  candidate ids, private formula provenance, debug labels, or artifact metadata.

## Section Skeleton

Keep this public markdown section order:

```text
# Bit manipulation proof
## Support rows
## Query row
## Formula Search
### Step_<number>
#### Col_<number> evidence
## Found formula
## Formula replay
## Final answer
### Boxed answer
```

Final answer sections must not repeat the answer in multiple symbolic records.
Use only:

```text
## Final answer

### Boxed answer

\boxed{00111001}
```

## Names

Use these normalized names in proof lines:

```text
IN
OUT
query_input
Row_1
Col_1
SHL_3(IN)
SHR_4(IN)
ROTL_5(IN)
ROTR_2(IN)
NOT(IN)
NOT_SHL_7(IN)
NOT_SHR_3(IN)
NOT_ROTL_4(IN)
XOR(Col_2,Col_3)
OR(Col_1,Col_4)
AND(Col_1,Col_2)
CHOICE(Col_1,Col_2,Col_3)
MAJ(Col_1,Col_2,Col_3)
bit_7..bit_0
```

Use `Col_<number>` everywhere outside preserved row ids. Do not use
`column_<number>`, `Column_<number>`, or the lowercase column prefix in symbolic anchors.

Use `IN` for support-row inputs and operation input expressions. Use `OUT` for
support-row outputs. `query_input` remains the query-row field name.

Use the operation names used by the bit-manipulation code and source anchors:
`SHL`, `SHR`, `ROTL`, `ROTR`, `NOT`, `NOT_SHL`, `NOT_SHR`, `NOT_ROTL`,
`NOT_ROTR`, `XOR`, `OR`, `AND`, `CHOICE`, and `MAJ`.

## Allowed Proof Keys

Use these keys for proof lines around tables:

```text
visible:
sources:
policy:
evidence:
source:
target:
check:
read_rule:
infer:
caveat_flags:
decision:
materialize:
validate:
replay:
audit_note:
```

Do not use duplicated final-answer proof-key records. The boxed answer subsection
is the final answer.

## Step Context

```text
visible: IN,OUT,query_input,Col_1,Col_2
sources: IN
policy: OUT_check_only; OUT_not_operation_source
```

For later composition steps:

```text
visible: IN,OUT,query_input,Col_1,Col_2,Col_3
sources: Col_1,Col_2,Col_3
policy: OUT_check_only; OUT_not_operation_source
```

For derived-column materialization checks:

```text
policy: derived_Col_check; OUT_not_operation_source
```

Derived-column checks are allowed only when the table target is an explicitly
materialized intermediate column such as `Col_1`, not support-row `OUT`. A
semantic comparator must treat `target=Col_N` plus
`caveat_flags: [derived_Col_check_not_OUT_check]` as a materialization proof,
then require a later composition or root validation row to connect that column
back to support-row `OUT`.

## Movement Evidence

```text
| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5 | b1 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_5,target=OUT,target_bits=bit_1,matches=7/8)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=-4,wraparound=false,inverted=false)
infer: movement(offset=-4,wraparound=false,support=7/8)
caveat_flags: [partial_support,row_mismatch,visible_positions_only]
decision: `SHR_4(IN)`
materialize: Col_1 := `SHR_4(IN)`
```

For inverted movement, use `check: inverted_movement` and
`inverted=true` in `read_rule`.

## Fixed-Fill Evidence

Fixed-fill bits are operation-implied constants, not values copied from `IN`.
The legal operation source still remains `IN` for Step 1.

```text
| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b6..b0 | b4..b0 | 11111 | 11111 | match |

evidence: fixed_fill(operation=NOT_SHL_7(IN),fill_region=bit_6..bit_0,fill_value=1,matches=8/8)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_6..bit_0,checked_positions=visible_table_positions,fill_value=1)
infer: fixed_fill(fill_region=bit_6..bit_0,fill_value=1,support=8/8)
caveat_flags: [visible_positions_only,composition_dependent]
decision: `NOT_SHL_7(IN)`
materialize: Col_3 := `NOT_SHL_7(IN)`
```

Fixed-fill rules:

```text
SHL_k(IN): low fill bits = 0
SHR_k(IN): high fill bits = 0
NOT_SHL_k(IN): low fill bits = 1
NOT_SHR_k(IN): high fill bits = 1
```

If final `OUT` is composition-masked, add:

```text
caveat_flags: [composition_masked_fixed_fill,not_standalone_output_proof]
```

## Composition Domains

Exclusive-or:

```text
| row | checked bit positions | Col_3 bits | Col_2 bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | 0 | 0 | 0 | 0 | match |

evidence: domain(operation=XOR,control=Col_3,condition=0,result=follows,source=Col_2,target=OUT,matches=3/3)
source: Col_2,Col_3
target: OUT
check: XOR_follow

| row | checked bit positions | Col_3 bits | Col_2 bits | NOT Col_2 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_2 | b7..b0 | 11111111 | 01100001 | 10011110 | 10011110 | match |

evidence: domain(operation=XOR,control=Col_3,condition=1,result=inverts,source=Col_2,target=OUT,matches=8/8)
check: XOR_invert

infer: domains(operation=XOR,follow_domain=true,invert_domain=true)
decision: `XOR(Col_2,Col_3)`
materialize: Col_4 := `XOR(Col_2,Col_3)`
```

Inclusive-or:

```text
| row | checked bit positions | Col_4 bits | Col_1 bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 00000000 | 00001101 | 00001101 | 00001101 | match |

evidence: domain(operation=OR,control=Col_4,condition=0,result=follows,source=Col_1,target=OUT,matches=8/8)
check: OR_follow

| row | checked bit positions | Col_4 bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_2 | b7..b0 | 11111111 | 11111111 | 11111111 | match |

evidence: domain(operation=OR,control=Col_4,condition=1,result=forced_to_1,target=OUT,matches=8/8)
check: OR_force_one

infer: domains(operation=OR,follow_domain=true,force_one_domain=true)
decision: `OR(Col_1,Col_4)`
materialize: Col_5 := `OR(Col_1,Col_4)`
```

Bitwise-and:

```text
| row | checked bit positions | Col_2 bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 00000000 | 00000000 | 00000000 | match |

evidence: domain(operation=AND,control=Col_2,condition=0,result=forced_to_0,target=OUT,matches=8/8)
check: AND_force_zero

| row | checked bit positions | Col_2 bits | Col_1 bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_2 | b7..b0 | 11111111 | 10101010 | 10101010 | 10101010 | match |

evidence: domain(operation=AND,control=Col_2,condition=1,result=follows,source=Col_1,target=OUT,matches=8/8)
check: AND_follow

infer: domains(operation=AND,force_zero_domain=true,follow_domain=true)
decision: `AND(Col_1,Col_2)`
materialize: Col_3 := `AND(Col_1,Col_2)`
```

Choice:

```text
| row | checked bit positions | Col_1 selector bits | Col_2 true operand bits | Col_3 false operand bits | selected operand bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 00110100 | 10100001 | 00000001 | 00100001 | 00100001 | match |

evidence: selector_domain(operation=CHOICE,selector=Col_1,selector_one_source=Col_2,selector_zero_source=Col_3,target=OUT,matches=10/10)
source: selector=Col_1; true_source=Col_2; false_source=Col_3
target: OUT
check: CHOICE_selector
infer: selector_split(matches=10/10)
decision: `CHOICE(Col_1,Col_2,Col_3)`
materialize: Col_4 := `CHOICE(Col_1,Col_2,Col_3)`
```

Majority:

```text
| row | checked bit positions | Col_1 bits | Col_2 bits | Col_3 bits | MAJ OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 00110000 | 00000110 | 11001100 | 00000100 | 00000100 | match |

evidence: majority_domain(operation=MAJ,sources=Col_1,Col_2,Col_3,target=OUT,matches=7/7)
source: Col_1,Col_2,Col_3
target: OUT
check: MAJ
infer: MAJ(threshold=2_of_3,support=7/7)
decision: `MAJ(Col_1,Col_2,Col_3)`
materialize: Col_4 := `MAJ(Col_1,Col_2,Col_3)`
```

## Caveat Flags

Use `caveat_flags` instead of prose caveats:

```text
[none]
[partial_support]
[weak_support]
[row_mismatch]
[visible_positions_only]
[selected_positions_only]
[alignment_only]
[polarity_not_established]
[composition_dependent]
[composition_masked_fixed_fill]
[derived_Col_check_not_OUT_check]
[not_standalone_output_proof]
[intermediate_column_not_required_to_match_output]
[missing_force_zero_domain]
[missing_force_one_domain]
[missing_follow_domain]
[source_anchor_count_inconsistency]
[root_validation_resolves_operand_caveats]
```

Use `intermediate_column_not_required_to_match_output` as the canonical spelling.
Do not use the older mixed-case spelling
`intermediate_Col_not_required_to_match_OUT` in symbolic anchors or comparator
expectations.

For selected-slice composition evidence, `selected_positions_only` means the
table proves only the listed bit positions for that intermediate operation. A
comparator must not require full-width intermediate-domain proof from such a
table, and a renderer must not describe it as full-width support. Full-output
claims are allowed only at an explicit root validation such as
`validate: root(Col_8,OUT)=all_match` or an equivalent final materialization
table.

## Materialization And Validation

```text
materialize: Col_3 := `NOT_SHL_7(IN)`
materialize: support_rows(Col_1,Col_2,Col_3)
validate: root(Col_5,OUT)=all_match
validate: derived_Col(Col_3)=all_match
```

## Found Formula

```text
Col_1 = `SHR_4(IN)`
Col_2 = `ROTL_3(IN)`
Col_3 = `NOT_SHL_7(IN)`
Col_4 = `XOR(Col_2,Col_3)`
Col_5 = `OR(Col_1,Col_4)`

Full formula:

`OR(SHR_4(IN),XOR(ROTL_3(IN),NOT_SHL_7(IN)))`
```

## Formula Replay

Formula replay must be concrete and query-row based:

```text
replay: query_input=11010100

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_4 | `XOR(Col_2,Col_3)` | `XOR(10100110,11111111)` | `01011001` |
```

For composite expressions, prefer substituted source values in the calculation
cell when the source anchor already contains them.

## Audit Notes

Use structured audit notes when normalization exposes source inconsistencies or
design risks:

```text
audit_note:
  anchor_id: 567e3da4
  location: Col_2 evidence
  issue_type: source_anchor_inconsistency
  observed: top_bit_inversion_table_matches=5/9; natural_prose_claim=6/9
  exposed_by: symbolic_normalization
  action: preserve_table_facts; symbolic_table_fact_is_comparator_oracle
```

When a preserved natural prose summary conflicts with its own preserved evidence
table, the table-derived symbolic fact is the comparator oracle. The natural
anchor remains read-only and the audit note keeps the conflict visible.

## Banned Proof-Line Payloads

Avoid prose phrases in proof lines, including:

```text
follows as prose
has visible support
inside the low region
this shows
this means
does not prove
later composition
where Col
support output equals
is compatible with
validates all support rows
```

Use symbolic values such as `result=follows`, `support=7/8`,
`caveat_flags: [composition_dependent]`, or
`validate: root(Col_5,OUT)=all_match` instead.
