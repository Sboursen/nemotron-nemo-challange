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
query_input = `10010101`

## Finding the formula

### Step 1
We are given input/output support rows and a query input.
I use IN as the operation source and compare candidates against OUT.

#### Checking Col_1
Visible shifted-bit evidence: OUT[b4] follows IN[b1] on 2 of 10 support rows.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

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

These visible rows are not enough to establish the whole operation by themselves, but they give a limited clue for this left-shift operand. I will materialize Col_1 = `SHL_3(IN)` so the later selector evidence can test how it combines with the other visible columns.

The checked offset is +3: IN[b1] lands at OUT[b4]. A left shift by 3 moves IN[b1] into checked position b4.

Col_1 = `SHL_3(IN)`

#### Checking Col_2
Visible rotated-bit evidence: OUT[b7] follows IN[b1] on 4 of 10 support rows.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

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

These visible rows are not enough to establish the whole operation by themselves, but they give a limited clue for this rotated operand. I will materialize Col_2 = `ROTL_6(IN)` so the later selector evidence can test how it combines with the other visible columns.

The checked offset is +6 with wraparound: IN[b1] lands at OUT[b7]. A left rotation by 6 moves IN[b1] into checked position b7.

Col_2 = `ROTL_6(IN)`

#### Checking Col_3
Visible inverted moved-bit evidence: OUT[b7] follows NOT IN[b1] on 6 of 10 support rows.

I compare NOT IN[b1] against support-row OUT[b7] against the support-row OUT values.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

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

Visible fixed-one support inside the low region:

I check that `NOT_SHL_6(IN)` has a low one-fill region against the listed OUT positions inside that region.

This table checks fixed-fill positions. `fixed-effect region` names the operation-implied region; `checked bit positions` names the support-row OUT positions actually checked in that row.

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

This table shows the visible fixed-fill part. The moved inverted-bit rows remain partial, so the column is introduced as a materialized operand for the later selector evidence.

The checked top offset is +6: IN[b1] lands at OUT[b7] after inversion. The fixed-effect table shows visible OUT positions inside b2..b0; the later selector/composition evidence will make the role of this materialized operand evident without making the Step 1 table say more than it shows.

Col_3 = `NOT_SHL_6(IN)`

#### Step 1 materialization

Materializing the Step 1 columns on the support rows gives:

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

### Step 2
At this point the proof has IN, OUT support rows, the query input, Col_1, Col_2, and Col_3.
I use Col_1, Col_2, Col_3 as operation sources and compare candidates against OUT.

#### Checking Col_4
Selector-split evidence: support output OUT equals the bitwise value selected by Col_1. Where Col_1 has bit 1, OUT follows Col_2; where Col_1 has bit 0, OUT follows Col_3.

I use Col_1 = `SHL_3(IN)` as selector, Col_2 = `ROTL_6(IN)` as true source, Col_3 = `NOT_SHL_6(IN)` as false source and compare the selected result against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `Col_3`, `selected operand bits`, and `OUT bits` are all read at those same positions.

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

That is a bitwise selector operation, so I materialize:

Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

Materializing Col_4 on the support rows gives:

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

Col_4 matches support output OUT on every support row.

## Formula found

Col_1 = `SHL_3(IN)`
Col_2 = `ROTL_6(IN)`
Col_3 = `NOT_SHL_6(IN)`
Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

Full formula:

`CHOICE(SHL_3(IN), ROTL_6(IN), NOT_SHL_6(IN))`

## Applying the formula to the query

query_input = `10010101`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_3(IN)` | `SHL_3(10010101)` | `10101000` |
| Col_2 | `ROTL_6(IN)` | `ROTL_6(10010101)` | `01100101` |
| Col_3 | `NOT_SHL_6(IN)` | `NOT_SHL_6(10010101)` | `10111111` |
| Col_4 | `CHOICE(Col_1,Col_2,Col_3)` | `CHOICE(10101000,01100101,10111111)` | `00110111` |

## Boxed answer
\boxed{00110111}
