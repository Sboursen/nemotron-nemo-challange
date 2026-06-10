# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 01001110 | 00011111 |
| Row_2 | 01100001 | 10111111 |
| Row_3 | 00111100 | 00011111 |
| Row_4 | 10100011 | 00101111 |
| Row_5 | 11111110 | 10111111 |
| Row_6 | 00100100 | 11011111 |
| Row_7 | 10011011 | 11100111 |
| Row_8 | 10000011 | 00100111 |
| Row_9 | 00001010 | 00101111 |
| Row_10 | 10111110 | 10101111 |

## Query row
query_input: 10010101

## Formula Search

### Step_1
visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | b4 | 1 | 1 | match |
| Row_2 | b1 | b4 | 0 | 1 | mismatch |
| Row_3 | b1 | b4 | 0 | 1 | mismatch |
| Row_4 | b1 | b4 | 1 | 0 | mismatch |
| Row_5 | b1 | b4 | 1 | 1 | match |
| Row_6 | b1 | b4 | 0 | 1 | mismatch |
| Row_7 | b1 | b4 | 1 | 0 | mismatch |
| Row_8 | b1 | b4 | 1 | 0 | mismatch |
| Row_9 | b1 | b4 | 1 | 0 | mismatch |
| Row_10 | b1 | b4 | 1 | 0 | mismatch |

evidence: movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_4,matches=2/10)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+3,wraparound=false,inverted=false)
infer: movement(offset=+3,wraparound=false,support=2/10)
caveat_flags: [weak_support,row_mismatch,visible_positions_only,not_standalone_output_proof,composition_dependent]
decision: `SHL_3(IN)`
materialize: Col_1 := `SHL_3(IN)`

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | b7 | 1 | 0 | mismatch |
| Row_2 | b1 | b7 | 0 | 1 | mismatch |
| Row_3 | b1 | b7 | 0 | 0 | match |
| Row_4 | b1 | b7 | 1 | 0 | mismatch |
| Row_5 | b1 | b7 | 1 | 1 | match |
| Row_6 | b1 | b7 | 0 | 1 | mismatch |
| Row_7 | b1 | b7 | 1 | 1 | match |
| Row_8 | b1 | b7 | 1 | 0 | mismatch |
| Row_9 | b1 | b7 | 1 | 0 | mismatch |
| Row_10 | b1 | b7 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_7,matches=4/10)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+6,wraparound=true,inverted=false)
infer: movement(offset=+6,wraparound=true,support=4/10)
caveat_flags: [weak_support,row_mismatch,visible_positions_only,not_standalone_output_proof,composition_dependent]
decision: `ROTL_6(IN)`
materialize: Col_2 := `ROTL_6(IN)`

#### Col_3 evidence

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | b7 | 1 | 0 | 0 | match |
| Row_2 | b1 | b7 | 0 | 1 | 1 | match |
| Row_3 | b1 | b7 | 0 | 1 | 0 | mismatch |
| Row_4 | b1 | b7 | 1 | 0 | 0 | match |
| Row_5 | b1 | b7 | 1 | 0 | 1 | mismatch |
| Row_6 | b1 | b7 | 0 | 1 | 1 | match |
| Row_7 | b1 | b7 | 1 | 0 | 1 | mismatch |
| Row_8 | b1 | b7 | 1 | 0 | 0 | match |
| Row_9 | b1 | b7 | 1 | 0 | 0 | match |
| Row_10 | b1 | b7 | 1 | 0 | 1 | mismatch |

evidence: inverted_movement(source=IN,source_bits=bit_1,target=OUT,target_bits=bit_7,matches=6/10)
source: IN
target: OUT
check: inverted_movement
read_rule: source_bits_to_target_bits(offset=+6,wraparound=false,inverted=true)

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_2 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_3 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_4 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_5 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_6 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_7 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_8 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_9 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |
| Row_10 | NOT_SHL_6 low fill | b2..b0 | 111 | 111 | match |

evidence: fixed_fill(operation=NOT_SHL_6(IN),fill_region=bit_5..bit_0,fill_value=1,matches=10/10)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_5..bit_0,checked_positions=bit_2..bit_0,fill_value=1)
infer: inverted_movement(offset=+6,wraparound=false,support=6/10); fixed_fill(fill_region=bit_5..bit_0,fill_value=1,support=10/10)
caveat_flags: [weak_support,row_mismatch,visible_positions_only,composition_masked_fixed_fill,not_standalone_output_proof,composition_dependent]
decision: `NOT_SHL_6(IN)`
materialize: Col_3 := `NOT_SHL_6(IN)`

#### Step_1 materialization

materialize: support_rows(Col_1,Col_2,Col_3)

| row | Col_1 = `SHL_3(IN)` full value | Col_2 = `ROTL_6(IN)` full value | Col_3 = `NOT_SHL_6(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 01110000 | 10010011 | 01111111 |
| Row_2 | 00001000 | 01011000 | 10111111 |
| Row_3 | 11100000 | 00001111 | 11111111 |
| Row_4 | 00011000 | 11101000 | 00111111 |
| Row_5 | 11110000 | 10111111 | 01111111 |
| Row_6 | 00100000 | 00001001 | 11111111 |
| Row_7 | 11011000 | 11100110 | 00111111 |
| Row_8 | 00011000 | 11100000 | 00111111 |
| Row_9 | 01010000 | 10000010 | 01111111 |
| Row_10 | 11110000 | 10101111 | 01111111 |

### Step_2
visible: IN,OUT,query_input,Col_1,Col_2,Col_3
sources: Col_1,Col_2,Col_3
policy: OUT_check_only; OUT_not_operation_source

#### Col_4 evidence

| row | checked bit positions | Col_1 = `SHL_3(IN)` selector bits | Col_2 = `ROTL_6(IN)` true operand bits | Col_3 = `NOT_SHL_6(IN)` false operand bits | selected operand bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 01110000 | 10010011 | 01111111 | 00011111 | 00011111 | match |
| Row_2 | b7..b0 | 00001000 | 01011000 | 10111111 | 10111111 | 10111111 | match |
| Row_3 | b7..b0 | 11100000 | 00001111 | 11111111 | 00011111 | 00011111 | match |
| Row_4 | b7..b0 | 00011000 | 11101000 | 00111111 | 00101111 | 00101111 | match |
| Row_5 | b7..b0 | 11110000 | 10111111 | 01111111 | 10111111 | 10111111 | match |
| Row_6 | b7..b0 | 00100000 | 00001001 | 11111111 | 11011111 | 11011111 | match |
| Row_7 | b7..b0 | 11011000 | 11100110 | 00111111 | 11100111 | 11100111 | match |
| Row_8 | b7..b0 | 00011000 | 11100000 | 00111111 | 00100111 | 00100111 | match |
| Row_9 | b7..b0 | 01010000 | 10000010 | 01111111 | 00101111 | 00101111 | match |
| Row_10 | b7..b0 | 11110000 | 10101111 | 01111111 | 10101111 | 10101111 | match |

evidence: selector_domain(operation=CHOICE,selector=Col_1,selector_one_source=Col_2,selector_zero_source=Col_3,target=OUT,matches=10/10)
source: selector=Col_1; true_source=Col_2; false_source=Col_3
target: OUT
check: CHOICE_selector
read_rule: shared_checked_positions(selector,true_source,false_source,selected_operand,OUT)
infer: selector_split(matches=10/10)
caveat_flags: [root_validation_resolves_operand_caveats]
decision: `CHOICE(Col_1,Col_2,Col_3)`
materialize: Col_4 := `CHOICE(Col_1,Col_2,Col_3)`

materialize: support_rows(Col_4)

| row | Col_4 = `CHOICE(Col_1,Col_2,Col_3)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00011111 | 00011111 | match |
| Row_2 | 10111111 | 10111111 | match |
| Row_3 | 00011111 | 00011111 | match |
| Row_4 | 00101111 | 00101111 | match |
| Row_5 | 10111111 | 10111111 | match |
| Row_6 | 11011111 | 11011111 | match |
| Row_7 | 11100111 | 11100111 | match |
| Row_8 | 00100111 | 00100111 | match |
| Row_9 | 00101111 | 00101111 | match |
| Row_10 | 10101111 | 10101111 | match |

validate: root(Col_4,OUT)=all_match

## Found formula

Col_1 = `SHL_3(IN)`
Col_2 = `ROTL_6(IN)`
Col_3 = `NOT_SHL_6(IN)`
Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

Full formula:

`CHOICE(SHL_3(IN),ROTL_6(IN),NOT_SHL_6(IN))`

## Formula replay

replay: query_input=10010101

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_3(IN)` | `SHL_3(10010101)` | `10101000` |
| Col_2 | `ROTL_6(IN)` | `ROTL_6(10010101)` | `01100101` |
| Col_3 | `NOT_SHL_6(IN)` | `NOT_SHL_6(10010101)` | `10111111` |
| Col_4 | `CHOICE(Col_1,Col_2,Col_3)` | `CHOICE(10101000,01100101,10111111)` | `00110111` |

## Final answer

### Boxed answer

\boxed{00110111}
