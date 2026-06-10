# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 00110001 | 00010011 |
| Row_2 | 00001001 | 00010000 |
| Row_3 | 01010110 | 01100101 |
| Row_4 | 01010001 | 00010101 |
| Row_5 | 01110100 | 01000111 |
| Row_6 | 10100110 | 01101010 |
| Row_7 | 10111000 | 10001011 |
| Row_8 | 01100100 | 01000110 |
| Row_9 | 01011011 | 00110101 |

## Query row
query_input: 01001000

## Formula Search

### Step_1
visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b3..b0,b7..b4 | b7..b0 | 0001 / 0011 | 0001 / 0011 | match |
| Row_2 | b3..b0,b7..b4 | b7..b0 | 1001 / 0000 | 0001 / 0000 | mismatch |
| Row_3 | b3..b0,b7..b4 | b7..b0 | 0110 / 0101 | 0110 / 0101 | match |
| Row_4 | b3..b0,b7..b4 | b7..b0 | 0001 / 0101 | 0001 / 0101 | match |
| Row_5 | b3..b0,b7..b4 | b7..b0 | 0100 / 0111 | 0100 / 0111 | match |
| Row_6 | b3..b0,b7..b4 | b7..b0 | 0110 / 1010 | 0110 / 1010 | match |
| Row_7 | b3..b0,b7..b4 | b7..b0 | 1000 / 1011 | 1000 / 1011 | match |
| Row_8 | b3..b0,b7..b4 | b7..b0 | 0100 / 0110 | 0100 / 0110 | match |
| Row_9 | b3..b0,b7..b4 | b7..b0 | 1011 / 0101 | 0011 / 0101 | mismatch |

evidence: movement(source=IN,source_bits=(bit_3..bit_0,bit_7..bit_4),target=OUT,target_bits=bit_7..bit_0,matches=7/9)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+4,wraparound=true,inverted=false)
infer: movement(offset=+4,wraparound=true,support=7/9)
caveat_flags: [partial_support,row_mismatch,visible_positions_only,composition_dependent]
decision: `ROTL_4(IN)`
materialize: Col_1 := `ROTL_4(IN)`

#### Col_2 evidence

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | b7 | 1 | 0 | 0 | match |
| Row_2 | b0 | b7 | 1 | 0 | 0 | match |
| Row_3 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_4 | b0 | b7 | 1 | 0 | 0 | match |
| Row_5 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_6 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_7 | b0 | b7 | 0 | 1 | 1 | match |
| Row_8 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_9 | b0 | b7 | 1 | 0 | 0 | match |

evidence: inverted_movement(source=IN,source_bits=bit_0,target=OUT,target_bits=bit_7,matches=5/9)
source: IN
target: OUT
check: inverted_movement
read_rule: source_bits_to_target_bits(offset=+7,wraparound=false,inverted=true)
audit_note:
  anchor_id: 567e3da4
  location: Col_2 evidence
  issue_type: source_anchor_inconsistency
  observed: top_bit_inversion_table_matches=5/9; natural_prose_claim=6/9
  exposed_by: symbolic_normalization
  action: preserve_table_facts; review_before_strict_oracle

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | NOT_SHL_7 low fill | b6..b4,b1..b0 | 111 / 11 | 001 / 11 | mismatch |
| Row_2 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010000 | mismatch |
| Row_3 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1100101 | mismatch |
| Row_4 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010101 | mismatch |
| Row_5 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1000111 | mismatch |
| Row_6 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1101010 | mismatch |
| Row_7 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0001011 | mismatch |
| Row_8 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1000110 | mismatch |
| Row_9 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0110101 | mismatch |

evidence: fixed_fill(operation=NOT_SHL_7(IN),fill_region=bit_6..bit_0,fill_value=1,matches=0/9)
source: IN
target: OUT
check: fixed_fill
read_rule: fixed_region_to_checked_positions(fill_region=bit_6..bit_0,checked_positions=visible_table_positions,fill_value=1)

infer: inverted_movement(offset=+7,wraparound=false,support=5/9); fixed_fill(fill_region=bit_6..bit_0,fill_value=1,support=0/9)
caveat_flags: [weak_support,row_mismatch,composition_masked_fixed_fill,not_standalone_output_proof,source_anchor_count_inconsistency]
decision: `NOT_SHL_7(IN)`
materialize: Col_2 := `NOT_SHL_7(IN)`

#### Step_1 materialization

materialize: support_rows(Col_1,Col_2)

| row | Col_1 = `ROTL_4(IN)` full value | Col_2 = `NOT_SHL_7(IN)` full value |
| --- | --- | --- |
| Row_1 | 00010011 | 01111111 |
| Row_2 | 10010000 | 01111111 |
| Row_3 | 01100101 | 11111111 |
| Row_4 | 00010101 | 01111111 |
| Row_5 | 01000111 | 11111111 |
| Row_6 | 01101010 | 11111111 |
| Row_7 | 10001011 | 11111111 |
| Row_8 | 01000110 | 11111111 |
| Row_9 | 10110101 | 01111111 |

### Step_2
visible: IN,OUT,query_input,Col_1,Col_2
sources: Col_1,Col_2

policy: OUT_check_only; OUT_not_operation_source

| row | checked bit positions | Col_2 = `NOT_SHL_7(IN)` bits | Col_1 = `ROTL_4(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | 0 | 0 | 0 | 0 | match |
| Row_2 | b7 | 0 | 1 | 0 | 0 | match |
| Row_4 | b7 | 0 | 0 | 0 | 0 | match |
| Row_9 | b7 | 0 | 1 | 0 | 0 | match |

evidence: domain(operation=AND,control=Col_2,condition=0,result=forced_to_0,target=OUT,matches=4/4)
source: Col_1,Col_2
target: OUT
check: AND_force_zero
read_rule: shared_checked_positions(control,source,forced_output,OUT)

| row | checked bit positions | Col_2 = `NOT_SHL_7(IN)` bits | Col_1 = `ROTL_4(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b6..b0 | 1111111 | 0010011 | 0010011 | 0010011 | match |
| Row_2 | b6..b0 | 1111111 | 0010000 | 0010000 | 0010000 | match |
| Row_3 | b7..b0 | 11111111 | 01100101 | 01100101 | 01100101 | match |
| Row_4 | b6..b0 | 1111111 | 0010101 | 0010101 | 0010101 | match |
| Row_5 | b7..b0 | 11111111 | 01000111 | 01000111 | 01000111 | match |
| Row_6 | b7..b0 | 11111111 | 01101010 | 01101010 | 01101010 | match |
| Row_7 | b7..b0 | 11111111 | 10001011 | 10001011 | 10001011 | match |
| Row_8 | b7..b0 | 11111111 | 01000110 | 01000110 | 01000110 | match |
| Row_9 | b6..b0 | 1111111 | 0110101 | 0110101 | 0110101 | match |

evidence: domain(operation=AND,control=Col_2,condition=1,result=follows,source=Col_1,target=OUT,matches=9/9)
source: Col_1,Col_2
target: OUT
check: AND_follow
read_rule: shared_checked_positions(control,source,expected_output,OUT)
infer: domains(operation=AND,force_zero_domain=true,follow_domain=true)
caveat_flags: [none]
decision: `AND(Col_1,Col_2)`
materialize: Col_3 := `AND(Col_1,Col_2)`

validate: support_rows(Col_3,OUT)

| row | Col_3 = `AND(Col_1,Col_2)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00010011 | 00010011 | match |
| Row_2 | 00010000 | 00010000 | match |
| Row_3 | 01100101 | 01100101 | match |
| Row_4 | 00010101 | 00010101 | match |
| Row_5 | 01000111 | 01000111 | match |
| Row_6 | 01101010 | 01101010 | match |
| Row_7 | 10001011 | 10001011 | match |
| Row_8 | 01000110 | 01000110 | match |
| Row_9 | 00110101 | 00110101 | match |

validate: root(Col_3,OUT)=all_match

## Found formula

Col_1 = `ROTL_4(IN)`
Col_2 = `NOT_SHL_7(IN)`
Col_3 = `AND(Col_1,Col_2)`

Full formula:

`AND(ROTL_4(IN),NOT_SHL_7(IN))`

## Formula replay

replay: query_input=01001000

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `ROTL_4(IN)` | `ROTL_4(01001000)` | `10000100` |
| Col_2 | `NOT_SHL_7(IN)` | `NOT_SHL_7(01001000)` | `11111111` |
| Col_3 | `AND(Col_1,Col_2)` | `AND(10000100,11111111)` | `10000100` |

## Final answer

### Boxed answer

\boxed{10000100}
