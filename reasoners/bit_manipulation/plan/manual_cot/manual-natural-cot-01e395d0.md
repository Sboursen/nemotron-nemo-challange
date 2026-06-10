# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 10111100 | 00011011 |
| Row_2 | 00101100 | 10011110 |
| Row_3 | 10001101 | 00011011 |
| Row_4 | 11101000 | 10111110 |
| Row_5 | 01101010 | 10101110 |
| Row_6 | 01000001 | 01110101 |
| Row_7 | 01111111 | 10000111 |
| Row_8 | 00110010 | 01101111 |

## Query row
query_input: 11010100

## Formula Search

### Step_1
The current visible trace has IN, support-row OUT, and query_input.
Operation source: IN. OUT is evidence/check data only, not an operation source.

#### Col_1 evidence
Visible shifted slice: OUT[b1] follows IN[b5] on 7 of 8 support rows.

source: IN. evidence target: support-row OUT.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b5 | b1 | 1 | 1 | match |
| Row_2 | b5 | b1 | 1 | 1 | match |
| Row_3 | b5 | b1 | 0 | 1 | mismatch |
| Row_4 | b5 | b1 | 1 | 1 | match |
| Row_5 | b5 | b1 | 1 | 1 | match |
| Row_6 | b5 | b1 | 0 | 0 | match |
| Row_7 | b5 | b1 | 1 | 1 | match |
| Row_8 | b5 | b1 | 1 | 1 | match |

The checked offset is -4: IN[b5] lands at OUT[b1]. A right shift by 4 moves IN[b5] into slice b1.

Col_1 = `SHR_4(IN)`

#### Col_2 evidence
Visible shifted-wrap slice: OUT[b6..b4] follows NOT IN[b3..b1] on every support row.

source: IN. derived check: NOT IN[b3..b1] against support-row OUT[b6..b4]. evidence target: support-row OUT.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |
| Row_2 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |
| Row_3 | b3..b1 | b6..b4 | 110 | 001 | 001 | match |
| Row_4 | b3..b1 | b6..b4 | 100 | 011 | 011 | match |
| Row_5 | b3..b1 | b6..b4 | 101 | 010 | 010 | match |
| Row_6 | b3..b1 | b6..b4 | 000 | 111 | 111 | match |
| Row_7 | b3..b1 | b6..b4 | 111 | 000 | 000 | match |
| Row_8 | b3..b1 | b6..b4 | 001 | 110 | 110 | match |

The checked offset is +3 with wraparound: IN[b3..b1] lands at checked positions b6..b4. Since OUT shows the inverted slice, this table fixes the wraparound alignment but not the non-inverted polarity by itself.

Col_2 = `ROTL_3(IN)`

#### Col_3 evidence
Visible top-slice inversion: OUT[b7] follows NOT IN[b0] on 5 of 8 support rows.

source: IN. derived check: NOT IN[b0] against support-row OUT[b7]. evidence target: support-row OUT.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_2 | b0 | b7 | 0 | 1 | 1 | match |
| Row_3 | b0 | b7 | 1 | 0 | 0 | match |
| Row_4 | b0 | b7 | 0 | 1 | 1 | match |
| Row_5 | b0 | b7 | 0 | 1 | 1 | match |
| Row_6 | b0 | b7 | 1 | 0 | 0 | match |
| Row_7 | b0 | b7 | 1 | 0 | 1 | mismatch |
| Row_8 | b0 | b7 | 0 | 1 | 0 | mismatch |

Visible fixed-one support inside the low region:

fill-effect check: an inverted shift-left-by-7 has fixed-effect region b6..b0. evidence target: checked support-row OUT positions inside that region.

This table checks fixed-fill positions. `fixed-effect region` names the operation-implied region; `checked bit positions` names the support-row OUT positions actually checked in that row.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b6..b0 | b4..b3,b1..b0 | 11 / 11 | 11 / 11 | match |
| Row_2 | b6..b0 | b4..b1 | 1111 | 1111 | match |
| Row_3 | b6..b0 | b4..b3,b1..b0 | 11 / 11 | 11 / 11 | match |
| Row_4 | b6..b0 | b5..b1 | 11111 | 11111 | match |
| Row_5 | b6..b0 | b5,b3..b1 | 1 / 111 | 1 / 111 | match |
| Row_6 | b6..b0 | b6..b4,b2,b0 | 111 / 1 / 1 | 111 / 1 / 1 | match |
| Row_7 | b6..b0 | b2..b0 | 111 | 111 | match |
| Row_8 | b6..b0 | b6..b5,b3..b0 | 11 / 1111 | 11 / 1111 | match |

The checked top offset is +7: IN[b0] lands at OUT[b7] after inversion. The fixed-effect table shows only the visible fixed-fill part, while the moved top-bit rows remain partial. I will materialize Col_3 = `NOT_SHL_7(IN)` so the later XOR composition can test how it combines with the other visible columns.

Col_3 = `NOT_SHL_7(IN)`

Materializing the Step_1 columns on the support rows gives:

| row | Col_1 = `SHR_4(IN)` full value | Col_2 = `ROTL_3(IN)` full value | Col_3 = `NOT_SHL_7(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 00001011 | 11100101 | 11111111 |
| Row_2 | 00000010 | 01100001 | 11111111 |
| Row_3 | 00001000 | 01101100 | 01111111 |
| Row_4 | 00001110 | 01000111 | 11111111 |
| Row_5 | 00000110 | 01010011 | 11111111 |
| Row_6 | 00000100 | 00001010 | 01111111 |
| Row_7 | 00000111 | 11111011 | 01111111 |
| Row_8 | 00000011 | 10010001 | 11111111 |

### Step_2
The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, and Col_3.
Operation sources: Col_1, Col_2, Col_3. OUT is evidence/check data only, not an operation source.

Follow-domain evidence: where Col_3 is 0, support output OUT follows Col_2.

condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_3`, `Col_2`, `expected OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_3 | b7 | 0 | 0 | 0 | 0 | match |
| Row_6 | b7 | 0 | 0 | 0 | 0 | match |
| Row_7 | b7 | 0 | 1 | 1 | 1 | match |

Invert-domain evidence: where Col_3 is 1, support output OUT follows the inverse of Col_2 on the supported slices.

condition: Col_3 = `NOT_SHL_7(IN)`. source: Col_2 = `ROTL_3(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_3`, `Col_2`, `NOT Col_2`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_3 = `NOT_SHL_7(IN)` bits | Col_2 = `ROTL_3(IN)` bits | NOT Col_2 bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b1 | 1111111 | 1110010 | 0001101 | 0001101 | match |
| Row_2 | b7..b0 | 11111111 | 01100001 | 10011110 | 10011110 | match |
| Row_3 | b6..b4,b2..b0 | 111 / 111 | 110 / 100 | 001 / 011 | 001 / 011 | match |
| Row_4 | b7..b3,b0 | 11111 / 1 | 01000 / 1 | 10111 / 0 | 10111 / 0 | match |
| Row_5 | b7..b2,b0 | 111111 / 1 | 010100 / 1 | 101011 / 0 | 101011 / 0 | match |
| Row_6 | b6..b0 | 1111111 | 0001010 | 1110101 | 1110101 | match |
| Row_7 | b6..b2 | 11111 | 11110 | 00001 | 00001 | match |
| Row_8 | b7..b1 | 1111111 | 1001000 | 0110111 | 0110111 | match |

When Col_3 is 0, OUT follows Col_2. When Col_3 is 1, OUT follows NOT Col_2. That is XOR controlled by Col_3, so materialize:

Col_4 = `XOR(Col_2,Col_3)`

Materializing Col_4 on the support rows gives:

| row | Col_4 = `XOR(Col_2,Col_3)` full value |
| --- | --- |
| Row_1 | 00011010 |
| Row_2 | 10011110 |
| Row_3 | 00010011 |
| Row_4 | 10111000 |
| Row_5 | 10101100 |
| Row_6 | 01110101 |
| Row_7 | 10000100 |
| Row_8 | 01101110 |

### Step_3
The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, Col_3, and Col_4.
Operation sources: Col_1, Col_2, Col_3, Col_4. OUT is evidence/check data only, not an operation source.

Follow-domain evidence: where Col_4 is 0, support output OUT follows Col_1.

condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_4`, `Col_1`, `expected OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b5,b2,b0 | 000 / 0 / 0 | 000 / 0 / 1 | 000 / 0 / 1 | 000 / 0 / 1 | match |
| Row_2 | b6..b5,b0 | 00 / 0 | 00 / 0 | 00 / 0 | 00 / 0 | match |
| Row_3 | b7..b5,b3..b2 | 000 / 00 | 000 / 10 | 000 / 10 | 000 / 10 | match |
| Row_4 | b6,b2..b0 | 0 / 000 | 0 / 110 | 0 / 110 | 0 / 110 | match |
| Row_5 | b6,b4,b1..b0 | 0 / 0 / 00 | 0 / 0 / 10 | 0 / 0 / 10 | 0 / 0 / 10 | match |
| Row_6 | b7,b3,b1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | match |
| Row_7 | b6..b3,b1..b0 | 0000 / 00 | 0000 / 11 | 0000 / 11 | 0000 / 11 | match |
| Row_8 | b7,b4,b0 | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 | match |

Force-one-domain evidence: where Col_4 is 1, support output OUT is forced to 1 on the supported slices.

condition: Col_4 = `XOR(Col_2,Col_3)`. source: Col_1 = `SHR_4(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_4`, `Col_1`, `forced OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_4 = `XOR(Col_2,Col_3)` bits | Col_1 = `SHR_4(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b4..b3,b1 | 11 / 1 | 01 / 1 | 11 / 1 | 11 / 1 | match |
| Row_2 | b7,b4..b1 | 1 / 1111 | 0 / 0001 | 1 / 1111 | 1 / 1111 | match |
| Row_3 | b4,b1..b0 | 1 / 11 | 0 / 00 | 1 / 11 | 1 / 11 | match |
| Row_4 | b7,b5..b3 | 1 / 111 | 0 / 001 | 1 / 111 | 1 / 111 | match |
| Row_5 | b7,b5,b3..b2 | 1 / 1 / 11 | 0 / 0 / 01 | 1 / 1 / 11 | 1 / 1 / 11 | match |
| Row_6 | b6..b4,b2,b0 | 111 / 1 / 1 | 000 / 1 / 0 | 111 / 1 / 1 | 111 / 1 / 1 | match |
| Row_7 | b7,b2 | 1 / 1 | 0 / 1 | 1 / 1 | 1 / 1 | match |
| Row_8 | b6..b5,b3..b1 | 11 / 111 | 00 / 001 | 11 / 111 | 11 / 111 | match |

When Col_4 is 0, OUT follows Col_1. When Col_4 is 1, OUT is forced to 1. That is OR with Col_4, so materialize:

Col_5 = `OR(Col_1,Col_4)`

Materializing Col_5 on the support rows gives:

| row | Col_5 = `OR(Col_1,Col_4)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00011011 | 00011011 | match |
| Row_2 | 10011110 | 10011110 | match |
| Row_3 | 00011011 | 00011011 | match |
| Row_4 | 10111110 | 10111110 | match |
| Row_5 | 10101110 | 10101110 | match |
| Row_6 | 01110101 | 01110101 | match |
| Row_7 | 10000111 | 10000111 | match |
| Row_8 | 01101111 | 01101111 | match |

Col_5 matches support output OUT on every support row.

## Found formula

Col_1 = `SHR_4(IN)`
Col_2 = `ROTL_3(IN)`
Col_3 = `NOT_SHL_7(IN)`
Col_4 = `XOR(Col_2,Col_3)`
Col_5 = `OR(Col_1,Col_4)`

Full formula:

`OR(SHR_4(IN), XOR(ROTL_3(IN), NOT_SHL_7(IN)))`

## Formula replay

query_input = `11010100`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHR_4(IN)` | `SHR_4(11010100)` | `00001101` |
| Col_2 | `ROTL_3(IN)` | `ROTL_3(11010100)` | `10100110` |
| Col_3 | `NOT_SHL_7(IN)` | `NOT_SHL_7(11010100)` | `11111111` |
| Col_4 | `XOR(Col_2,Col_3)` | `XOR(10100110,11111111)` | `01011001` |
| Col_5 | `OR(Col_1,Col_4)` | `OR(00001101,01011001)` | `01011101` |

## Final answer
\boxed{01011101}
