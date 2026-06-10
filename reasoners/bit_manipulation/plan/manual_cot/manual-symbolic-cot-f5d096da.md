# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 10101101 | 10110101 |
| Row_2 | 00001100 | 10000001 |
| Row_3 | 01011110 | 11001011 |
| Row_4 | 11001100 | 10011001 |
| Row_5 | 11001010 | 01011001 |
| Row_6 | 11011101 | 10111011 |
| Row_7 | 01011111 | 11101011 |

## Query row
query_input: 11101000

## Formula Search

### Step_1
visible: IN,OUT,query_input
sources: IN
policy: OUT_check_only; OUT_not_operation_source

#### Col_1 evidence

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b2..b0,b7..b3 | b7..b5,b4..b0 | 101 / 10101 | 101 / 10101 | match |
| Row_2 | b2..b0,b7..b3 | b7..b5,b4..b0 | 100 / 00001 | 100 / 00001 | match |
| Row_3 | b2..b0,b7..b3 | b7..b5,b4..b0 | 110 / 01011 | 110 / 01011 | match |
| Row_4 | b2..b0,b7..b3 | b7..b5,b4..b0 | 100 / 11001 | 100 / 11001 | match |
| Row_5 | b2..b0,b7..b3 | b7..b5,b4..b0 | 010 / 11001 | 010 / 11001 | match |
| Row_6 | b2..b0,b7..b3 | b7..b5,b4..b0 | 101 / 11011 | 101 / 11011 | match |
| Row_7 | b2..b0,b7..b3 | b7..b5,b4..b0 | 111 / 01011 | 111 / 01011 | match |

evidence: movement(source=IN,source_bits=[bit_2..bit_0,bit_7..bit_3],target=OUT,target_bits=[bit_7..bit_5,bit_4..bit_0],matches=7/7)
source: IN
target: OUT
check: movement
read_rule: source_bits_to_target_bits(offset=+5,wraparound=true,inverted=false)
infer: movement(offset=+5,wraparound=true,support=7/7)
caveat_flags: [none]
decision: `ROTL_5(IN)`
materialize: Col_1 := `ROTL_5(IN)`

materialize: support_rows(Col_1)

| row | Col_1 = `ROTL_5(IN)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 10110101 | 10110101 | match |
| Row_2 | 10000001 | 10000001 | match |
| Row_3 | 11001011 | 11001011 | match |
| Row_4 | 10011001 | 10011001 | match |
| Row_5 | 01011001 | 01011001 | match |
| Row_6 | 10111011 | 10111011 | match |
| Row_7 | 11101011 | 11101011 | match |

validate: root(Col_1,OUT)=all_match

## Found formula

Col_1 = `ROTL_5(IN)`

Full formula:

`ROTL_5(IN)`

## Formula replay

replay: query_input=11101000

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `ROTL_5(IN)` | `ROTL_5(11101000)` | `00011101` |

## Final answer

### Boxed answer

\boxed{00011101}
