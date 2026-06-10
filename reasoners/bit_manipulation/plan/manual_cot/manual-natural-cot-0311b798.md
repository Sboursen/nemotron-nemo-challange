# Bit manipulation proof

## Support rows

| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 11010101 | 10101000 |
| Row_2 | 11010010 | 00011000 |
| Row_3 | 10011001 | 00001001 |
| Row_4 | 00001111 | 01100000 |
| Row_5 | 11100000 | 00001100 |
| Row_6 | 11100111 | 00111100 |
| Row_7 | 00111101 | 10100011 |

## Query row

query_input: 01100110

## Formula Search

### Step_1

The current visible trace has IN, support-row OUT, and query_input.
Operation source: IN. OUT is evidence/check data only, not an operation source.

#### Col_1 evidence

Visible shifted slice: OUT[b5] follows IN[b2] on every support row.

source: IN. evidence target: support-row OUT.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b2 | b5 | 1 | 1 | match |
| Row_2 | b2 | b5 | 0 | 0 | match |
| Row_3 | b2 | b5 | 0 | 0 | match |
| Row_4 | b2 | b5 | 1 | 1 | match |
| Row_5 | b2 | b5 | 0 | 0 | match |
| Row_6 | b2 | b5 | 1 | 1 | match |
| Row_7 | b2 | b5 | 1 | 1 | match |

The checked offset is +3: IN[b2] lands at OUT[b5]. A left shift by 3 moves IN[b2] into checked position b5.

Col_1 = `SHL_3(IN)`

#### Col_2 evidence

Visible shifted slice: OUT[b3] follows IN[b7] on every support row.

source: IN. evidence target: support-row OUT.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | b3 | 1 | 1 | match |
| Row_2 | b7 | b3 | 1 | 1 | match |
| Row_3 | b7 | b3 | 1 | 1 | match |
| Row_4 | b7 | b3 | 0 | 0 | match |
| Row_5 | b7 | b3 | 1 | 1 | match |
| Row_6 | b7 | b3 | 1 | 1 | match |
| Row_7 | b7 | b3 | 0 | 0 | match |

The checked offset is -4: IN[b7] lands at OUT[b3]. A right shift by 4 moves IN[b7] into checked position b3.

Col_2 = `SHR_4(IN)`

#### Col_3 evidence

Visible shifted-wrap bit: OUT[b5] follows IN[b0] on 6 of 7 support rows.

source: IN. evidence target: support-row OUT.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | b5 | 1 | 1 | match |
| Row_2 | b0 | b5 | 0 | 0 | match |
| Row_3 | b0 | b5 | 1 | 0 | mismatch |
| Row_4 | b0 | b5 | 1 | 1 | match |
| Row_5 | b0 | b5 | 0 | 0 | match |
| Row_6 | b0 | b5 | 1 | 1 | match |
| Row_7 | b0 | b5 | 1 | 1 | match |

The checked offset is +5 with wraparound: IN[b0] lands at OUT[b5]. These visible rows are not enough to establish the whole operation by themselves, but they give a consistent clue for this operand. I will materialize Col_3 = `ROTL_5(IN)` so the later majority composition can test how it combines with the other visible columns.

Col_3 = `ROTL_5(IN)`

Materializing the Step_1 columns on the support rows gives:

| row | Col_1 = `SHL_3(IN)` full value | Col_2 = `SHR_4(IN)` full value | Col_3 = `ROTL_5(IN)` full value |
| --- | --- | --- | --- |
| Row_1 | 10101000 | 00001101 | 10111010 |
| Row_2 | 10010000 | 00001101 | 01011010 |
| Row_3 | 11001000 | 00001001 | 00110011 |
| Row_4 | 01111000 | 00000000 | 11100001 |
| Row_5 | 00000000 | 00001110 | 00011100 |
| Row_6 | 00111000 | 00001110 | 11111100 |
| Row_7 | 11101000 | 00000011 | 10100111 |

### Step_2

The current visible trace has IN, support-row OUT, query_input, Col_1, Col_2, and Col_3.
Operation sources: Col_1, Col_2, Col_3. OUT is evidence/check data only, not an operation source.

Majority evidence: support output OUT equals the bitwise majority of Col_1, Col_2, and Col_3 on every checked support-row bit.

sources: Col_1 = `SHL_3(IN)`, Col_2 = `SHR_4(IN)`, Col_3 = `ROTL_5(IN)`. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `Col_3`, `majority OUT bits`, and `OUT bits` are all read at those same positions.

| row | checked bit positions | Col_1 = `SHL_3(IN)` bits | Col_2 = `SHR_4(IN)` bits | Col_3 = `ROTL_5(IN)` bits | majority OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b0 | 10101000 | 00001101 | 10111010 | 10101000 | 10101000 | match |
| Row_2 | b7..b0 | 10010000 | 00001101 | 01011010 | 00011000 | 00011000 | match |
| Row_3 | b7..b0 | 11001000 | 00001001 | 00110011 | 00001001 | 00001001 | match |
| Row_4 | b7..b0 | 01111000 | 00000000 | 11100001 | 01100000 | 01100000 | match |
| Row_5 | b7..b0 | 00000000 | 00001110 | 00011100 | 00001100 | 00001100 | match |
| Row_6 | b7..b0 | 00111000 | 00001110 | 11111100 | 00111100 | 00111100 | match |
| Row_7 | b7..b0 | 11101000 | 00000011 | 10100111 | 10100011 | 10100011 | match |

When at least two of Col_1, Col_2, and Col_3 have bit 1, OUT has bit 1; when at least two have bit 0, OUT has bit 0. That is a bitwise majority operation, so materialize:

Col_4 = `MAJ(Col_1,Col_2,Col_3)`

| row | Col_4 = `MAJ(Col_1,Col_2,Col_3)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 10101000 | 10101000 | match |
| Row_2 | 00011000 | 00011000 | match |
| Row_3 | 00001001 | 00001001 | match |
| Row_4 | 01100000 | 01100000 | match |
| Row_5 | 00001100 | 00001100 | match |
| Row_6 | 00111100 | 00111100 | match |
| Row_7 | 10100011 | 10100011 | match |

Col_4 matches support output OUT on every support row.

## Found formula

Col_1 = `SHL_3(IN)`
Col_2 = `SHR_4(IN)`
Col_3 = `ROTL_5(IN)`
Col_4 = `MAJ(Col_1,Col_2,Col_3)`

Full formula:

`MAJ(SHL_3(IN), SHR_4(IN), ROTL_5(IN))`

## Formula replay

query_input = `01100110`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHL_3(IN)` | `SHL_3(01100110)` | `00110000` |
| Col_2 | `SHR_4(IN)` | `SHR_4(01100110)` | `00000110` |
| Col_3 | `ROTL_5(IN)` | `ROTL_5(01100110)` | `11001100` |
| Col_4 | `MAJ(Col_1,Col_2,Col_3)` | `MAJ(00110000,00000110,11001100)` | `00000100` |

## Final answer

\boxed{00000100}
