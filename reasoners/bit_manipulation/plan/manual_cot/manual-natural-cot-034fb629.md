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

query_input = `11001011`

## Finding the formula

### Step 1

We are given input/output support rows and a query input.
I use IN as the operation source and compare candidates against OUT.

#### Checking Col_1

Visible wraparound clue: OUT[b6] follows IN[b4] on 8 of 9 support rows.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated rotate offset; `OUT bits` are read from support-row OUT at the checked positions.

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

The checked offset is +2 with wraparound: IN[b4] lands at result position b6. These visible rows are not enough to establish the whole operation by themselves, but they give a consistent clue for this operand. I will materialize Col_1 = `ROTL_2(IN)` so the later selector-split composition can test how it combines with the other visible columns.

Col_1 = `ROTL_2(IN)`

#### Checking Col_2

Visible wraparound bit: OUT[b6] follows IN[b1] on every support row.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated rotate offset; `OUT bits` are read from support-row OUT at the checked positions.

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

The checked offset is +5 with wraparound: IN[b1] lands at result position b6.

Col_2 = `ROTL_5(IN)`

#### Checking Col_3

Visible shifted bit: OUT[b4] follows IN[b7] on every support row.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated shift offset; `OUT bits` are read from support-row OUT at the checked positions.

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

The checked offset is -3: IN[b7] lands at result position b4.

Col_3 = `SHR_3(IN)`

Materializing the Step 1 columns on the support rows gives:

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

### Step 2

At this point the proof has IN, OUT support rows, the query input, Col_1, Col_2, and Col_3.
I use Col_1, Col_2, Col_3 as operation sources and compare candidates against OUT.

Selector-split evidence: support output OUT equals the bitwise value selected by Col_1. Where Col_1 has bit 1, OUT follows Col_2; where Col_1 has bit 0, OUT follows Col_3.

I use Col_1 = `ROTL_2(IN)` as selector, Col_2 = `ROTL_5(IN)` as true source, Col_3 = `SHR_3(IN)` as false source and compare the selected result against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `Col_3`, `selected operand bits`, and `OUT bits` are all read at those same positions.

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

That is a bitwise selector operation, so I materialize:

Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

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

Col_4 matches support output OUT on every support row.

## Formula found

Col_1 = `ROTL_2(IN)`
Col_2 = `ROTL_5(IN)`
Col_3 = `SHR_3(IN)`
Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

Full formula:

`CHOICE(ROTL_2(IN), ROTL_5(IN), SHR_3(IN))`

## Applying the formula to the query

query_input = `11001011`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `ROTL_2(IN)` | `ROTL_2(11001011)` | `00101111` |
| Col_2 | `ROTL_5(IN)` | `ROTL_5(11001011)` | `01111001` |
| Col_3 | `SHR_3(IN)` | `SHR_3(11001011)` | `00011001` |
| Col_4 | `CHOICE(Col_1,Col_2,Col_3)` | `CHOICE(00101111,01111001,00011001)` | `00111001` |

## Boxed answer
\boxed{00111001}
