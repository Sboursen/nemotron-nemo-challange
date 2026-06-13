# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 11100001 | 11000111 |
| Row_2 | 11001001 | 01100111 |
| Row_3 | 01001001 | 01100101 |
| Row_4 | 01101110 | 10111001 |
| Row_5 | 00011101 | 01110100 |
| Row_6 | 01111111 | 11111101 |
| Row_7 | 11101010 | 10101011 |
| Row_8 | 01000111 | 11011101 |

## Query row
query_input: 10011001

## Formula Search

### Step_1
visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1..b0 | b7..b6 | 01 | 11 | partial |
| Row_2 | b1..b0 | b7..b6 | 01 | 01 | match |
| Row_3 | b1..b0 | b7..b6 | 01 | 01 | match |
| Row_4 | b1..b0 | b7..b6 | 10 | 10 | match |
| Row_5 | b1..b0 | b7..b6 | 01 | 01 | match |
| Row_6 | b1..b0 | b7..b6 | 11 | 11 | match |
| Row_7 | b1..b0 | b7..b6 | 10 | 10 | match |
| Row_8 | b1..b0 | b7..b6 | 11 | 11 | match |

evidence: movement(source=IN,source_bits=bit_1..bit_0,target=OUT,target_bits=bit_7..bit_6,matches=15/16)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+6,wraparound=false,inverted=false)
infer: movement(offset=+6,wraparound=false,support=15/16)
caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition,requires_later_output_validation]
decision: `SHL_6(IN)`
materialize: Col_1 := `SHL_6(IN)`

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5..b0,b7..b6 | b7..b2,b1..b0 | 100001 / 11 | 110001 / 11 | strong |
| Row_2 | b5..b0,b7..b6 | b7..b2,b1..b0 | 001001 / 11 | 011001 / 11 | strong |
| Row_3 | b5..b0,b7..b6 | b7..b2,b1..b0 | 001001 / 01 | 011001 / 01 | strong |
| Row_4 | b5..b0,b7..b6 | b7..b2,b1..b0 | 101110 / 01 | 101110 / 01 | match |
| Row_5 | b5..b0,b7..b6 | b7..b2,b1..b0 | 011101 / 00 | 011101 / 00 | match |
| Row_6 | b5..b0,b7..b6 | b7..b2,b1..b0 | 111111 / 01 | 111111 / 01 | match |
| Row_7 | b5..b0,b7..b6 | b7..b2,b1..b0 | 101010 / 11 | 101010 / 11 | match |
| Row_8 | b5..b0,b7..b6 | b7..b2,b1..b0 | 000111 / 01 | 110111 / 01 | strong |

evidence: movement(source=IN,source_bits=[bit_5..bit_0,bit_7..bit_6],target=OUT,target_bits=[bit_7..bit_2,bit_1..bit_0],matches=59/64)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+2,wraparound=true,inverted=false)
infer: movement(offset=+2,wraparound=true,support=59/64)
caveat_flags: [support_row_mismatch,extent_visible_positions_only,depends_on_later_composition,requires_later_output_validation]
decision: `ROTL_2(IN)`
materialize: Col_2 := `ROTL_2(IN)`

#### Step_1 materialization

materialize: support_rows(Col_1,Col_2)

| row | Col_1 = `SHL_6(IN)` full value | Col_2 = `ROTL_2(IN)` full value |
| --- | --- | --- |
| Row_1 | 01000000 | 10000111 |
| Row_2 | 01000000 | 00100111 |
| Row_3 | 01000000 | 00100101 |
| Row_4 | 10000000 | 10111001 |
| Row_5 | 01000000 | 01110100 |
| Row_6 | 11000000 | 11111101 |
| Row_7 | 10000000 | 10101011 |
| Row_8 | 11000000 | 00011101 |
### Step_2
visible: IN,OUT,query_input,Col_1,Col_2
sources: Col_1,Col_2
policy: OUT_check_only; OUT_not_operation_source


| row | checked bit positions | Col_2 = `ROTL_2(IN)` bits | Col_1 = `SHL_6(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b6..b3 | 0000 | 1000 | 1000 | 1000 | match |
| Row_2 | b7..b6,b4..b3 | 00 / 00 | 01 / 00 | 01 / 00 | 01 / 00 | match |
| Row_3 | b7..b6,b4..b3,b1 | 00 / 00 / 0 | 01 / 00 / 0 | 01 / 00 / 0 | 01 / 00 / 0 | match |
| Row_4 | b6,b2..b1 | 0 / 00 | 0 / 00 | 0 / 00 | 0 / 00 | match |
| Row_5 | b7,b3,b1..b0 | 0 / 0 / 00 | 0 / 0 / 00 | 0 / 0 / 00 | 0 / 0 / 00 | match |
| Row_6 | b1 | 0 | 0 | 0 | 0 | match |
| Row_7 | b6,b4,b2 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | match |
| Row_8 | b7..b5,b1 | 000 / 0 | 110 / 0 | 110 / 0 | 110 / 0 | match |

evidence: domain(operation=OR,control=Col_2,condition=0,result=follows,source=Col_1,target=OUT,matches=8/8)
source: Col_1,Col_2
target: OUT
check: OR_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT)

| row | checked bit positions | Col_2 = `ROTL_2(IN)` bits | Col_1 = `SHL_6(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7,b2..b0 | 1 / 111 | 0 / 000 | 1 / 111 | 1 / 111 | match |
| Row_2 | b5,b2..b0 | 1 / 111 | 0 / 000 | 1 / 111 | 1 / 111 | match |
| Row_3 | b5,b2,b0 | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 1 / 1 | 1 / 1 / 1 | match |
| Row_4 | b7,b5..b3,b0 | 1 / 111 / 1 | 1 / 000 / 0 | 1 / 111 / 1 | 1 / 111 / 1 | match |
| Row_5 | b6..b4,b2 | 111 / 1 | 100 / 0 | 111 / 1 | 111 / 1 | match |
| Row_6 | b7..b2,b0 | 111111 / 1 | 110000 / 0 | 111111 / 1 | 111111 / 1 | match |
| Row_7 | b7,b5,b3,b1..b0 | 1 / 1 / 1 / 11 | 1 / 0 / 0 / 00 | 1 / 1 / 1 / 11 | 1 / 1 / 1 / 11 | match |
| Row_8 | b4..b2,b0 | 111 / 1 | 000 / 0 | 111 / 1 | 111 / 1 | match |

evidence: domain(operation=OR,control=Col_2,condition=1,result=forced_to_1,target=OUT,matches=8/8)
source: Col_1,Col_2
target: OUT
check: OR_force_one
read_rule: shared_checked_positions(control,source,forced_output,OUT)
infer: domains(operation=OR,follow_domain=true,force_one_domain=true)
caveat_flags: [root_validation_resolves_prior_caveats]
decision: `OR(Col_1,Col_2)`
materialize: Col_3 := `OR(Col_1,Col_2)`

materialize: support_rows(Col_3)

| row | Col_3 = `OR(Col_1,Col_2)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 11000111 | 11000111 | match |
| Row_2 | 01100111 | 01100111 | match |
| Row_3 | 01100101 | 01100101 | match |
| Row_4 | 10111001 | 10111001 | match |
| Row_5 | 01110100 | 01110100 | match |
| Row_6 | 11111101 | 11111101 | match |
| Row_7 | 10101011 | 10101011 | match |
| Row_8 | 11011101 | 11011101 | match |
validate: root(Col_3,OUT)=all_match

## Found formula
Col_1 = `SHL_6(IN)`
Col_2 = `ROTL_2(IN)`
Col_3 = `OR(Col_1,Col_2)`

Full formula:

`OR(SHL_6(IN),ROTL_2(IN))`

## Formula replay
replay: query_input=10011001

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_6(IN)` | `SHL_6(10011001)` | `01000000` |
| Col_2 | `ROTL_2(IN)` | `ROTL_2(10011001)` | `01100110` |
| Col_3 | `OR(Col_1,Col_2)` | `OR(01000000,01100110)` | `01100110` |

## Boxed answer
\boxed{01100110}
