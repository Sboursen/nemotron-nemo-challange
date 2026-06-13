# Bit manipulation proof

## Support rows

| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 11010101 | 10101000 |
| Row_2 | 11010010 | 00011000 |
| Row_3 | 10011001 | 00001001 |
| Row_4 | 00001111 | 01100000 |
| Row_5 | 11100000 | 00001100 |
| Row_6 | 11100111 | 00111100 |
| Row_7 | 00111101 | 10100011 |

## Query row

query_input: 01100110

## Formula Search

### Step_1

visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b2 | b5 | 1 | 1 | match |
| Row_2 | b2 | b5 | 0 | 0 | match |
| Row_3 | b2 | b5 | 0 | 0 | match |
| Row_4 | b2 | b5 | 1 | 1 | match |
| Row_5 | b2 | b5 | 0 | 0 | match |
| Row_6 | b2 | b5 | 1 | 1 | match |
| Row_7 | b2 | b5 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_2,target=OUT,target_bits=bit_5,matches=7/7)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+3,wraparound=false,inverted=false)
infer: movement(offset=+3,wraparound=false,support=7/7)
caveat_flags: [extent_visible_positions_only,requires_later_output_validation]
decision: `SHL_3(IN)`
materialize: Col_1 := `SHL_3(IN)`

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | b3 | 1 | 1 | match |
| Row_2 | b7 | b3 | 1 | 1 | match |
| Row_3 | b7 | b3 | 1 | 1 | match |
| Row_4 | b7 | b3 | 0 | 0 | match |
| Row_5 | b7 | b3 | 1 | 1 | match |
| Row_6 | b7 | b3 | 1 | 1 | match |
| Row_7 | b7 | b3 | 0 | 0 | match |

evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_3,matches=7/7)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=-4,wraparound=false,inverted=false)
infer: movement(offset=-4,wraparound=false,support=7/7)
caveat_flags: [extent_visible_positions_only,requires_later_output_validation]
decision: `SHR_4(IN)`
materialize: Col_2 := `SHR_4(IN)`

#### Col_3 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | b5 | 1 | 1 | match |
| Row_2 | b0 | b5 | 0 | 0 | match |
| Row_3 | b0 | b5 | 1 | 0 | mismatch |
| Row_4 | b0 | b5 | 1 | 1 | match |
| Row_5 | b0 | b5 | 0 | 0 | match |
| Row_6 | b0 | b5 | 1 | 1 | match |
| Row_7 | b0 | b5 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_5,matches=6/7)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+5,wraparound=true,inverted=false)
infer: movement(offset=+5,wraparound=true,support=6/7)
caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]
decision: `ROTL_5(IN)`
materialize: Col_3 := `ROTL_5(IN)`

materialize: support_rows(Col_1,Col_2,Col_3)

| row | Col_1 = `SHL_3(IN)` full value | Col_2 = `SHR_4(IN)` full value | Col_3 = `ROTL_5(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 10101000 | 00001101 | 10111010 |
| Row_2 | 10010000 | 00001101 | 01011010 |
| Row_3 | 11001000 | 00001001 | 00110011 |
| Row_4 | 01111000 | 00000000 | 11100001 |
| Row_5 | 00000000 | 00001110 | 00011100 |
| Row_6 | 00111000 | 00001110 | 11111100 |
| Row_7 | 11101000 | 00000011 | 10100111 |

### Step_2

visible: IN,OUT,query_input,Col_1,Col_2,Col_3
sources: Col_1,Col_2,Col_3

policy: OUT_check_only; OUT_not_operation_source

| row | checked bit positions | Col_1 = `SHL_3(IN)` bits | Col_2 = `SHR_4(IN)` bits | Col_3 = `ROTL_5(IN)` bits | MAJ OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 10101000 | 00001101 | 10111010 | 10101000 | 10101000 | match |
| Row_2 | b7..b0 | 10010000 | 00001101 | 01011010 | 00011000 | 00011000 | match |
| Row_3 | b7..b0 | 11001000 | 00001001 | 00110011 | 00001001 | 00001001 | match |
| Row_4 | b7..b0 | 01111000 | 00000000 | 11100001 | 01100000 | 01100000 | match |
| Row_5 | b7..b0 | 00000000 | 00001110 | 00011100 | 00001100 | 00001100 | match |
| Row_6 | b7..b0 | 00111000 | 00001110 | 11111100 | 00111100 | 00111100 | match |
| Row_7 | b7..b0 | 11101000 | 00000011 | 10100111 | 10100011 | 10100011 | match |

evidence: majority_domain(operation=MAJ,sources=Col_1,Col_2,Col_3,target=OUT,matches=7/7)
source: Col_1,Col_2,Col_3
target: OUT
check: MAJ
read_rule: shared_checked_positions(first_source,second_source,third_source,majority_output,OUT)
infer: MAJ(threshold=2_of_3,support=7/7)
caveat_flags: [none]
decision: `MAJ(Col_1,Col_2,Col_3)`
materialize: Col_4 := `MAJ(Col_1,Col_2,Col_3)`

| row | Col_4 = `MAJ(Col_1,Col_2,Col_3)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 10101000 | 10101000 | match |
| Row_2 | 00011000 | 00011000 | match |
| Row_3 | 00001001 | 00001001 | match |
| Row_4 | 01100000 | 01100000 | match |
| Row_5 | 00001100 | 00001100 | match |
| Row_6 | 00111100 | 00111100 | match |
| Row_7 | 10100011 | 10100011 | match |

validate: root(Col_4,OUT)=all_match

## Found formula

Col_1 = `SHL_3(IN)`
Col_2 = `SHR_4(IN)`
Col_3 = `ROTL_5(IN)`
Col_4 = `MAJ(Col_1,Col_2,Col_3)`

Full formula:

`MAJ(SHL_3(IN),SHR_4(IN),ROTL_5(IN))`

## Formula replay

replay: query_input=01100110

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_3(IN)` | `SHL_3(01100110)` | `00110000` |
| Col_2 | `SHR_4(IN)` | `SHR_4(01100110)` | `00000110` |
| Col_3 | `ROTL_5(IN)` | `ROTL_5(01100110)` | `11001100` |
| Col_4 | `MAJ(Col_1,Col_2,Col_3)` | `MAJ(00110000,00000110,11001100)` | `00000100` |

## Boxed answer

\boxed{00000100}
