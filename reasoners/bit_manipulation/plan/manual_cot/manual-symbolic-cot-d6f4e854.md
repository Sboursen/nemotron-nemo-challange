# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 00100111 | 00111010 |
| Row_2 | 00111000 | 11000011 |
| Row_3 | 10111110 | 11111011 |
| Row_4 | 01111101 | 11101111 |
| Row_5 | 00001101 | 01101000 |
| Row_6 | 11010001 | 10000101 |
| Row_7 | 11011001 | 11000101 |
| Row_8 | 01011110 | 11110101 |
| Row_9 | 01100010 | 00010110 |

## Query row
query_input: 11100100

## Formula Search

### Step_1
visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | b4 | 1 | 1 | match |
| Row_2 | b1 | b4 | 0 | 0 | match |
| Row_3 | b1 | b4 | 1 | 1 | match |
| Row_4 | b1 | b4 | 0 | 0 | match |
| Row_5 | b1 | b4 | 0 | 0 | match |
| Row_6 | b1 | b4 | 0 | 0 | match |
| Row_7 | b1 | b4 | 0 | 0 | match |
| Row_8 | b1 | b4 | 1 | 1 | match |
| Row_9 | b1 | b4 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_4,matches=9/9)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+3,wraparound=false,inverted=false)

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHL_3 low fill | b2,b0 | 0 / 0 | 0 / 0 | match |
| Row_2 | SHL_3 low fill | b2 | 0 | 0 | match |
| Row_3 | SHL_3 low fill | b2 | 0 | 0 | match |
| Row_5 | SHL_3 low fill | b2..b0 | 000 | 000 | match |
| Row_6 | SHL_3 low fill | b1 | 0 | 0 | match |
| Row_7 | SHL_3 low fill | b1 | 0 | 0 | match |
| Row_8 | SHL_3 low fill | b1 | 0 | 0 | match |
| Row_9 | SHL_3 low fill | b0 | 0 | 0 | match |

evidence: fixed_fill(operation=SHL_3(IN),fill_region=bit_2..bit_0,fill_value=0,matches=8/8)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_2..bit_0,checked_positions=visible_table_positions,fill_value=0)
infer: movement(offset=+3,wraparound=false,support=9/9); fixed_fill(fill_region=bit_2..bit_0,fill_value=0,support=8/8)
caveat_flags: [extent_visible_positions_only,depends_on_later_composition]
decision: `SHL_3(IN)`
materialize: Col_1 := `SHL_3(IN)`

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5 | b1 | 1 | 1 | match |
| Row_2 | b5 | b1 | 1 | 1 | match |
| Row_3 | b5 | b1 | 1 | 1 | match |
| Row_4 | b5 | b1 | 1 | 1 | match |
| Row_5 | b5 | b1 | 0 | 0 | match |
| Row_6 | b5 | b1 | 0 | 0 | match |
| Row_7 | b5 | b1 | 0 | 0 | match |
| Row_8 | b5 | b1 | 0 | 0 | match |
| Row_9 | b5 | b1 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_5,target=OUT,target_bits=bit_1,matches=9/9)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=-4,wraparound=false,inverted=false)

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHR_4 high fill | b7..b6 | 00 | 00 | match |
| Row_5 | SHR_4 high fill | b7 | 0 | 0 | match |
| Row_6 | SHR_4 high fill | b6..b4 | 000 | 000 | match |
| Row_7 | SHR_4 high fill | b5..b4 | 00 | 00 | match |
| Row_9 | SHR_4 high fill | b7..b5,b3 | 000 / 0 | 000 / 0 | match |

evidence: fixed_fill(operation=SHR_4(IN),fill_region=bit_7..bit_4,fill_value=0,matches=5/5)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_7..bit_4,checked_positions=visible_table_positions,fill_value=0)
infer: movement(offset=-4,wraparound=false,support=9/9); fixed_fill(fill_region=bit_7..bit_4,fill_value=0,support=5/5)
caveat_flags: [extent_visible_positions_only,depends_on_later_composition]
decision: `SHR_4(IN)`
materialize: Col_2 := `SHR_4(IN)`

#### Step_1 materialization

materialize: support_rows(Col_1,Col_2)

| row | Col_1 = `SHL_3(IN)` full value | Col_2 = `SHR_4(IN)` full value |
| --- | --- | --- |
| Row_1 | 00111000 | 00000010 |
| Row_2 | 11000000 | 00000011 |
| Row_3 | 11110000 | 00001011 |
| Row_4 | 11101000 | 00000111 |
| Row_5 | 01101000 | 00000000 |
| Row_6 | 10001000 | 00001101 |
| Row_7 | 11001000 | 00001101 |
| Row_8 | 11110000 | 00000101 |
| Row_9 | 00010000 | 00000110 |

### Step_2
visible: IN,OUT,query_input,Col_1,Col_2
sources: Col_1,Col_2

policy: OUT_check_only; OUT_not_operation_source

| row | checked bit positions | Col_2 = `SHR_4(IN)` bits | Col_1 = `SHL_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b5,b4..b2,b0 | 000 / 000 / 0 | 001 / 110 / 0 | 001 / 110 / 0 | 001 / 110 / 0 | match |
| Row_2 | b7..b2 | 000000 | 110000 | 110000 | 110000 | match |
| Row_3 | b7..b4,b2 | 0000 / 0 | 1111 / 0 | 1111 / 0 | 1111 / 0 | match |
| Row_4 | b7..b3 | 00000 | 11101 | 11101 | 11101 | match |
| Row_5 | b7..b0 | 00000000 | 01101000 | 01101000 | 01101000 | match |
| Row_6 | b7..b4,b1 | 0000 / 0 | 1000 / 0 | 1000 / 0 | 1000 / 0 | match |
| Row_7 | b7..b4,b1 | 0000 / 0 | 1100 / 0 | 1100 / 0 | 1100 / 0 | match |
| Row_8 | b7..b4,b3,b1 | 0000 / 0 / 0 | 1111 / 0 / 0 | 1111 / 0 / 0 | 1111 / 0 / 0 | match |
| Row_9 | b7..b5,b4..b3,b0 | 000 / 00 / 0 | 000 / 10 / 0 | 000 / 10 / 0 | 000 / 10 / 0 | match |

evidence: domain(operation=XOR,control=Col_2,condition=0,result=follows,source=Col_1,target=OUT,matches=9/9)
source: Col_1,Col_2
target: OUT
check: XOR_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT)

| row | checked bit positions | Col_2 = `SHR_4(IN)` bits | Col_1 = `SHL_3(IN)` bits | NOT Col_1 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | 1 | 0 | 1 | 1 | match |
| Row_2 | b1..b0 | 11 | 00 | 11 | 11 | match |
| Row_3 | b3,b1..b0 | 1 / 11 | 0 / 00 | 1 / 11 | 1 / 11 | match |
| Row_4 | b2..b0 | 111 | 000 | 111 | 111 | match |
| Row_6 | b3..b2,b0 | 11 / 1 | 10 / 0 | 01 / 1 | 01 / 1 | match |
| Row_7 | b3..b2,b0 | 11 / 1 | 10 / 0 | 01 / 1 | 01 / 1 | match |
| Row_8 | b2,b0 | 1 / 1 | 0 / 0 | 1 / 1 | 1 / 1 | match |
| Row_9 | b2..b1 | 11 | 00 | 11 | 11 | match |

evidence: domain(operation=XOR,control=Col_2,condition=1,result=inverts,source=Col_1,target=OUT,matches=8/8)
source: Col_1,Col_2
target: OUT
check: XOR_invert
read_rule: shared_checked_positions(control,source,inverted_source,OUT)
infer: domains(operation=XOR,follow_domain=true,invert_domain=true)
caveat_flags: [root_validation_resolves_prior_caveats]
decision: `XOR(Col_1,Col_2)`
materialize: Col_3 := `XOR(Col_1,Col_2)`

materialize: support_rows(Col_3)

| row | Col_3 = `XOR(Col_1,Col_2)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00111010 | 00111010 | match |
| Row_2 | 11000011 | 11000011 | match |
| Row_3 | 11111011 | 11111011 | match |
| Row_4 | 11101111 | 11101111 | match |
| Row_5 | 01101000 | 01101000 | match |
| Row_6 | 10000101 | 10000101 | match |
| Row_7 | 11000101 | 11000101 | match |
| Row_8 | 11110101 | 11110101 | match |
| Row_9 | 00010110 | 00010110 | match |

validate: root(Col_3,OUT)=all_match

## Found formula

Col_1 = `SHL_3(IN)`
Col_2 = `SHR_4(IN)`
Col_3 = `XOR(Col_1,Col_2)`

Full formula:

`XOR(SHL_3(IN),SHR_4(IN))`

## Formula replay

replay: query_input=11100100

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_3(IN)` | `SHL_3(11100100)` | `00100000` |
| Col_2 | `SHR_4(IN)` | `SHR_4(11100100)` | `00001110` |
| Col_3 | `XOR(Col_1,Col_2)` | `XOR(00100000,00001110)` | `00101110` |

## Boxed answer

\boxed{00101110}
