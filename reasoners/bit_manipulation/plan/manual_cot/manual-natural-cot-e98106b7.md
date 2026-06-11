# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 10100101 | 11011111 |
| Row_2 | 00100000 | 01111011 |
| Row_3 | 11001100 | 01010111 |
| Row_4 | 10110010 | 01100011 |
| Row_5 | 00101011 | 00110110 |
| Row_6 | 01000011 | 10011011 |
| Row_7 | 11001101 | 01110011 |
| Row_8 | 10100011 | 00000111 |
| Row_9 | 10000000 | 11101111 |
| Row_10 | 11110011 | 01001111 |

## Query row
query_input = `01100100`

## Finding the formula

### Step 1
We are given input/output support rows and a query input.
I use IN as the operation source and compare candidates against OUT.

#### Checking Col_1
The first operand is a rotate-left-by-5 view of IN. This materialization check uses the +5 wraparound offset: IN[b2..b0,b7..b3] lands at Col_1 bit positions b7..b0.

I derive the candidate column from IN as `ROTL_5(IN)`.

This table checks the movement relation used to materialize the operand. `source IN positions` and `checked bit positions` are different bit-position schemes linked by the stated wraparound offset.

| row | source IN positions | checked bit positions | IN bits | Col_1 = `ROTL_5(IN)` bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b2..b0,b7..b3 | b7..b0 | 101 / 10100 | 10110100 | match |
| Row_2 | b2..b0,b7..b3 | b7..b0 | 000 / 00100 | 00000100 | match |
| Row_3 | b2..b0,b7..b3 | b7..b0 | 100 / 11001 | 10011001 | match |
| Row_4 | b2..b0,b7..b3 | b7..b0 | 010 / 10110 | 01010110 | match |
| Row_5 | b2..b0,b7..b3 | b7..b0 | 011 / 00101 | 01100101 | match |
| Row_6 | b2..b0,b7..b3 | b7..b0 | 000 / 01101 | 01101000 | match |
| Row_7 | b2..b0,b7..b3 | b7..b0 | 101 / 11001 | 10111001 | match |
| Row_8 | b2..b0,b7..b3 | b7..b0 | 011 / 10100 | 01110100 | match |
| Row_9 | b2..b0,b7..b3 | b7..b0 | 000 / 10000 | 00010000 | match |
| Row_10 | b2..b0,b7..b3 | b7..b0 | 011 / 11110 | 01111110 | match |

Col_1 = `ROTL_5(IN)`

#### Checking Col_2
The second operand is a rotate-left-by-2 view of IN. This materialization check uses the +2 wraparound offset: IN[b5..b0,b7..b6] lands at Col_2 bit positions b7..b0.

I derive the candidate column from IN as `ROTL_2(IN)`.

This table checks the movement relation used to materialize the operand. `source IN positions` and `checked bit positions` are different bit-position schemes linked by the stated wraparound offset.

| row | source IN positions | checked bit positions | IN bits | Col_2 = `ROTL_2(IN)` bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5..b0,b7..b6 | b7..b0 | 100101 / 10 | 10010110 | match |
| Row_2 | b5..b0,b7..b6 | b7..b0 | 100000 / 00 | 10000000 | match |
| Row_3 | b5..b0,b7..b6 | b7..b0 | 001100 / 11 | 00110011 | match |
| Row_4 | b5..b0,b7..b6 | b7..b0 | 110010 / 10 | 11001010 | match |
| Row_5 | b5..b0,b7..b6 | b7..b0 | 101011 / 00 | 10101100 | match |
| Row_6 | b5..b0,b7..b6 | b7..b0 | 000011 / 01 | 00001101 | match |
| Row_7 | b5..b0,b7..b6 | b7..b0 | 001101 / 11 | 00110111 | match |
| Row_8 | b5..b0,b7..b6 | b7..b0 | 100011 / 10 | 10001110 | match |
| Row_9 | b5..b0,b7..b6 | b7..b0 | 000000 / 10 | 00000010 | match |
| Row_10 | b5..b0,b7..b6 | b7..b0 | 110011 / 11 | 11001111 | match |

Col_2 = `ROTL_2(IN)`

#### Checking Col_3
The third operand is an inverted shift-left-by-2 view of IN. This materialization check maps IN[b5..b0] to Col_3 positions b7..b2 after inversion, and the low fixed-effect region b1..b0 is filled with ones after inversion.

Moved inverted-bit subcheck:

I compare NOT IN[b5..b0] against Col_3[b7..b2].

| row | source IN positions | checked bit positions | IN bits | NOT IN bits | Col_3 = `NOT_SHL_2(IN)` bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b5..b0 | b7..b2 | 100101 | 011010 | 011010 | match |
| Row_2 | b5..b0 | b7..b2 | 100000 | 011111 | 011111 | match |
| Row_3 | b5..b0 | b7..b2 | 001100 | 110011 | 110011 | match |
| Row_4 | b5..b0 | b7..b2 | 110010 | 001101 | 001101 | match |
| Row_5 | b5..b0 | b7..b2 | 101011 | 010100 | 010100 | match |
| Row_6 | b5..b0 | b7..b2 | 000011 | 111100 | 111100 | match |
| Row_7 | b5..b0 | b7..b2 | 001101 | 110010 | 110010 | match |
| Row_8 | b5..b0 | b7..b2 | 100011 | 011100 | 011100 | match |
| Row_9 | b5..b0 | b7..b2 | 000000 | 111111 | 111111 | match |
| Row_10 | b5..b0 | b7..b2 | 110011 | 001100 | 001100 | match |

Fixed-fill subcheck:

I check that `NOT_SHL_2(IN)` has a low fixed-one region at the listed positions inside that region.

| row | fixed-effect region | checked bit positions | expected fill bits | Col_3 = `NOT_SHL_2(IN)` bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_2 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_3 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_4 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_5 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_6 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_7 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_8 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_9 | b1..b0 | b1..b0 | 11 | 11 | match |
| Row_10 | b1..b0 | b1..b0 | 11 | 11 | match |

Together, the moved inverted region and the fixed-effect region give the inverted shift.

Col_3 = `NOT_SHL_2(IN)`

#### Step 1 materialization

Materializing the Step 1 columns on the support rows gives:

| row | Col_1 = `ROTL_5(IN)` full value | Col_2 = `ROTL_2(IN)` full value | Col_3 = `NOT_SHL_2(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 10110100 | 10010110 | 01101011 |
| Row_2 | 00000100 | 10000000 | 01111111 |
| Row_3 | 10011001 | 00110011 | 11001111 |
| Row_4 | 01010110 | 11001010 | 00110111 |
| Row_5 | 01100101 | 10101100 | 01010011 |
| Row_6 | 01101000 | 00001101 | 11110011 |
| Row_7 | 10111001 | 00110111 | 11001011 |
| Row_8 | 01110100 | 10001110 | 01110011 |
| Row_9 | 00010000 | 00000010 | 11111111 |
| Row_10 | 01111110 | 11001111 | 00110011 |

### Step 2
At this point the proof has IN, OUT support rows, the query input, Col_1, Col_2, and Col_3.
I use Col_1, Col_2, and Col_3 as operation sources and compare candidates against OUT.

#### Checking Col_4
Selector-split evidence: support output OUT equals the bitwise value selected by Col_1. Where Col_1 has bit 1, OUT follows Col_2; where Col_1 has bit 0, OUT follows Col_3.

I use Col_1 = `ROTL_5(IN)` as selector, Col_2 = `ROTL_2(IN)` as true operand, Col_3 = `NOT_SHL_2(IN)` as false operand and compare the selected result against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `Col_3`, `selected operand bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_1 = `ROTL_5(IN)` selector bits | Col_2 = `ROTL_2(IN)` true operand bits | Col_3 = `NOT_SHL_2(IN)` false operand bits | selected operand bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 10110100 | 10010110 | 01101011 | 11011111 | 11011111 | match |
| Row_2 | b7..b0 | 00000100 | 10000000 | 01111111 | 01111011 | 01111011 | match |
| Row_3 | b7..b0 | 10011001 | 00110011 | 11001111 | 01010111 | 01010111 | match |
| Row_4 | b7..b0 | 01010110 | 11001010 | 00110111 | 01100011 | 01100011 | match |
| Row_5 | b7..b0 | 01100101 | 10101100 | 01010011 | 00110110 | 00110110 | match |
| Row_6 | b7..b0 | 01101000 | 00001101 | 11110011 | 10011011 | 10011011 | match |
| Row_7 | b7..b0 | 10111001 | 00110111 | 11001011 | 01110011 | 01110011 | match |
| Row_8 | b7..b0 | 01110100 | 10001110 | 01110011 | 00000111 | 00000111 | match |
| Row_9 | b7..b0 | 00010000 | 00000010 | 11111111 | 11101111 | 11101111 | match |
| Row_10 | b7..b0 | 01111110 | 11001111 | 00110011 | 01001111 | 01001111 | match |

That is a bitwise selector operation, so I materialize:

Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

Materializing Col_4 on the support rows gives:

| row | Col_4 = `CHOICE(Col_1,Col_2,Col_3)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 11011111 | 11011111 | match |
| Row_2 | 01111011 | 01111011 | match |
| Row_3 | 01010111 | 01010111 | match |
| Row_4 | 01100011 | 01100011 | match |
| Row_5 | 00110110 | 00110110 | match |
| Row_6 | 10011011 | 10011011 | match |
| Row_7 | 01110011 | 01110011 | match |
| Row_8 | 00000111 | 00000111 | match |
| Row_9 | 11101111 | 11101111 | match |
| Row_10 | 01001111 | 01001111 | match |

Col_4 matches support output OUT on every support row.

## Formula found

Col_1 = `ROTL_5(IN)`
Col_2 = `ROTL_2(IN)`
Col_3 = `NOT_SHL_2(IN)`
Col_4 = `CHOICE(Col_1,Col_2,Col_3)`

Full formula:

`CHOICE(ROTL_5(IN), ROTL_2(IN), NOT_SHL_2(IN))`

## Applying the formula to the query

query_input = `01100100`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `ROTL_5(IN)` | `ROTL_5(01100100)` | `10001100` |
| Col_2 | `ROTL_2(IN)` | `ROTL_2(01100100)` | `10010001` |
| Col_3 | `NOT_SHL_2(IN)` | `NOT_SHL_2(01100100)` | `01101111` |
| Col_4 | `CHOICE(Col_1,Col_2,Col_3)` | `CHOICE(10001100,10010001,01101111)` | `11100011` |

## Boxed answer
\boxed{11100011}
