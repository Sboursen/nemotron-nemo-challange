# Bit manipulation proof

## Support rows

| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 10100011 | 10010111 |
| Row_2 | 01111011 | 10111001 |
| Row_3 | 00110100 | 11010110 |
| Row_4 | 11000011 | 01011101 |
| Row_5 | 10000011 | 11010001 |
| Row_6 | 10011001 | 01000111 |
| Row_7 | 11010100 | 00010010 |
| Row_8 | 10100110 | 11011101 |

## Query row

query_input: 00111000

## Formula Search

### Step_1

visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b6 | b2 | 0 | 1 | 1 | match |
| Row_2 | b6 | b2 | 1 | 0 | 0 | match |
| Row_3 | b6 | b2 | 0 | 1 | 1 | match |
| Row_4 | b6 | b2 | 1 | 0 | 1 | mismatch |
| Row_5 | b6 | b2 | 0 | 1 | 0 | mismatch |
| Row_6 | b6 | b2 | 0 | 1 | 1 | match |
| Row_7 | b6 | b2 | 1 | 0 | 0 | match |
| Row_8 | b6 | b2 | 0 | 1 | 1 | match |

evidence: inverted_movement(source=IN,source_bits=bit_6,target=OUT,target_bits=bit_2,matches=6/8)
source: IN
target: OUT
check: inverted_movement
read_rule: source_bits_to_target_bits(offset=-4,wraparound=true,inverted=true)
infer: inverted_movement(offset=-4,wraparound=true,support=6/8)
caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]
decision: `NOT_ROTL_4(IN)`
materialize: Col_1 := `NOT_ROTL_4(IN)`

materialize: Col_1

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | b0 | 1 | 1 | match |
| Row_2 | b7 | b0 | 0 | 1 | mismatch |
| Row_3 | b7 | b0 | 0 | 0 | match |
| Row_4 | b7 | b0 | 1 | 1 | match |
| Row_5 | b7 | b0 | 1 | 1 | match |
| Row_6 | b7 | b0 | 1 | 1 | match |
| Row_7 | b7 | b0 | 1 | 0 | mismatch |
| Row_8 | b7 | b0 | 1 | 1 | match |

evidence: movement(source=IN,source_bits=bit_7,target=OUT,target_bits=bit_0,matches=6/8)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+1,wraparound=true,inverted=false)
infer: movement(offset=+1,wraparound=true,support=6/8)
caveat_flags: [support_partial,support_row_mismatch,extent_visible_positions_only,depends_on_later_composition]
decision: `ROTL_1(IN)`
materialize: Col_2 := `ROTL_1(IN)`

materialize: Col_2

#### Col_3 evidence

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | NOT_SHR_3 high fill | b7 | 1 | 1 | match |
| Row_2 | NOT_SHR_3 high fill | b7 | 1 | 1 | match |
| Row_3 | NOT_SHR_3 high fill | b7 | 1 | 1 | match |
| Row_4 | NOT_SHR_3 high fill | b7 | 1 | 0 | mismatch |
| Row_5 | NOT_SHR_3 high fill | b7 | 1 | 1 | match |
| Row_6 | NOT_SHR_3 high fill | b7 | 1 | 0 | mismatch |
| Row_7 | NOT_SHR_3 high fill | b7 | 1 | 0 | mismatch |
| Row_8 | NOT_SHR_3 high fill | b7 | 1 | 1 | match |

evidence: fixed_fill(operation=NOT_SHR_3(IN),fill_region=bit_7..bit_5,fill_value=1,matches=5/8)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_7..bit_5,checked_positions=extent_selected_positions_only,fill_value=1)

evidence: subcheck(fixed_fill,checked_positions=bit_7)

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b3 | b0 | 0 | 1 | 1 | match |
| Row_2 | b3 | b0 | 1 | 0 | 1 | mismatch |
| Row_3 | b3 | b0 | 0 | 1 | 0 | mismatch |
| Row_4 | b3 | b0 | 0 | 1 | 1 | match |
| Row_5 | b3 | b0 | 0 | 1 | 1 | match |
| Row_6 | b3 | b0 | 1 | 0 | 1 | mismatch |
| Row_7 | b3 | b0 | 0 | 1 | 0 | mismatch |
| Row_8 | b3 | b0 | 0 | 1 | 1 | match |

evidence: inverted_movement(source=IN,source_bits=bit_3,target=OUT,target_bits=bit_0,matches=4/8)
source: IN
target: OUT
check: inverted_movement
read_rule: source_bits_to_target_bits(offset=-3,wraparound=false,inverted=true)

evidence: subcheck(inverted_movement,checked_positions=bit_0)
infer: fixed_fill(fill_region=bit_7..bit_5,fill_value=1,support=5/8); inverted_movement(offset=-3,wraparound=false,support=4/8)
caveat_flags: [support_weak,support_partial,support_row_mismatch,extent_selected_positions_only,depends_on_later_composition]
decision: `NOT_SHR_3(IN)`
materialize: Col_3 := `NOT_SHR_3(IN)`

materialize: Col_3

#### Col_4 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b4 | b5 | 0 | 0 | match |
| Row_2 | b4 | b5 | 1 | 1 | match |
| Row_3 | b4 | b5 | 1 | 0 | mismatch |
| Row_4 | b4 | b5 | 0 | 0 | match |
| Row_5 | b4 | b5 | 0 | 0 | match |
| Row_6 | b4 | b5 | 1 | 0 | mismatch |
| Row_7 | b4 | b5 | 1 | 0 | mismatch |
| Row_8 | b4 | b5 | 0 | 0 | match |

evidence: movement(source=IN,source_bits=bit_4,target=OUT,target_bits=bit_5,matches=5/8)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+1,wraparound=false,inverted=false)

evidence: subcheck(movement,checked_positions=bit_5)

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHL_1 low fill | b0 | 0 | 1 | mismatch |
| Row_2 | SHL_1 low fill | b0 | 0 | 1 | mismatch |
| Row_3 | SHL_1 low fill | b0 | 0 | 0 | match |
| Row_4 | SHL_1 low fill | b0 | 0 | 1 | mismatch |
| Row_5 | SHL_1 low fill | b0 | 0 | 1 | mismatch |
| Row_6 | SHL_1 low fill | b0 | 0 | 1 | mismatch |
| Row_7 | SHL_1 low fill | b0 | 0 | 0 | match |
| Row_8 | SHL_1 low fill | b0 | 0 | 1 | mismatch |

evidence: fixed_fill(operation=SHL_1(IN),fill_region=bit_0,fill_value=0,matches=2/8)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_0,checked_positions=extent_selected_positions_only,fill_value=0)

evidence: subcheck(fixed_fill,checked_positions=bit_0)
infer: movement(offset=+1,wraparound=false,support=5/8); fixed_fill(fill_region=bit_0,fill_value=0,support=2/8)
caveat_flags: [support_partial,support_row_mismatch,extent_selected_positions_only,fixed_fill_masked_by_composition,depends_on_later_composition]
decision: `SHL_1(IN)`
materialize: Col_4 := `SHL_1(IN)`

materialize: Col_4

#### Col_5 evidence

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHR_3 high fill | b5 | 0 | 0 | match |
| Row_2 | SHR_3 high fill | b5 | 0 | 1 | mismatch |
| Row_3 | SHR_3 high fill | b5 | 0 | 0 | match |
| Row_4 | SHR_3 high fill | b5 | 0 | 0 | match |
| Row_5 | SHR_3 high fill | b5 | 0 | 0 | match |
| Row_6 | SHR_3 high fill | b5 | 0 | 0 | match |
| Row_7 | SHR_3 high fill | b5 | 0 | 0 | match |
| Row_8 | SHR_3 high fill | b5 | 0 | 0 | match |

evidence: fixed_fill(operation=SHR_3(IN),fill_region=bit_7..bit_5,fill_value=0,matches=7/8)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_7..bit_5,checked_positions=extent_selected_positions_only,fill_value=0)

evidence: subcheck(fixed_fill,checked_positions=bit_5)

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b6 | b3 | 0 | 0 | match |
| Row_2 | b6 | b3 | 1 | 1 | match |
| Row_3 | b6 | b3 | 0 | 0 | match |
| Row_4 | b6 | b3 | 1 | 1 | match |
| Row_5 | b6 | b3 | 0 | 0 | match |
| Row_6 | b6 | b3 | 0 | 0 | match |
| Row_7 | b6 | b3 | 1 | 0 | mismatch |
| Row_8 | b6 | b3 | 0 | 1 | mismatch |

evidence: movement(source=IN,source_bits=bit_6,target=OUT,target_bits=bit_3,matches=6/8)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=-3,wraparound=false,inverted=false)

evidence: subcheck(movement,checked_positions=bit_3)
infer: fixed_fill(fill_region=bit_7..bit_5,fill_value=0,support=7/8); movement(offset=-3,wraparound=false,support=6/8)
caveat_flags: [support_partial,support_row_mismatch,extent_selected_positions_only,depends_on_later_composition]
decision: `SHR_3(IN)`
materialize: Col_5 := `SHR_3(IN)`

materialize: Col_5

materialize: support_rows(Col_1,Col_2,Col_3,Col_4,Col_5)

| row | Col_1 = `NOT_ROTL_4(IN)` full value | Col_2 = `ROTL_1(IN)` full value | Col_3 = `NOT_SHR_3(IN)` full value | Col_4 = `SHL_1(IN)` full value | Col_5 = `SHR_3(IN)` full value |
| --- | --- | --- | --- | --- | --- |
| Row_1 | 11000101 | 01000111 | 11101011 | 01000110 | 00010100 |
| Row_2 | 01001000 | 11110110 | 11110000 | 11110110 | 00001111 |
| Row_3 | 10111100 | 01101000 | 11111001 | 01101000 | 00000110 |
| Row_4 | 11000011 | 10000111 | 11100111 | 10000110 | 00011000 |
| Row_5 | 11000111 | 00000111 | 11101111 | 00000110 | 00010000 |
| Row_6 | 01100110 | 00110011 | 11101100 | 00110010 | 00010011 |
| Row_7 | 10110010 | 10101001 | 11100101 | 10101000 | 00011010 |
| Row_8 | 10010101 | 01001101 | 11101011 | 01001100 | 00010100 |

### Step_2

visible: IN,OUT,query_input,Col_1,Col_2,Col_3,Col_4,Col_5
sources: Col_2,Col_3,Col_4,Col_5
policy: OUT_check_only; OUT_not_operation_source

#### Col_6 evidence

| row | checked bit positions | Col_2 = `ROTL_1(IN)` bits | Col_3 = `NOT_SHR_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b2 | 1 | 0 | 1 | 1 | match |
| Row_6 | b1,b0 | 11 | 00 | 11 | 11 | match |
| Row_8 | b2 | 1 | 0 | 1 | 1 | match |

evidence: domain(operation=OR,control=Col_3,condition=0,result=follows,source=Col_2,target=OUT,matches=3/3)
source: Col_2,Col_3
target: OUT
check: OR_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT); extent_selected_positions_only

evidence: domain_group(OR_follow)

| row | checked bit positions | Col_2 = `ROTL_1(IN)` bits | Col_3 = `NOT_SHR_3(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7,b1,b0 | 011 | 111 | 111 | 111 | match |
| Row_2 | b7,b5,b4 | 111 | 111 | 111 | 111 | match |
| Row_3 | b7,b6,b4 | 010 | 111 | 111 | 111 | match |
| Row_4 | b6,b2,b0 | 011 | 111 | 111 | 111 | match |
| Row_5 | b7,b6,b0 | 001 | 111 | 111 | 111 | match |
| Row_6 | b6,b2 | 00 | 11 | 11 | 11 | match |
| Row_8 | b7,b6,b3,b0 | 0111 | 1111 | 1111 | 1111 | match |

evidence: domain(operation=OR,control=Col_3,condition=1,result=forced_to_1,target=OUT,matches=7/7)
source: Col_2,Col_3
target: OUT
check: OR_force_one
read_rule: shared_checked_positions(control,source,forced_output,OUT); extent_selected_positions_only

evidence: domain_group(OR_force_one)

infer: domains(operation=OR,follow_domain=true,force_one_domain=true)
caveat_flags: [extent_selected_positions_only,target_intermediate_not_output]
decision: `OR(Col_2,Col_3)`
materialize: Col_6 := `OR(Col_2,Col_3)`

materialize: Col_6

#### Col_7 evidence

| row | checked bit positions | Col_4 = `SHL_1(IN)` bits | Col_5 = `SHR_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b5,b3,b1 | 001 | 000 | 001 | 001 | match |
| Row_2 | b7,b5,b4 | 111 | 000 | 111 | 111 | match |
| Row_3 | b6,b0 | 10 | 00 | 10 | 10 | match |
| Row_4 | b5,b2 | 01 | 00 | 01 | 01 | match |
| Row_5 | b5,b3 | 00 | 00 | 00 | 00 | match |
| Row_6 | b7,b3 | 00 | 00 | 00 | 00 | match |
| Row_7 | b6,b2,b0 | 000 | 000 | 000 | 000 | match |
| Row_8 | b6,b5,b3,b1 | 1010 | 0000 | 1010 | 1010 | match |

evidence: domain(operation=XOR,control=Col_5,condition=0,result=follows,source=Col_4,target=OUT,matches=8/8)
source: Col_4,Col_5
target: OUT
check: XOR_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT); extent_selected_positions_only

evidence: domain_group(XOR_follow)

| row | checked bit positions | Col_4 = `SHL_1(IN)` bits | Col_5 = `SHR_3(IN)` bits | NOT Col_4 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b4 | 0 | 1 | 1 | 1 | match |
| Row_2 | b3,b2,b1,b0 | 0110 | 1111 | 1001 | 1001 | match |
| Row_3 | b2,b1 | 00 | 11 | 11 | 11 | match |
| Row_4 | b4,b3 | 00 | 11 | 11 | 11 | match |
| Row_5 | b4 | 0 | 1 | 1 | 1 | match |
| Row_6 | b4,b0 | 10 | 11 | 01 | 01 | match |
| Row_7 | b4,b3,b1 | 010 | 111 | 101 | 101 | match |
| Row_8 | b4 | 0 | 1 | 1 | 1 | match |

evidence: domain(operation=XOR,control=Col_5,condition=1,result=inverts,source=Col_4,target=OUT,matches=8/8)
source: Col_4,Col_5
target: OUT
check: XOR_invert
read_rule: shared_checked_positions(control,source,inverted_source,OUT); extent_selected_positions_only

evidence: domain_group(XOR_invert)

infer: domains(operation=XOR,follow_domain=true,invert_domain=true)
caveat_flags: [extent_selected_positions_only,target_intermediate_not_output]
decision: `XOR(Col_4,Col_5)`
materialize: Col_7 := `XOR(Col_4,Col_5)`

materialize: Col_7

materialize: support_rows(Col_6,Col_7)

| row | Col_6 = `OR(Col_2,Col_3)` full value | Col_7 = `XOR(Col_4,Col_5)` full value |
| --- | --- | --- |
| Row_1 | 11101111 | 01010010 |
| Row_2 | 11110110 | 11111001 |
| Row_3 | 11111001 | 01101110 |
| Row_4 | 11100111 | 10011110 |
| Row_5 | 11101111 | 00010110 |
| Row_6 | 11111111 | 00100001 |
| Row_7 | 11101101 | 10110010 |
| Row_8 | 11101111 | 01011000 |

### Step_3

visible: IN,OUT,query_input,Col_1,Col_2,Col_3,Col_4,Col_5,Col_6,Col_7
sources: Col_1,Col_6

| row | checked bit positions | Col_1 = `NOT_ROTL_4(IN)` bits | Col_6 = `OR(Col_2,Col_3)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7,b5,b3,b2,b0 | 10011 | 11111 | 10011 | 10011 | match |
| Row_2 | b2,b1 | 00 | 11 | 00 | 00 | match |
| Row_3 | b7,b4,b0 | 110 | 111 | 110 | 110 | match |
| Row_4 | b6,b5,b0 | 101 | 111 | 101 | 101 | match |
| Row_5 | b7,b6,b5,b3,b0 | 11001 | 11111 | 11001 | 11001 | match |
| Row_6 | b7,b6,b4,b3,b2,b1 | 010011 | 111111 | 010011 | 010011 | match |
| Row_7 | b6,b3,b2,b0 | 0000 | 1111 | 0000 | 0000 | match |
| Row_8 | b7,b5,b2,b1,b0 | 10101 | 11111 | 10101 | 10101 | match |

policy: OUT_check_only; OUT_not_operation_source

evidence: domain(operation=AND,control=Col_6,condition=1,result=follows,source=Col_1,target=OUT,matches=8/8)
source: Col_1,Col_6
target: OUT
check: AND_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT); extent_selected_positions_only

evidence: domain_group(AND_follow)

infer: domains(operation=AND,force_zero_domain=false,follow_domain=true)
caveat_flags: [extent_selected_positions_only,target_intermediate_not_output,missing_force_zero_domain]
decision: `AND(Col_1,Col_6)`
materialize: Col_8 := `AND(Col_1,Col_6)`

materialize: Col_8

| row | Col_8 = `AND(Col_1,Col_6)` full value |
| --- | --- |
| Row_1 | 11000101 |
| Row_2 | 01000000 |
| Row_3 | 10111000 |
| Row_4 | 11000011 |
| Row_5 | 11000111 |
| Row_6 | 01100110 |
| Row_7 | 10100000 |
| Row_8 | 10000101 |

### Step_4

visible: IN,OUT,query_input,Col_1,Col_2,Col_3,Col_4,Col_5,Col_6,Col_7,Col_8
sources: Col_7,Col_8

policy: OUT_check_only; OUT_not_operation_source

| row | checked bit positions | Col_7 = `XOR(Col_4,Col_5)` bits | Col_8 = `AND(Col_1,Col_6)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 01010010 | 11000101 | 10010111 | 10010111 | match |
| Row_2 | b7..b0 | 11111001 | 01000000 | 10111001 | 10111001 | match |
| Row_3 | b7..b0 | 01101110 | 10111000 | 11010110 | 11010110 | match |
| Row_4 | b7..b0 | 10011110 | 11000011 | 01011101 | 01011101 | match |
| Row_5 | b7..b0 | 00010110 | 11000111 | 11010001 | 11010001 | match |
| Row_6 | b7..b0 | 00100001 | 01100110 | 01000111 | 01000111 | match |
| Row_7 | b7..b0 | 10110010 | 10100000 | 00010010 | 00010010 | match |
| Row_8 | b7..b0 | 01011000 | 10000101 | 11011101 | 11011101 | match |

evidence: root(operation=XOR,sources=Col_7,Col_8,target=OUT,matches=8/8)
source: Col_7,Col_8
target: OUT
check: XOR_full_width_root_validation
read_rule: shared_checked_positions(bit_7..bit_0,Col_7,Col_8,expected_output,OUT)
infer: root(operation=XOR,support=8/8)
caveat_flags: [root_validation_resolves_prior_caveats]
decision: `XOR(Col_7,Col_8)`
materialize: Col_9 := `XOR(Col_7,Col_8)`

materialize: Col_9

validate: root(Col_9,OUT)=all_match

| row | Col_9 = `XOR(Col_7,Col_8)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 10010111 | 10010111 | match |
| Row_2 | 10111001 | 10111001 | match |
| Row_3 | 11010110 | 11010110 | match |
| Row_4 | 01011101 | 01011101 | match |
| Row_5 | 11010001 | 11010001 | match |
| Row_6 | 01000111 | 01000111 | match |
| Row_7 | 00010010 | 00010010 | match |
| Row_8 | 11011101 | 11011101 | match |

## Found formula

Col_1 = `NOT_ROTL_4(IN)`
Col_2 = `ROTL_1(IN)`
Col_3 = `NOT_SHR_3(IN)`
Col_4 = `SHL_1(IN)`
Col_5 = `SHR_3(IN)`
Col_6 = `OR(Col_2,Col_3)`
Col_7 = `XOR(Col_4,Col_5)`
Col_8 = `AND(Col_1,Col_6)`
Col_9 = `XOR(Col_7,Col_8)`

Full formula:

`XOR(XOR(SHL_1(IN),SHR_3(IN)),AND(NOT_ROTL_4(IN),OR(ROTL_1(IN),NOT_SHR_3(IN))))`

## Formula replay

replay: query_input=00111000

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

## Boxed answer

\boxed{00001111}
