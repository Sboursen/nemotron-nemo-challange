# Bit manipulation proof

## Support rows

| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 00001101 | 00100001 |
| Row_2 | 11100000 | 00011100 |
| Row_3 | 11110110 | 11011110 |
| Row_4 | 01011100 | 00001011 |
| Row_5 | 00101101 | 10100101 |
| Row_6 | 11001000 | 00011001 |
| Row_7 | 11100100 | 10011100 |
| Row_8 | 10111011 | 01110111 |
| Row_9 | 01000000 | 00001000 |

## Query row

query_input: 11001011

## Formula Search

### Step_1

visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b4 | b6 | 0 | 0 | match |
| Row_2 | b4 | b6 | 0 | 0 | match |
| Row_3 | b4 | b6 | 1 | 1 | match |
| Row_4 | b4 | b6 | 1 | 0 | mismatch |
| Row_5 | b4 | b6 | 0 | 0 | match |
| Row_6 | b4 | b6 | 0 | 0 | match |
| Row_7 | b4 | b6 | 0 | 0 | match |
| Row_8 | b4 | b6 | 1 | 1 | match |
| Row_9 | b4 | b6 | 0 | 0 | match |

evidence: movement(source=IN,source_bits=bit_4,target=OUT,target_bits=bit_6,matches=8/9)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+2,wraparound=true,inverted=false)
infer: movement(offset=+2,wraparound=true,support=8/9)
caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]
decision: `ROTL_2(IN)`
materialize: Col_1 := `ROTL_2(IN)`

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | b6 | 0 | 0 | match |
| Row_2 | b1 | b6 | 0 | 0 | match |
| Row_3 | b1 | b6 | 1 | 1 | match |
| Row_4 | b1 | b6 | 0 | 0 | match |
| Row_5 | b1 | b6 | 0 | 0 | match |
| Row_6 | b1 | b6 | 0 | 0 | match |
| Row_7 | b1 | b6 | 0 | 0 | match |
| Row_8 | b1 | b6 | 1 | 1 | match |
| Row_9 | b1 | b6 | 0 | 0 | match |

evidence: movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_6,matches=9/9)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+5,wraparound=true,inverted=false)
infer: movement(offset=+5,wraparound=true,support=9/9)
caveat_flags: [extent_visible_positions_only,requires_later_output_validation]
decision: `ROTL_5(IN)`
materialize: Col_2 := `ROTL_5(IN)`

#### Col_3 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | b4 | 0 | 0 | match |
| Row_2 | b7 | b4 | 1 | 1 | match |
| Row_3 | b7 | b4 | 1 | 1 | match |
| Row_4 | b7 | b4 | 0 | 0 | match |
| Row_5 | b7 | b4 | 0 | 0 | match |
| Row_6 | b7 | b4 | 1 | 1 | match |
| Row_7 | b7 | b4 | 1 | 1 | match |
| Row_8 | b7 | b4 | 1 | 1 | match |
| Row_9 | b7 | b4 | 0 | 0 | match |

evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_4,matches=9/9)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=-3,wraparound=false,inverted=false)
infer: movement(offset=-3,wraparound=false,support=9/9)
caveat_flags: [extent_visible_positions_only,requires_later_output_validation]
decision: `SHR_3(IN)`
materialize: Col_3 := `SHR_3(IN)`

materialize: support_rows(Col_1,Col_2,Col_3)

| row | Col_1 = `ROTL_2(IN)` full value | Col_2 = `ROTL_5(IN)` full value | Col_3 = `SHR_3(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 00110100 | 10100001 | 00000001 |
| Row_2 | 10000011 | 00011100 | 00011100 |
| Row_3 | 11011011 | 11011110 | 00011110 |
| Row_4 | 01110001 | 10001011 | 00001011 |
| Row_5 | 10110100 | 10100101 | 00000101 |
| Row_6 | 00100011 | 00011001 | 00011001 |
| Row_7 | 10010011 | 10011100 | 00011100 |
| Row_8 | 11101110 | 01110111 | 00010111 |
| Row_9 | 00000001 | 00001000 | 00001000 |

### Step_2

visible: IN,OUT,query_input,Col_1,Col_2,Col_3
sources: Col_1,Col_2,Col_3

policy: OUT_check_only; OUT_not_operation_source

| row | checked bit positions | Col_1 = `ROTL_2(IN)` selector bits | Col_2 = `ROTL_5(IN)` true operand bits | Col_3 = `SHR_3(IN)` false operand bits | selected operand bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 00110100 | 10100001 | 00000001 | 00100001 | 00100001 | match |
| Row_2 | b7..b0 | 10000011 | 00011100 | 00011100 | 00011100 | 00011100 | match |
| Row_3 | b7..b0 | 11011011 | 11011110 | 00011110 | 11011110 | 11011110 | match |
| Row_4 | b7..b0 | 01110001 | 10001011 | 00001011 | 00001011 | 00001011 | match |
| Row_5 | b7..b0 | 10110100 | 10100101 | 00000101 | 10100101 | 10100101 | match |
| Row_6 | b7..b0 | 00100011 | 00011001 | 00011001 | 00011001 | 00011001 | match |
| Row_7 | b7..b0 | 10010011 | 10011100 | 00011100 | 10011100 | 10011100 | match |
| Row_8 | b7..b0 | 11101110 | 01110111 | 00010111 | 01110111 | 01110111 | match |
| Row_9 | b7..b0 | 00000001 | 00001000 | 00001000 | 00001000 | 00001000 | match |

evidence: selector_domain(operation=CHOICE,selector=Col_1,selector_one_source=Col_2,selector_zero_source=Col_3,target=OUT,matches=9/9)
source: selector=Col_1; true_source=Col_2; false_source=Col_3
target: OUT
check: CHOICE_selector
read_rule: shared_checked_positions(selector,true_source,false_source,selected_operand,OUT)
infer: selector_split(matches=9/9)
caveat_flags: [none]
decision: `CHOICE(Col_1,Col_2,Col_3)`
materialize: Col_4 := `CHOICE(Col_1,Col_2,Col_3)`

| row | Col_4 = `CHOICE(Col_1,Col_2,Col_3)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00100001 | 00100001 | match |
| Row_2 | 00011100 | 00011100 | match |
| Row_3 | 11011110 | 11011110 | match |
| Row_4 | 00001011 | 00001011 | match |
| Row_5 | 10100101 | 10100101 | match |
| Row_6 | 00011001 | 00011001 | match |
| Row_7 | 10011100 | 10011100 | match |
| Row_8 | 01110111 | 01110111 | match |
| Row_9 | 00001000 | 00001000 | match |

validate: root(Col_4,OUT)=all_match

## Found formula

Col_1 = `ROTL_2(IN)`
Col_2 = `ROTL_5(IN)`
Col_3 = `SHR_3(IN)`
Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

Full formula:

`CHOICE(ROTL_2(IN),ROTL_5(IN),SHR_3(IN))`

## Formula replay

replay: query_input=11001011

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `ROTL_2(IN)` | `ROTL_2(11001011)` | `00101111` |
| Col_2 | `ROTL_5(IN)` | `ROTL_5(11001011)` | `01111001` |
| Col_3 | `SHR_3(IN)` | `SHR_3(11001011)` | `00011001` |
| Col_4 | `CHOICE(Col_1,Col_2,Col_3)` | `CHOICE(00101111,01111001,00011001)` | `00111001` |

## Boxed answer

\boxed{00111001}
