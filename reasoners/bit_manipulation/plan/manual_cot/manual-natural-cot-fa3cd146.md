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

query_input = `00111000`

## Finding the formula

### Step 1

We are given input/output support rows and a query input.
I use IN as the operation source and compare candidates against OUT.

#### Checking Col_1

Visible inverted-rotate clue: one polarity-aware movement check for `NOT_ROTL_4(IN)` matches 6 of 8 support rows.

I compare this candidate from IN against the support-row OUT values.

This table checks a movement-plus-inversion relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the rotate offset; `NOT IN bits` are derived from IN at the source position.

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

These visible rows are not enough to establish the whole operation by themselves, but they give a consistent clue for this operand. I will materialize Col_1 = `NOT_ROTL_4(IN)` so the later composition evidence can test how it combines with the other visible columns.

Col_1 = `NOT_ROTL_4(IN)`

#### Checking Col_2

Visible rotate clue: a wraparound bit for `ROTL_1(IN)` matches 6 of 8 support rows.

I compare this candidate from IN against the support-row OUT values.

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

These visible rows are not enough to establish the whole operation by themselves, but they give a consistent clue for this operand. I will materialize Col_2 = `ROTL_1(IN)` so the later composition evidence can test how it combines with the other visible columns.

Col_2 = `ROTL_1(IN)`

#### Checking Col_3

Visible inverted-shift clue: `NOT_SHR_3(IN)` has weak evidence before the composition is known. Its high fill-one positions are only partially visible in OUT, and a moved inverted low bit is weaker still.

I compare this candidate from IN against the support-row OUT values.

Fixed-fill subcheck for b7:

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

Moved inverted-bit subcheck:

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

This table shows only partial visible support: 5/8 for the fill bit and 4/8 for the moved inverted bit. I will materialize Col_3 = `NOT_SHR_3(IN)` so the later OR composition can test how it combines with Col_2.

Col_3 = `NOT_SHR_3(IN)`

#### Checking Col_4

Visible shift clue: `SHL_1(IN)` has a partial moved-bit check, while its fill-zero b0 is mostly hidden by later composition.

I compare this candidate from IN against the support-row OUT values.

Moved-bit subcheck:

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

Fixed-fill subcheck:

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

This table shows only partial visible support: 5/8 for the moved bit and 2/8 for the fill bit. I will materialize Col_4 = `SHL_1(IN)` so the later XOR composition can test how it combines with Col_5.

Col_4 = `SHL_1(IN)`

#### Checking Col_5

Visible shift clue: `SHR_3(IN)` has a stronger fixed-fill clue and a partial moved-bit clue.

I compare this candidate from IN against the support-row OUT values.

Fixed-fill subcheck:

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

Moved-bit subcheck:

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

This table shows partial visible support: 7/8 for the fill bit and 6/8 for the moved bit. I will materialize Col_5 = `SHR_3(IN)` so the later XOR composition can test how it combines with Col_4.

Col_5 = `SHR_3(IN)`

Materializing the Step 1 columns on the support rows gives:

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

### Step 2

At this point the proof has IN, OUT support rows, the query input, and Col_1 through Col_5.
I use Col_2, Col_3, Col_4, Col_5 as operation sources and compare candidates against OUT.

#### Checking Col_6

Visible OR clue: where `Col_3 = NOT_SHR_3(IN)` is 0, OUT follows `Col_2 = ROTL_1(IN)` on the checked positions shown below; where Col_3 is 1, OUT is forced to 1 on the checked positions shown below.

I compare the candidate formed from Col_2 and Col_3 against the support-row OUT values.

Follow domain:

| row | checked bit positions | Col_2 = `ROTL_1(IN)` bits | Col_3 = `NOT_SHR_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b2 | 1 | 0 | 1 | 1 | match |
| Row_6 | b1,b0 | 11 | 00 | 11 | 11 | match |
| Row_8 | b2 | 1 | 0 | 1 | 1 | match |

Force-one domain:

| row | checked bit positions | Col_2 = `ROTL_1(IN)` bits | Col_3 = `NOT_SHR_3(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7,b1,b0 | 011 | 111 | 111 | 111 | match |
| Row_2 | b7,b5,b4 | 111 | 111 | 111 | 111 | match |
| Row_3 | b7,b6,b4 | 010 | 111 | 111 | 111 | match |
| Row_4 | b6,b2,b0 | 011 | 111 | 111 | 111 | match |
| Row_5 | b7,b6,b0 | 001 | 111 | 111 | 111 | match |
| Row_6 | b6,b2 | 00 | 11 | 11 | 11 | match |
| Row_8 | b7,b6,b3,b0 | 0111 | 1111 | 1111 | 1111 | match |

That is an OR operation, so I materialize:

Col_6 = `OR(Col_2,Col_3)`

#### Checking Col_7

Visible XOR clue: where `Col_5 = SHR_3(IN)` is 0, OUT follows `Col_4 = SHL_1(IN)`; where Col_5 is 1, OUT follows `NOT Col_4`.

I compare the candidate formed from Col_4 and Col_5 against the support-row OUT values.

Follow domain:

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

Invert domain:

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

That is an XOR operation, so I materialize:

Col_7 = `XOR(Col_4,Col_5)`

Materializing the Step 2 columns on the support rows gives:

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

### Step 3

At this point the proof has IN, OUT support rows, the query input, and Col_1 through Col_7.
I use Col_1, Col_6 as operation sources and compare candidates against OUT.

Visible AND clue: where `Col_6 = OR(Col_2,Col_3)` is 1, OUT follows `Col_1 = NOT_ROTL_4(IN)` on the checked positions shown below.

Follow domain:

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

That is the visible follow domain for the AND operation, so I materialize:

Col_8 = `AND(Col_1,Col_6)`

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

### Step 4

At this point the proof has IN, OUT support rows, the query input, and Col_1 through Col_8.
I use Col_7, Col_8 as operation sources and compare candidates against OUT.

Visible root XOR clue: for the final root, the full support output equals `XOR(Col_7,Col_8)` on every support row.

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

That is the root XOR, so I materialize:

Col_9 = `XOR(Col_7,Col_8)`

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

## Formula found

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

## Applying the formula to the query

query_input = `00111000`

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
