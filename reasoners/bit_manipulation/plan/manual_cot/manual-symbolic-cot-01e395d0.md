# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 10111100 | 00011011 |
| Row_2 | 00101100 | 10011110 |
| Row_3 | 10001101 | 00011011 |
| Row_4 | 11101000 | 10111110 |
| Row_5 | 01101010 | 10101110 |
| Row_6 | 01000001 | 01110101 |
| Row_7 | 01111111 | 10000111 |
| Row_8 | 00110010 | 01101111 |

## Query row
query_input: 11010100

## Formula Search

### Step_1
visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5 | b1 | 1 | 1 | match |
| Row_2 | b5 | b1 | 1 | 1 | match |
| Row_3 | b5 | b1 | 0 | 1 | mismatch |
| Row_4 | b5 | b1 | 1 | 1 | match |
| Row_5 | b5 | b1 | 1 | 1 | match |
| Row_6 | b5 | b1 | 0 | 0 | match |
| Row_7 | b5 | b1 | 1 | 1 | match |
| Row_8 | b5 | b1 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_5,target=OUT,target_bits=bit_1,matches=7/8)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=-4,wraparound=false,inverted=false)
infer: movement(offset=-4,wraparound=false,support=7/8)
caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]
decision: `SHR_4(IN)`
materialize: Col_1 := `SHR_4(IN)`

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |
| Row_2 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |
| Row_3 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |
| Row_4 | b3..b1 | b6..b4 | 100 | 011 | 011 | match |
| Row_5 | b3..b1 | b6..b4 | 101 | 010 | 010 | match |
| Row_6 | b3..b1 | b6..b4 | 000 | 111 | 111 | match |
| Row_7 | b3..b1 | b6..b4 | 111 | 000 | 000 | match |
| Row_8 | b3..b1 | b6..b4 | 001 | 110 | 110 | match |

evidence: inverted_movement(source=IN,source_bits=bit_3..bit_1,target=OUT,target_bits=bit_6..bit_4,matches=8/8)
source: IN
target: OUT
check: inverted_movement
read_rule: source_bits_to_target_bits(offset=+3,wraparound=true,inverted=true)
infer: inverted_movement(offset=+3,wraparound=true,support=8/8)
caveat_flags: [support_alignment_only,support_polarity_unestablished,depends_on_later_composition]
decision: `ROTL_3(IN)`
materialize: Col_2 := `ROTL_3(IN)`

#### Col_3 evidence

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_2 | b0 | b7 | 0 | 1 | 1 | match |
| Row_3 | b0 | b7 | 1 | 0 | 0 | match |
| Row_4 | b0 | b7 | 0 | 1 | 1 | match |
| Row_5 | b0 | b7 | 0 | 1 | 1 | match |
| Row_6 | b0 | b7 | 1 | 0 | 0 | match |
| Row_7 | b0 | b7 | 1 | 0 | 1 | mismatch |
| Row_8 | b0 | b7 | 0 | 1 | 0 | mismatch |

evidence: inverted_movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_7,matches=5/8)
source: IN
target: OUT
check: inverted_movement
read_rule: source_bits_to_target_bits(offset=+7,wraparound=false,inverted=true)

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b6..b0 | b4..b3,b1..b0 | 11 / 11 | 11 / 11 | match |
| Row_2 | b6..b0 | b4..b1 | 1111 | 1111 | match |
| Row_3 | b6..b0 | b4..b3,b1..b0 | 11 / 11 | 11 / 11 | match |
| Row_4 | b6..b0 | b5..b1 | 11111 | 11111 | match |
| Row_5 | b6..b0 | b5,b3..b1 | 1 / 111 | 1 / 111 | match |
| Row_6 | b6..b0 | b6..b4,b2,b0 | 111 / 1 / 1 | 111 / 1 / 1 | match |
| Row_7 | b6..b0 | b2..b0 | 111 | 111 | match |
| Row_8 | b6..b0 | b6..b5,b3..b0 | 11 / 1111 | 11 / 1111 | match |

evidence: fixed_fill(operation=NOT_SHL_7(IN),fill_region=bit_6..bit_0,fill_value=1,matches=8/8)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_6..bit_0,checked_positions=visible_table_positions,fill_value=1)
infer: inverted_movement(offset=+7,wraparound=false,support=5/8); fixed_fill(fill_region=bit_6..bit_0,fill_value=1,support=8/8)
caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]
decision: `NOT_SHL_7(IN)`
materialize: Col_3 := `NOT_SHL_7(IN)`

materialize: support_rows(Col_1,Col_2,Col_3)

| row | Col_1 = `SHR_4(IN)` full value | Col_2 = `ROTL_3(IN)` full value | Col_3 = `NOT_SHL_7(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 00001011 | 11100101 | 11111111 |
| Row_2 | 00000010 | 01100001 | 11111111 |
| Row_3 | 00001000 | 01101100 | 01111111 |
| Row_4 | 00001110 | 01000111 | 11111111 |
| Row_5 | 00000110 | 01010011 | 11111111 |
| Row_6 | 00000100 | 00001010 | 01111111 |
| Row_7 | 00000111 | 11111011 | 01111111 |
| Row_8 | 00000011 | 10010001 | 11111111 |

### Step_2
visible: IN,OUT,query_input,Col_1,Col_2,Col_3
sources: Col_1,Col_2,Col_3

policy: OUT_check_only; OUT_not_operation_source

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_3 | b7 | 0 | 0 | 0 | 0 | match |
| Row_6 | b7 | 0 | 0 | 0 | 0 | match |
| Row_7 | b7 | 0 | 1 | 1 | 1 | match |

evidence: domain(operation=XOR,control=Col_3,condition=0,result=follows,source=Col_2,target=OUT,matches=3/3)
source: Col_2,Col_3
target: OUT
check: XOR_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT)

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b1 | 1111111 | 1110010 | 0001101 | 0001101 | match |
| Row_2 | b7..b0 | 11111111 | 01100001 | 10011110 | 10011110 | match |
| Row_3 | b6..b4,b2..b0 | 111 / 111 | 110 / 100 | 001 / 011 | 001 / 011 | match |
| Row_4 | b7..b3,b0 | 11111 / 1 | 01000 / 1 | 10111 / 0 | 10111 / 0 | match |
| Row_5 | b7..b2,b0 | 111111 / 1 | 010100 / 1 | 101011 / 0 | 101011 / 0 | match |
| Row_6 | b6..b0 | 1111111 | 0001010 | 1110101 | 1110101 | match |
| Row_7 | b6..b2 | 11111 | 11110 | 00001 | 00001 | match |
| Row_8 | b7..b1 | 1111111 | 1001000 | 0110111 | 0110111 | match |

evidence: domain(operation=XOR,control=Col_3,condition=1,result=inverts,source=Col_2,target=OUT,matches=8/8)
source: Col_2,Col_3
target: OUT
check: XOR_invert
read_rule: shared_checked_positions(control,source,inverted_source,OUT)
infer: domains(operation=XOR,follow_domain=true,invert_domain=true)
caveat_flags: [extent_selected_positions_only,target_intermediate_not_output]
decision: `XOR(Col_2,Col_3)`
materialize: Col_4 := `XOR(Col_2,Col_3)`

materialize: support_rows(Col_4)

| row | Col_4 = `XOR(Col_2,Col_3)` full value |
| --- | --- |
| Row_1 | 00011010 |
| Row_2 | 10011110 |
| Row_3 | 00010011 |
| Row_4 | 10111000 |
| Row_5 | 10101100 |
| Row_6 | 01110101 |
| Row_7 | 10000100 |
| Row_8 | 01101110 |

### Step_3
visible: IN,OUT,query_input,Col_1,Col_2,Col_3,Col_4
sources: Col_1,Col_2,Col_3,Col_4

policy: OUT_check_only; OUT_not_operation_source

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b5,b2,b0 | 000 / 0 / 0 | 000 / 0 / 1 | 000 / 0 / 1 | 000 / 0 / 1 | match |
| Row_2 | b6..b5,b0 | 00 / 0 | 00 / 0 | 00 / 0 | 00 / 0 | match |
| Row_3 | b7..b5,b3..b2 | 000 / 00 | 000 / 10 | 000 / 10 | 000 / 10 | match |
| Row_4 | b6,b2..b0 | 0 / 000 | 0 / 110 | 0 / 110 | 0 / 110 | match |
| Row_5 | b6,b4,b1..b0 | 0 / 0 / 00 | 0 / 0 / 10 | 0 / 0 / 10 | 0 / 0 / 10 | match |
| Row_6 | b7,b3,b1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | match |
| Row_7 | b6..b3,b1..b0 | 0000 / 00 | 0000 / 11 | 0000 / 11 | 0000 / 11 | match |
| Row_8 | b7,b4,b0 | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 | match |

evidence: domain(operation=OR,control=Col_4,condition=0,result=follows,source=Col_1,target=OUT,matches=8/8)
source: Col_1,Col_4
target: OUT
check: OR_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT)

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b4..b3,b1 | 11 / 1 | 01 / 1 | 11 / 1 | 11 / 1 | match |
| Row_2 | b7,b4..b1 | 1 / 1111 | 0 / 0001 | 1 / 1111 | 1 / 1111 | match |
| Row_3 | b4,b1..b0 | 1 / 11 | 0 / 00 | 1 / 11 | 1 / 11 | match |
| Row_4 | b7,b5..b3 | 1 / 111 | 0 / 001 | 1 / 111 | 1 / 111 | match |
| Row_5 | b7,b5,b3..b2 | 1 / 1 / 11 | 0 / 0 / 01 | 1 / 1 / 11 | 1 / 1 / 11 | match |
| Row_6 | b6..b4,b2,b0 | 111 / 1 / 1 | 000 / 1 / 0 | 111 / 1 / 1 | 111 / 1 / 1 | match |
| Row_7 | b7,b2 | 1 / 1 | 0 / 1 | 1 / 1 | 1 / 1 | match |
| Row_8 | b6..b5,b3..b1 | 11 / 111 | 00 / 001 | 11 / 111 | 11 / 111 | match |

evidence: domain(operation=OR,control=Col_4,condition=1,result=forced_to_1,target=OUT,matches=8/8)
source: Col_1,Col_4
target: OUT
check: OR_force_one
read_rule: shared_checked_positions(control,source,forced_output,OUT)
infer: domains(operation=OR,follow_domain=true,force_one_domain=true)
caveat_flags: [root_validation_resolves_prior_caveats]
decision: `OR(Col_1,Col_4)`
materialize: Col_5 := `OR(Col_1,Col_4)`

materialize: support_rows(Col_5)

| row | Col_5 = `OR(Col_1,Col_4)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00011011 | 00011011 | match |
| Row_2 | 10011110 | 10011110 | match |
| Row_3 | 00011011 | 00011011 | match |
| Row_4 | 10111110 | 10111110 | match |
| Row_5 | 10101110 | 10101110 | match |
| Row_6 | 01110101 | 01110101 | match |
| Row_7 | 10000111 | 10000111 | match |
| Row_8 | 01101111 | 01101111 | match |

validate: root(Col_5,OUT)=all_match

## Found formula

Col_1 = `SHR_4(IN)`
Col_2 = `ROTL_3(IN)`
Col_3 = `NOT_SHL_7(IN)`
Col_4 = `XOR(Col_2,Col_3)`
Col_5 = `OR(Col_1,Col_4)`

Full formula:

`OR(SHR_4(IN),XOR(ROTL_3(IN),NOT_SHL_7(IN)))`

## Formula replay

replay: query_input=11010100

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHR_4(IN)` | `SHR_4(11010100)` | `00001101` |
| Col_2 | `ROTL_3(IN)` | `ROTL_3(11010100)` | `10100110` |
| Col_3 | `NOT_SHL_7(IN)` | `NOT_SHL_7(11010100)` | `11111111` |
| Col_4 | `XOR(Col_2,Col_3)` | `XOR(10100110,11111111)` | `01011001` |
| Col_5 | `OR(Col_1,Col_4)` | `OR(00001101,01011001)` | `01011101` |

## Boxed answer

\boxed{01011101}
