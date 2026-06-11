# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 00100111 | 00111010 |
| Row_2 | 00111000 | 11000011 |
| Row_3 | 10111110 | 11111011 |
| Row_4 | 01111101 | 11101111 |
| Row_5 | 00001101 | 01101000 |
| Row_6 | 11010001 | 10000101 |
| Row_7 | 11011001 | 11000101 |
| Row_8 | 01011110 | 11110101 |
| Row_9 | 01100010 | 00010110 |

## Query row
query_input = `11100100`

## Finding the formula

### Step 1
We are given input/output support rows and a query input.
I use IN as the operation source and compare candidates against OUT.

#### Checking Col_1
Visible movement support: OUT[b4] follows IN[b1] on every support row.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | b4 | 1 | 1 | match |
| Row_2 | b1 | b4 | 0 | 0 | match |
| Row_3 | b1 | b4 | 1 | 1 | match |
| Row_4 | b1 | b4 | 0 | 0 | match |
| Row_5 | b1 | b4 | 0 | 0 | match |
| Row_6 | b1 | b4 | 0 | 0 | match |
| Row_7 | b1 | b4 | 0 | 0 | match |
| Row_8 | b1 | b4 | 1 | 1 | match |
| Row_9 | b1 | b4 | 1 | 1 | match |

Visible fixed-zero support for the low region:

I check that `SHL_3(IN)` has a low zero-fill region against the listed OUT positions inside that region.

This table checks fixed-fill positions. `fixed-effect region` names the operation-implied region; `checked bit positions` names the support-row OUT positions actually checked in that row.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHL_3 low fill | b2,b0 | 0 / 0 | 0 / 0 | match |
| Row_2 | SHL_3 low fill | b2 | 0 | 0 | match |
| Row_3 | SHL_3 low fill | b2 | 0 | 0 | match |
| Row_5 | SHL_3 low fill | b2..b0 | 000 | 000 | match |
| Row_6 | SHL_3 low fill | b1 | 0 | 0 | match |
| Row_7 | SHL_3 low fill | b1 | 0 | 0 | match |
| Row_8 | SHL_3 low fill | b1 | 0 | 0 | match |
| Row_9 | SHL_3 low fill | b0 | 0 | 0 | match |

The checked offset is +3: IN[b1] lands at OUT[b4]. A left shift by 3 moves IN[b1] into checked position b4, and the fixed-effect table checks visible OUT positions inside b2..b0.

Col_1 = `SHL_3(IN)`

#### Checking Col_2
Visible movement support: OUT[b1] follows IN[b5] on every support row.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5 | b1 | 1 | 1 | match |
| Row_2 | b5 | b1 | 1 | 1 | match |
| Row_3 | b5 | b1 | 1 | 1 | match |
| Row_4 | b5 | b1 | 1 | 1 | match |
| Row_5 | b5 | b1 | 0 | 0 | match |
| Row_6 | b5 | b1 | 0 | 0 | match |
| Row_7 | b5 | b1 | 0 | 0 | match |
| Row_8 | b5 | b1 | 0 | 0 | match |
| Row_9 | b5 | b1 | 1 | 1 | match |

Visible fixed-zero support for the high region:

I check that `SHR_4(IN)` has a high zero-fill region against the listed OUT positions inside that region.

This table checks fixed-fill positions. `fixed-effect region` names the operation-implied region; `checked bit positions` names the support-row OUT positions actually checked in that row.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHR_4 high fill | b7..b6 | 00 | 00 | match |
| Row_5 | SHR_4 high fill | b7 | 0 | 0 | match |
| Row_6 | SHR_4 high fill | b6..b4 | 000 | 000 | match |
| Row_7 | SHR_4 high fill | b5..b4 | 00 | 00 | match |
| Row_9 | SHR_4 high fill | b7..b5,b3 | 000 / 0 | 000 / 0 | match |

The checked offset is -4: IN[b5] lands at OUT[b1]. A right shift by 4 moves IN[b5] into checked position b1, and the fixed-effect table checks visible OUT positions inside b7..b4.

Col_2 = `SHR_4(IN)`

#### Step 1 materialization

Materializing the Step 1 columns on the support rows gives:

| row | Col_1 = `SHL_3(IN)` full value | Col_2 = `SHR_4(IN)` full value |
| --- | --- | --- |
| Row_1 | 00111000 | 00000010 |
| Row_2 | 11000000 | 00000011 |
| Row_3 | 11110000 | 00001011 |
| Row_4 | 11101000 | 00000111 |
| Row_5 | 01101000 | 00000000 |
| Row_6 | 10001000 | 00001101 |
| Row_7 | 11001000 | 00001101 |
| Row_8 | 11110000 | 00000101 |
| Row_9 | 00010000 | 00000110 |

### Step 2
At this point the proof has IN, OUT support rows, the query input, Col_1, and Col_2.
I use Col_1 and Col_2 as operation sources and compare candidates against OUT.

Follow-domain evidence: where Col_2 is 0, support output OUT follows Col_1.

Under condition Col_2 = `SHR_4(IN)`, I compare Col_1 = `SHL_3(IN)` against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_2`, `Col_1`, `expected OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_2 = `SHR_4(IN)` bits | Col_1 = `SHL_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b5,b4..b2,b0 | 000 / 000 / 0 | 001 / 110 / 0 | 001 / 110 / 0 | 001 / 110 / 0 | match |
| Row_2 | b7..b2 | 000000 | 110000 | 110000 | 110000 | match |
| Row_3 | b7..b4,b2 | 0000 / 0 | 1111 / 0 | 1111 / 0 | 1111 / 0 | match |
| Row_4 | b7..b3 | 00000 | 11101 | 11101 | 11101 | match |
| Row_5 | b7..b0 | 00000000 | 01101000 | 01101000 | 01101000 | match |
| Row_6 | b7..b4,b1 | 0000 / 0 | 1000 / 0 | 1000 / 0 | 1000 / 0 | match |
| Row_7 | b7..b4,b1 | 0000 / 0 | 1100 / 0 | 1100 / 0 | 1100 / 0 | match |
| Row_8 | b7..b4,b3,b1 | 0000 / 0 / 0 | 1111 / 0 / 0 | 1111 / 0 / 0 | 1111 / 0 / 0 | match |
| Row_9 | b7..b5,b4..b3,b0 | 000 / 00 / 0 | 000 / 10 / 0 | 000 / 10 / 0 | 000 / 10 / 0 | match |

Invert-domain evidence: where Col_2 is 1, support output OUT follows the inverse of Col_1 on the supported positions.

Under condition Col_2 = `SHR_4(IN)`, I compare Col_1 = `SHL_3(IN)` against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_2`, `Col_1`, `NOT Col_1`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_2 = `SHR_4(IN)` bits | Col_1 = `SHL_3(IN)` bits | NOT Col_1 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b1 | 1 | 0 | 1 | 1 | match |
| Row_2 | b1..b0 | 11 | 00 | 11 | 11 | match |
| Row_3 | b3,b1..b0 | 1 / 11 | 0 / 00 | 1 / 11 | 1 / 11 | match |
| Row_4 | b2..b0 | 111 | 000 | 111 | 111 | match |
| Row_6 | b3..b2,b0 | 11 / 1 | 10 / 0 | 01 / 1 | 01 / 1 | match |
| Row_7 | b3..b2,b0 | 11 / 1 | 10 / 0 | 01 / 1 | 01 / 1 | match |
| Row_8 | b2,b0 | 1 / 1 | 0 / 0 | 1 / 1 | 1 / 1 | match |
| Row_9 | b2..b1 | 11 | 00 | 11 | 11 | match |

When Col_2 is 0, OUT follows Col_1. When Col_2 is 1, OUT follows NOT Col_1. That is XOR controlled by Col_2, so I materialize:

Col_3 = `XOR(Col_1,Col_2)`

Materializing Col_3 on the support rows gives:

| row | Col_3 = `XOR(Col_1,Col_2)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00111010 | 00111010 | match |
| Row_2 | 11000011 | 11000011 | match |
| Row_3 | 11111011 | 11111011 | match |
| Row_4 | 11101111 | 11101111 | match |
| Row_5 | 01101000 | 01101000 | match |
| Row_6 | 10000101 | 10000101 | match |
| Row_7 | 11000101 | 11000101 | match |
| Row_8 | 11110101 | 11110101 | match |
| Row_9 | 00010110 | 00010110 | match |

Col_3 matches support output OUT on every support row.

## Formula found

Col_1 = `SHL_3(IN)`
Col_2 = `SHR_4(IN)`
Col_3 = `XOR(Col_1,Col_2)`

Full formula:

`XOR(SHL_3(IN), SHR_4(IN))`

## Applying the formula to the query

query_input = `11100100`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_3(IN)` | `SHL_3(11100100)` | `00100000` |
| Col_2 | `SHR_4(IN)` | `SHR_4(11100100)` | `00001110` |
| Col_3 | `XOR(Col_1,Col_2)` | `XOR(00100000,00001110)` | `00101110` |

## Boxed answer
\boxed{00101110}
