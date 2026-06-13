# Bit manipulation proof

## Support rows

| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 11000011 | 00000000 |
| Row_2 | 01000010 | 00000000 |
| Row_3 | 11000101 | 00000000 |
| Row_4 | 00101101 | 00000000 |
| Row_5 | 11001111 | 00000000 |
| Row_6 | 01101110 | 00000000 |
| Row_7 | 10101110 | 00000001 |
| Row_8 | 10111110 | 00000001 |

## Query row

query_input: 00100001

## Formula Search

### Step_1

visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_2 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_3 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_4 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_5 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_6 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_7 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_8 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |

evidence: fixed_fill(operation=SHR_7(IN),fill_region=bit_7..bit_1,fill_value=0,matches=8/8)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_7..bit_1,checked_positions=visible_table_positions,fill_value=0)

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

evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_0,matches=5/8)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=-7,wraparound=false,inverted=false)
infer: fixed_fill(fill_region=bit_7..bit_1,fill_value=0,support=8/8); movement(offset=-7,wraparound=false,support=5/8)
caveat_flags: [support_partial,support_row_mismatch,depends_on_later_composition,requires_later_output_validation]
decision: `SHR_7(IN)`
materialize: Col_1 := `SHR_7(IN)`

#### Col_2 evidence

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

evidence: inverted_movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_0,matches=6/8)
source: IN
target: OUT
check: inverted_movement
read_rule: source_bits_to_target_bits(offset=0,wraparound=false,inverted=true)
infer: inverted_movement(offset=0,wraparound=false,support=6/8)
caveat_flags: [support_partial,support_row_mismatch,depends_on_later_composition,requires_later_output_validation]
decision: `NOT(IN)`
materialize: Col_2 := `NOT(IN)`

materialize: support_rows(Col_1,Col_2)

| row | Col_1 = `SHR_7(IN)` full value | Col_2 = `NOT(IN)` full value |
| --- | --- | --- |
| Row_1 | 00000001 | 00111100 |
| Row_2 | 00000000 | 10111101 |
| Row_3 | 00000001 | 00111010 |
| Row_4 | 00000000 | 11010010 |
| Row_5 | 00000001 | 00110000 |
| Row_6 | 00000000 | 10010001 |
| Row_7 | 00000001 | 01010001 |
| Row_8 | 00000001 | 01000001 |

### Step_2

visible: IN,OUT,query_input,Col_1,Col_2
sources: Col_1,Col_2
policy: OUT_check_only; OUT_not_operation_source

#### Force-zero domain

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

evidence: domain(operation=AND,control=Col_1,condition=0,result=forced_to_0,target=OUT,matches=8/8)
source: Col_1,Col_2
target: OUT
check: AND_force_zero
read_rule: shared_checked_positions(control,source,forced_output,OUT)

#### Follow domain

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | 1 | 0 | 0 | 0 | match |
| Row_3 | b0 | 1 | 0 | 0 | 0 | match |
| Row_5 | b0 | 1 | 0 | 0 | 0 | match |
| Row_7 | b0 | 1 | 1 | 1 | 1 | match |
| Row_8 | b0 | 1 | 1 | 1 | 1 | match |

evidence: domain(operation=AND,control=Col_1,condition=1,result=follows,source=Col_2,target=OUT,matches=5/5)
source: Col_1,Col_2
target: OUT
check: AND_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT)

infer: domains(operation=AND,force_zero_domain=true,follow_domain=true)
caveat_flags: [root_validation_resolves_prior_caveats]
decision: `AND(Col_1,Col_2)`
materialize: Col_3 := `AND(Col_1,Col_2)`

| row | Col_3 = `AND(Col_1,Col_2)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00000000 | 00000000 | match |
| Row_2 | 00000000 | 00000000 | match |
| Row_3 | 00000000 | 00000000 | match |
| Row_4 | 00000000 | 00000000 | match |
| Row_5 | 00000000 | 00000000 | match |
| Row_6 | 00000000 | 00000000 | match |
| Row_7 | 00000001 | 00000001 | match |
| Row_8 | 00000001 | 00000001 | match |

validate: root(Col_3,OUT)=all_match

## Found formula

Col_1 = `SHR_7(IN)`
Col_2 = `NOT(IN)`
Col_3 = `AND(Col_1,Col_2)`

Full formula:

`AND(SHR_7(IN),NOT(IN))`

## Formula replay

replay: query_input=00100001

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHR_7(IN)` | `SHR_7(00100001)` | `00000000` |
| Col_2 | `NOT(IN)` | `NOT(00100001)` | `11011110` |
| Col_3 | `AND(Col_1,Col_2)` | `AND(00000000,11011110)` | `00000000` |

## Boxed answer

\boxed{00000000}
