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
query_input = `10011001`

## Finding the formula

### Step 1
We are given input/output support rows and a query input.
I use IN as the operation source and compare candidates against OUT.

#### Checking Col_1
Visible high-bit movement: OUT[b7..b6] follows IN[b1..b0] on 7 of 8 support rows.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1..b0 | b7..b6 | 01 | 11 | mismatch |
| Row_2 | b1..b0 | b7..b6 | 01 | 01 | match |
| Row_3 | b1..b0 | b7..b6 | 01 | 01 | match |
| Row_4 | b1..b0 | b7..b6 | 10 | 10 | match |
| Row_5 | b1..b0 | b7..b6 | 01 | 01 | match |
| Row_6 | b1..b0 | b7..b6 | 11 | 11 | match |
| Row_7 | b1..b0 | b7..b6 | 10 | 10 | match |
| Row_8 | b1..b0 | b7..b6 | 11 | 11 | match |

The checked offset is +6: IN[b1..b0] lands at OUT[b7..b6]. These visible rows are not enough to establish the whole operation by themselves, but they give a consistent clue for this shifted operand. I will materialize Col_1 = `SHL_6(IN)` so the later OR composition can test how it combines with Col_2.

Col_1 = `SHL_6(IN)`

#### Checking Col_2
Visible shifted-wrap relation: OUT follows ROTL_2(IN) exactly on 4 of 8 support rows, with the other rows showing where a later OR can raise bits.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation with wraparound. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated rotation; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5..b0,b7..b6 | b7..b2,b1..b0 | 100001 / 11 | 110001 / 11 | mismatch |
| Row_2 | b5..b0,b7..b6 | b7..b2,b1..b0 | 001001 / 11 | 011001 / 11 | mismatch |
| Row_3 | b5..b0,b7..b6 | b7..b2,b1..b0 | 001001 / 01 | 011001 / 01 | mismatch |
| Row_4 | b5..b0,b7..b6 | b7..b2,b1..b0 | 101110 / 01 | 101110 / 01 | match |
| Row_5 | b5..b0,b7..b6 | b7..b2,b1..b0 | 011101 / 00 | 011101 / 00 | match |
| Row_6 | b5..b0,b7..b6 | b7..b2,b1..b0 | 111111 / 01 | 111111 / 01 | match |
| Row_7 | b5..b0,b7..b6 | b7..b2,b1..b0 | 101010 / 11 | 101010 / 11 | match |
| Row_8 | b5..b0,b7..b6 | b7..b2,b1..b0 | 000111 / 01 | 110111 / 01 | mismatch |

The checked offset is +2 with wraparound: IN[b5..b0] lands at checked positions b7..b2, and IN[b7..b6] lands at checked positions b1..b0. These visible rows are not enough to establish the whole operation by themselves, but they give a consistent clue for this rotated operand. I will materialize Col_2 = `ROTL_2(IN)` so the later OR composition can test how it combines with Col_1.

Col_2 = `ROTL_2(IN)`

#### Step 1 materialization

Materializing the Step 1 columns on the support rows gives:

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

### Step 2
At this point the proof has IN, OUT support rows, the query input, Col_1, and Col_2.
I use Col_1 and Col_2 as operation sources and compare candidates against OUT.

Follow-domain evidence: where Col_2 is 0, support output OUT follows Col_1.

Under condition Col_2 = `ROTL_2(IN)`, I compare Col_1 = `SHL_6(IN)` against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_2`, `Col_1`, `expected OUT bits`, and `OUT bits` are all read at those same positions.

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

Force-one-domain evidence: where Col_2 is 1, support output OUT is forced to 1 on the supported positions.

Under condition Col_2 = `ROTL_2(IN)`, I compare Col_1 = `SHL_6(IN)` against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_2`, `Col_1`, `forced OUT bits`, and `OUT bits` are all read at those same positions.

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

When Col_2 is 0, OUT follows Col_1. When Col_2 is 1, OUT is forced to 1. That is OR with Col_2, so I materialize:

Col_3 = `OR(Col_1,Col_2)`

Materializing Col_3 on the support rows gives:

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

Col_3 matches support output OUT on every support row.

## Formula found

Col_1 = `SHL_6(IN)`
Col_2 = `ROTL_2(IN)`
Col_3 = `OR(Col_1,Col_2)`

Full formula:

`OR(SHL_6(IN), ROTL_2(IN))`

## Applying the formula to the query

query_input = `10011001`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_6(IN)` | `SHL_6(10011001)` | `01000000` |
| Col_2 | `ROTL_2(IN)` | `ROTL_2(10011001)` | `01100110` |
| Col_3 | `OR(Col_1,Col_2)` | `OR(01000000,01100110)` | `01100110` |

## Boxed answer
\boxed{01100110}
