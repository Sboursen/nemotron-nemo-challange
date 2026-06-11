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
query_input = `11101000`

## Finding the formula

### Step 1
The support rows show the relationship between IN and OUT, and the query input is provided.
Sources: IN. OUT is check data only, not an operation source.

#### Checking Col_1
Status: complete visible support; all checked rows match.
Legend: IN bits are read at source IN positions; OUT bits are read from support-row OUT at checked OUT positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b2..b0,b7..b3 | b7..b5,b4..b0 | 101 / 10101 | 101 / 10101 | match |
| Row_2 | b2..b0,b7..b3 | b7..b5,b4..b0 | 100 / 00001 | 100 / 00001 | match |
| Row_3 | b2..b0,b7..b3 | b7..b5,b4..b0 | 110 / 01011 | 110 / 01011 | match |
| Row_4 | b2..b0,b7..b3 | b7..b5,b4..b0 | 100 / 11001 | 100 / 11001 | match |
| Row_5 | b2..b0,b7..b3 | b7..b5,b4..b0 | 010 / 11001 | 010 / 11001 | match |
| Row_6 | b2..b0,b7..b3 | b7..b5,b4..b0 | 101 / 11011 | 101 / 11011 | match |
| Row_7 | b2..b0,b7..b3 | b7..b5,b4..b0 | 111 / 01011 | 111 / 01011 | match |

Mapping: offset +5 with wraparound; IN[b2..b0] lands at OUT[b7..b5], and IN[b7..b3] wraps into OUT[b4..b0].

Col_1 = `ROTL_5(IN)`

Root check: materializing Col_1 on support rows gives:

| row | Col_1 = `ROTL_5(IN)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 10110101 | 10110101 | match |
| Row_2 | 10000001 | 10000001 | match |
| Row_3 | 11001011 | 11001011 | match |
| Row_4 | 10011001 | 10011001 | match |
| Row_5 | 01011001 | 01011001 | match |
| Row_6 | 10111011 | 10111011 | match |
| Row_7 | 11101011 | 11101011 | match |

Root check: Col_1 matches OUT on all support rows.

## Formula found

Col_1 = `ROTL_5(IN)`

Full formula:

`ROTL_5(IN)`

## Applying the formula to the query

query_input = `11101000`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `ROTL_5(IN)` | `ROTL_5(11101000)` | `00011101` |

## Boxed answer
\boxed{00011101}
