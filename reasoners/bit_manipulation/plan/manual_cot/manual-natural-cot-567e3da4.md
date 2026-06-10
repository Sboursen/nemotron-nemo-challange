# Bit manipulation proof

## Support rows
| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 00110001 | 00010011 |
| Row_2 | 00001001 | 00010000 |
| Row_3 | 01010110 | 01100101 |
| Row_4 | 01010001 | 00010101 |
| Row_5 | 01110100 | 01000111 |
| Row_6 | 10100110 | 01101010 |
| Row_7 | 10111000 | 10001011 |
| Row_8 | 01100100 | 01000110 |
| Row_9 | 01011011 | 00110101 |

## Query row
query_input: 01001000

## Formula Search

### Step_1
The current visible trace has IN, support-row OUT, and query_input.
Operation source: IN. OUT is evidence/check data only, not an operation source.

#### Col_1 evidence
Visible wraparound movement: support-row OUT follows a rotate-left-by-4 view of IN on 7 of 9 support rows.

source: IN. evidence target: support-row OUT.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b3..b0,b7..b4 | b7..b0 | 0001 / 0011 | 0001 / 0011 | match |
| Row_2 | b3..b0,b7..b4 | b7..b0 | 1001 / 0000 | 0001 / 0000 | mismatch |
| Row_3 | b3..b0,b7..b4 | b7..b0 | 0110 / 0101 | 0110 / 0101 | match |
| Row_4 | b3..b0,b7..b4 | b7..b0 | 0001 / 0101 | 0001 / 0101 | match |
| Row_5 | b3..b0,b7..b4 | b7..b0 | 0100 / 0111 | 0100 / 0111 | match |
| Row_6 | b3..b0,b7..b4 | b7..b0 | 0110 / 1010 | 0110 / 1010 | match |
| Row_7 | b3..b0,b7..b4 | b7..b0 | 1000 / 1011 | 1000 / 1011 | match |
| Row_8 | b3..b0,b7..b4 | b7..b0 | 0100 / 0110 | 0100 / 0110 | match |
| Row_9 | b3..b0,b7..b4 | b7..b0 | 1011 / 0101 | 0011 / 0101 | mismatch |

The checked offset is +4 with wraparound: IN[b3..b0] lands at OUT[b7..b4], and IN[b7..b4] lands at OUT[b3..b0]. These visible rows are not enough to establish the whole operation by themselves, but they give a consistent clue for this operand. I will materialize Col_1 = `ROTL_4(IN)` so the later AND composition can test how it combines with Col_2.

Col_1 = `ROTL_4(IN)`

#### Col_2 evidence
Visible top-bit inversion: OUT[b7] follows NOT IN[b0] on 6 of 9 support rows.

source: IN. derived check: NOT IN[b0] against support-row OUT[b7]. evidence target: support-row OUT.

This table checks movement plus inversion. `source IN positions` map to `checked OUT positions`; `NOT IN bits` are compared with support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | b7 | 1 | 0 | 0 | match |
| Row_2 | b0 | b7 | 1 | 0 | 0 | match |
| Row_3 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_4 | b0 | b7 | 1 | 0 | 0 | match |
| Row_5 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_6 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_7 | b0 | b7 | 0 | 1 | 1 | match |
| Row_8 | b0 | b7 | 0 | 1 | 0 | mismatch |
| Row_9 | b0 | b7 | 1 | 0 | 0 | match |

Visible fixed-one support inside the low region:

fill-effect check: `NOT_SHL_7(IN)` has a low fixed-one region. evidence target: checked support-row OUT positions inside that region.

This table checks fixed-fill positions. `fixed-effect region` names the operation-implied region; `checked bit positions` names the support-row OUT positions actually checked in that row.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | NOT_SHL_7 low fill | b6..b4,b1..b0 | 111 / 11 | 001 / 11 | mismatch |
| Row_2 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010000 | mismatch |
| Row_3 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1100101 | mismatch |
| Row_4 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0010101 | mismatch |
| Row_5 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1000111 | mismatch |
| Row_6 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1101010 | mismatch |
| Row_7 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0001011 | mismatch |
| Row_8 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 1000110 | mismatch |
| Row_9 | NOT_SHL_7 low fill | b6..b0 | 1111111 | 0110101 | mismatch |

The top offset is +7: IN[b0] lands at OUT[b7] after inversion. This table shows that the visible fixed-fill part is weak against support-row OUT because OUT is the final composition, not the standalone operand. I will materialize Col_2 = `NOT_SHL_7(IN)` so the later AND composition can test how it combines with Col_1.

Col_2 = `NOT_SHL_7(IN)`

#### Step_1 materialization

Materializing the Step_1 columns on the support rows gives:

| row | Col_1 = `ROTL_4(IN)` full value | Col_2 = `NOT_SHL_7(IN)` full value |
| --- | --- | --- |
| Row_1 | 00010011 | 01111111 |
| Row_2 | 10010000 | 01111111 |
| Row_3 | 01100101 | 11111111 |
| Row_4 | 00010101 | 01111111 |
| Row_5 | 01000111 | 11111111 |
| Row_6 | 01101010 | 11111111 |
| Row_7 | 10001011 | 11111111 |
| Row_8 | 01000110 | 11111111 |
| Row_9 | 10110101 | 01111111 |

### Step_2
The current visible trace has IN, support-row OUT, query_input, Col_1, and Col_2.
Operation sources: Col_1, Col_2. OUT is evidence/check data only, not an operation source.

AND evidence has two visible domains: when Col_2 is 0, OUT is forced to 0; when Col_2 is 1, OUT follows Col_1.

source condition: Col_2 = `NOT_SHL_7(IN)` is 0. evidence target: support-row OUT.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_2`, `Col_1`, `forced OUT bits`, and `OUT bits` are all read or derived at those same positions.

| row | checked bit positions | Col_2 = `NOT_SHL_7(IN)` bits | Col_1 = `ROTL_4(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | 0 | 0 | 0 | 0 | match |
| Row_2 | b7 | 0 | 1 | 0 | 0 | match |
| Row_4 | b7 | 0 | 0 | 0 | 0 | match |
| Row_9 | b7 | 0 | 1 | 0 | 0 | match |

source condition: Col_2 = `NOT_SHL_7(IN)` is 1. evidence target: support-row OUT.

In these rows, the checked positions are where Col_2 is 1, so AND should follow Col_1.

| row | checked bit positions | Col_2 = `NOT_SHL_7(IN)` bits | Col_1 = `ROTL_4(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b6..b0 | 1111111 | 0010011 | 0010011 | 0010011 | match |
| Row_2 | b6..b0 | 1111111 | 0010000 | 0010000 | 0010000 | match |
| Row_3 | b7..b0 | 11111111 | 01100101 | 01100101 | 01100101 | match |
| Row_4 | b6..b0 | 1111111 | 0010101 | 0010101 | 0010101 | match |
| Row_5 | b7..b0 | 11111111 | 01000111 | 01000111 | 01000111 | match |
| Row_6 | b7..b0 | 11111111 | 01101010 | 01101010 | 01101010 | match |
| Row_7 | b7..b0 | 11111111 | 10001011 | 10001011 | 10001011 | match |
| Row_8 | b7..b0 | 11111111 | 01000110 | 01000110 | 01000110 | match |
| Row_9 | b6..b0 | 1111111 | 0110101 | 0110101 | 0110101 | match |

When Col_2 is 0, OUT is forced to 0. When Col_2 is 1, OUT follows Col_1. That is an AND operation, so materialize:

Col_3 = `AND(Col_1,Col_2)`

Materializing Col_3 on the support rows gives:

| row | Col_3 = `AND(Col_1,Col_2)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00010011 | 00010011 | match |
| Row_2 | 00010000 | 00010000 | match |
| Row_3 | 01100101 | 01100101 | match |
| Row_4 | 00010101 | 00010101 | match |
| Row_5 | 01000111 | 01000111 | match |
| Row_6 | 01101010 | 01101010 | match |
| Row_7 | 10001011 | 10001011 | match |
| Row_8 | 01000110 | 01000110 | match |
| Row_9 | 00110101 | 00110101 | match |

Col_3 matches support output OUT on every support row.

## Found formula

Col_1 = `ROTL_4(IN)`
Col_2 = `NOT_SHL_7(IN)`
Col_3 = `AND(Col_1,Col_2)`

Full formula:

`AND(ROTL_4(IN), NOT_SHL_7(IN))`

## Formula replay

query_input = `01001000`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `ROTL_4(IN)` | `ROTL_4(01001000)` | `10000100` |
| Col_2 | `NOT_SHL_7(IN)` | `NOT_SHL_7(01001000)` | `11111111` |
| Col_3 | `AND(Col_1,Col_2)` | `AND(10000100,11111111)` | `10000100` |

## Final answer
\boxed{10000100}
