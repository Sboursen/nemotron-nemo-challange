# Bit manipulation proof

## Support rows

| row | IN | OUT |
| --- | --- | --- |
| Row_1 | 11000011 | 00000000 |
| Row_2 | 01000010 | 00000000 |
| Row_3 | 11000101 | 00000000 |
| Row_4 | 00101101 | 00000000 |
| Row_5 | 11001111 | 00000000 |
| Row_6 | 01101110 | 00000000 |
| Row_7 | 10101110 | 00000001 |
| Row_8 | 10111110 | 00000001 |

## Query row

query_input = `00100001`

## Finding the formula

### Step 1

We are given input/output support rows and a query input.
I use IN as the operation source and compare candidates against OUT.

#### Checking Col_1

Visible fixed-fill clue: the high seven OUT bits are zero on every support row, which is consistent with a right shift by 7.

I compare this candidate from IN against the support-row OUT values.

This table checks a fixed-effect region. `fixed-effect region` names the operation effect, `checked bit positions` names the OUT positions being inspected, and `OUT bits` are read from support-row OUT at those positions.

| row | fixed-effect region | checked bit positions | expected fill bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_2 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_3 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_4 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_5 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_6 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_7 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |
| Row_8 | SHR_7 high fill | b7..b1 | 0000000 | 0000000 | match |

Visible shifted-bit check: the only non-fill bit of `SHR_7(IN)` is result b0 from IN[b7]. Support-row OUT shows that relation on 5 of 8 rows; the other rows are compatible with later composition rather than standalone unary evidence.

This table checks a movement relation. `source IN positions` and `checked OUT positions` are different bit-position schemes linked by the stated shift offset; `OUT bits` are read from support-row OUT at the checked positions.

| row | source IN positions | checked OUT positions | IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b7 | b0 | 1 | 0 | mismatch |
| Row_2 | b7 | b0 | 0 | 0 | match |
| Row_3 | b7 | b0 | 1 | 0 | mismatch |
| Row_4 | b7 | b0 | 0 | 0 | match |
| Row_5 | b7 | b0 | 1 | 0 | mismatch |
| Row_6 | b7 | b0 | 0 | 0 | match |
| Row_7 | b7 | b0 | 1 | 1 | match |
| Row_8 | b7 | b0 | 1 | 1 | match |

This table shows the visible fixed-fill part. The moved b0 rows remain partial, so the column is introduced as a materialized operand for the later AND composition evidence.

Col_1 = `SHR_7(IN)`

#### Checking Col_2

Visible complement clue: at the low output bit, OUT follows `NOT IN` on 6 of 8 support rows. The mismatches leave this as partial unary evidence before composition.

I compare this candidate from IN against the support-row OUT values.

This table checks an inverted same-position relation. `checked bit positions` names one shared bit-position scheme. `IN bits`, `NOT IN bits`, and `OUT bits` are all read or derived at those same positions.

| row | checked bit positions | IN bits | NOT IN bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | 1 | 0 | 0 | match |
| Row_2 | b0 | 0 | 1 | 0 | mismatch |
| Row_3 | b0 | 1 | 0 | 0 | match |
| Row_4 | b0 | 1 | 0 | 0 | match |
| Row_5 | b0 | 1 | 0 | 0 | match |
| Row_6 | b0 | 0 | 1 | 0 | mismatch |
| Row_7 | b0 | 0 | 1 | 1 | match |
| Row_8 | b0 | 0 | 1 | 1 | match |

This is partial visible evidence for the complement operand, not proof that OUT is simply `NOT(IN)`. I will materialize Col_2 = `NOT(IN)` so the later AND composition can show how it combines with Col_1.

Col_2 = `NOT(IN)`

Materializing the Step 1 columns on the support rows gives:

| row | Col_1 = `SHR_7(IN)` full value | Col_2 = `NOT(IN)` full value |
| --- | --- | --- |
| Row_1 | 00000001 | 00111100 |
| Row_2 | 00000000 | 10111101 |
| Row_3 | 00000001 | 00111010 |
| Row_4 | 00000000 | 11010010 |
| Row_5 | 00000001 | 00110000 |
| Row_6 | 00000000 | 10010001 |
| Row_7 | 00000001 | 01010001 |
| Row_8 | 00000001 | 01000001 |

### Step 2

At this point the proof has IN, OUT support rows, the query input, Col_1, and Col_2.
I use Col_1, Col_2 as operation sources and compare candidates against OUT.

AND evidence has two visible domains: when Col_1 is 0, OUT is forced to 0; when Col_1 is 1, OUT follows Col_2.

#### Force-zero domain

I compare the Col_1 = `SHR_7(IN)` is 0 case against the support-row OUT values.

In each row, `checked bit positions` names one shared bit-position scheme. `Col_1`, `Col_2`, `forced OUT bits`, and `OUT bits` are all read or derived at those same positions.

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | forced OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b7..b1 | 0000000 | 0011110 | 0000000 | 0000000 | match |
| Row_2 | b7..b0 | 00000000 | 10111101 | 00000000 | 00000000 | match |
| Row_3 | b7..b1 | 0000000 | 0011101 | 0000000 | 0000000 | match |
| Row_4 | b7..b0 | 00000000 | 11010010 | 00000000 | 00000000 | match |
| Row_5 | b7..b1 | 0000000 | 0011000 | 0000000 | 0000000 | match |
| Row_6 | b7..b0 | 00000000 | 10010001 | 00000000 | 00000000 | match |
| Row_7 | b7..b1 | 0000000 | 0101000 | 0000000 | 0000000 | match |
| Row_8 | b7..b1 | 0000000 | 0100000 | 0000000 | 0000000 | match |

#### Follow domain

I compare the Col_1 = `SHR_7(IN)` is 1 case against the support-row OUT values.

In these rows, the only checked position is b0. Since Col_1[b0] = 1, AND should follow Col_2[b0].

| row | checked bit positions | Col_1 = `SHR_7(IN)` bits | Col_2 = `NOT(IN)` bits | expected OUT bits | OUT bits | status |
| --- | --- | --- | --- | --- | --- | --- |
| Row_1 | b0 | 1 | 0 | 0 | 0 | match |
| Row_3 | b0 | 1 | 0 | 0 | 0 | match |
| Row_5 | b0 | 1 | 0 | 0 | 0 | match |
| Row_7 | b0 | 1 | 1 | 1 | 1 | match |
| Row_8 | b0 | 1 | 1 | 1 | 1 | match |

That is an AND operation, so I materialize:

Col_3 = `AND(Col_1,Col_2)`

| row | Col_3 = `AND(Col_1,Col_2)` full value | OUT full value | status |
| --- | --- | --- | --- |
| Row_1 | 00000000 | 00000000 | match |
| Row_2 | 00000000 | 00000000 | match |
| Row_3 | 00000000 | 00000000 | match |
| Row_4 | 00000000 | 00000000 | match |
| Row_5 | 00000000 | 00000000 | match |
| Row_6 | 00000000 | 00000000 | match |
| Row_7 | 00000001 | 00000001 | match |
| Row_8 | 00000001 | 00000001 | match |

Col_3 matches support output OUT on every support row.

## Formula found

Col_1 = `SHR_7(IN)`
Col_2 = `NOT(IN)`
Col_3 = `AND(Col_1,Col_2)`

Full formula:

`AND(SHR_7(IN), NOT(IN))`

## Applying the formula to the query

query_input = `00100001`

| column | expression | calculation | value |
| --- | --- | --- | --- |
| Col_1 | `SHR_7(IN)` | `SHR_7(00100001)` | `00000000` |
| Col_2 | `NOT(IN)` | `NOT(00100001)` | `11011110` |
| Col_3 | `AND(Col_1,Col_2)` | `AND(00000000,11011110)` | `00000000` |

## Boxed answer
\boxed{00000000}
