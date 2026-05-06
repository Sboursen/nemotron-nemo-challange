## SHL_0
SHL_0(x): 8-bit logical left shift by 0.
The output is unchanged.
No bits are discarded.
No wrap occurs.

## SHL_1
SHL_1(x): 8-bit logical left shift by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_1(x) = b6 b5 b4 b3 b2 b1 b0 0.
Original b7 is discarded.
A 0 is inserted at b0.
No wrap occurs.

## SHL_2
SHL_2(x): 8-bit logical left shift by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_2(x) = b5 b4 b3 b2 b1 b0 0 0.
Original b7..b6 are discarded.
0s are inserted at b1..b0.
No wrap occurs.

## SHL_3
SHL_3(x): 8-bit logical left shift by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_3(x) = b4 b3 b2 b1 b0 0 0 0.
Original b7..b5 are discarded.
0s are inserted at b2..b0.
No wrap occurs.

## SHL_4
SHL_4(x): 8-bit logical left shift by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_4(x) = b3 b2 b1 b0 0 0 0 0.
Original b7..b4 are discarded.
0s are inserted at b3..b0.
No wrap occurs.

## SHL_5
SHL_5(x): 8-bit logical left shift by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_5(x) = b2 b1 b0 0 0 0 0 0.
Original b7..b3 are discarded.
0s are inserted at b4..b0.
No wrap occurs.

## SHL_6
SHL_6(x): 8-bit logical left shift by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_6(x) = b1 b0 0 0 0 0 0 0.
Original b7..b2 are discarded.
0s are inserted at b5..b0.
No wrap occurs.

## SHL_7
SHL_7(x): 8-bit logical left shift by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_7(x) = b0 0 0 0 0 0 0 0.
Original b7..b1 are discarded.
0s are inserted at b6..b0.
No wrap occurs.

## SHR_0
SHR_0(x): 8-bit logical right shift by 0.
The output is unchanged.
No bits are discarded.
No wrap occurs.

## SHR_1
SHR_1(x): 8-bit logical right shift by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_1(x) = 0 b7 b6 b5 b4 b3 b2 b1.
Original b0 is discarded.
A 0 is inserted at b7.
No wrap occurs.

## SHR_2
SHR_2(x): 8-bit logical right shift by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_2(x) = 0 0 b7 b6 b5 b4 b3 b2.
Original b1..b0 are discarded.
0s are inserted at b7..b6.
No wrap occurs.

## SHR_3
SHR_3(x): 8-bit logical right shift by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_3(x) = 0 0 0 b7 b6 b5 b4 b3.
Original b2..b0 are discarded.
0s are inserted at b7..b5.
No wrap occurs.

## SHR_4
SHR_4(x): 8-bit logical right shift by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_4(x) = 0 0 0 0 b7 b6 b5 b4.
Original b3..b0 are discarded.
0s are inserted at b7..b4.
No wrap occurs.

## SHR_5
SHR_5(x): 8-bit logical right shift by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_5(x) = 0 0 0 0 0 b7 b6 b5.
Original b4..b0 are discarded.
0s are inserted at b7..b3.
No wrap occurs.

## SHR_6
SHR_6(x): 8-bit logical right shift by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_6(x) = 0 0 0 0 0 0 b7 b6.
Original b5..b0 are discarded.
0s are inserted at b7..b2.
No wrap occurs.

## SHR_7
SHR_7(x): 8-bit logical right shift by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_7(x) = 0 0 0 0 0 0 0 b7.
Original b6..b0 are discarded.
0s are inserted at b7..b1.
No wrap occurs.

## ROTL_0
ROTL_0(x): 8-bit rotate left by 0.
The output is unchanged.
No bits are discarded.

## ROTL_1
ROTL_1(x): 8-bit rotate left by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_1(x) = b6 b5 b4 b3 b2 b1 b0 b7.
Original b7 wraps into b0.
No bits are discarded.

## ROTL_2
ROTL_2(x): 8-bit rotate left by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_2(x) = b5 b4 b3 b2 b1 b0 b7 b6.
Original b7..b6 wrap into b1..b0.
No bits are discarded.

## ROTL_3
ROTL_3(x): 8-bit rotate left by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_3(x) = b4 b3 b2 b1 b0 b7 b6 b5.
Original b7..b5 wrap into b2..b0.
No bits are discarded.

## ROTL_4
ROTL_4(x): 8-bit rotate left by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_4(x) = b3 b2 b1 b0 b7 b6 b5 b4.
Original b7..b4 wrap into b3..b0.
No bits are discarded.
Equivalent to ROTR_4 for 8-bit values.

## ROTL_5
ROTL_5(x): 8-bit rotate left by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_5(x) = b2 b1 b0 b7 b6 b5 b4 b3.
Original b7..b3 wrap into b4..b0.
No bits are discarded.
Equivalent to ROTR_3 for 8-bit values.

## ROTL_6
ROTL_6(x): 8-bit rotate left by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_6(x) = b1 b0 b7 b6 b5 b4 b3 b2.
Original b7..b2 wrap into b5..b0.
No bits are discarded.
Equivalent to ROTR_2 for 8-bit values.

## ROTL_7
ROTL_7(x): 8-bit rotate left by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_7(x) = b0 b7 b6 b5 b4 b3 b2 b1.
Original b7..b1 wrap into b6..b0.
No bits are discarded.
Equivalent to ROTR_1 for 8-bit values.

## ROTR_0
ROTR_0(x): 8-bit rotate right by 0.
The output is unchanged.
No bits are discarded.
Equivalent to ROTL_0 for 8-bit values.

## ROTR_1
ROTR_1(x): 8-bit rotate right by 1.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_1(x) = b0 b7 b6 b5 b4 b3 b2 b1.
Original b0 wraps into b7.
No bits are discarded.

## ROTR_2
ROTR_2(x): 8-bit rotate right by 2.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_2(x) = b1 b0 b7 b6 b5 b4 b3 b2.
Original b1..b0 wrap into b7..b6.
No bits are discarded.

## ROTR_3
ROTR_3(x): 8-bit rotate right by 3.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_3(x) = b2 b1 b0 b7 b6 b5 b4 b3.
Original b2..b0 wrap into b7..b5.
No bits are discarded.

## ROTR_4
ROTR_4(x): 8-bit rotate right by 4.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_4(x) = b3 b2 b1 b0 b7 b6 b5 b4.
Original b3..b0 wrap into b7..b4.
No bits are discarded.
Equivalent to ROTL_4 for 8-bit values.

## ROTR_5
ROTR_5(x): 8-bit rotate right by 5.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_5(x) = b4 b3 b2 b1 b0 b7 b6 b5.
Original b4..b0 wrap into b7..b3.
No bits are discarded.
Equivalent to ROTL_3 for 8-bit values.

## ROTR_6
ROTR_6(x): 8-bit rotate right by 6.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_6(x) = b5 b4 b3 b2 b1 b0 b7 b6.
Original b5..b0 wrap into b7..b2.
No bits are discarded.
Equivalent to ROTL_2 for 8-bit values.

## ROTR_7
ROTR_7(x): 8-bit rotate right by 7.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_7(x) = b6 b5 b4 b3 b2 b1 b0 b7.
Original b6..b0 wrap into b7..b1.
No bits are discarded.
Equivalent to ROTL_1 for 8-bit values.

## NOT
NOT(x): bitwise complement over exactly 8 bits.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
NOT(x) = !b7 !b6 !b5 !b4 !b3 !b2 !b1 !b0.

Identities:
x XOR NOT(x) = 11111111
NOT(00000000) = 11111111
NOT(11111111) = 00000000

## REV
REV(x): 8-bit bit reversal.
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
REV(x) = b0 b1 b2 b3 b4 b5 b6 b7.
Original bit positions are mirrored across the byte.
No bits are discarded.
Not rotation: bits do not wrap around; their order is fully reversed.

## AND
AND(x,y): bitwise conjunction.
Each output bit is 1 iff both corresponding input bits are 1.

Truth table:
0 AND 0 = 0
0 AND 1 = 0
1 AND 0 = 0
1 AND 1 = 1

Identities:
x AND 11111111 = x
x AND 00000000 = 00000000
x AND x = x
x AND NOT(x) = 00000000

## OR
OR(x,y): bitwise disjunction.
Each output bit is 1 iff at least one corresponding input bit is 1.

Truth table:
0 OR 0 = 0
0 OR 1 = 1
1 OR 0 = 1
1 OR 1 = 1

Identities:
x OR 00000000 = x
x OR 11111111 = 11111111
x OR x = x
x OR NOT(x) = 11111111

## XOR
XOR(x,y): bitwise exclusive-or.
Each output bit is 1 iff the corresponding input bits differ.

Truth table:
0 XOR 0 = 0
0 XOR 1 = 1
1 XOR 0 = 1
1 XOR 1 = 0

Identities:
x XOR 00000000 = x
x XOR 11111111 = NOT(x)
x XOR x = 00000000
x XOR y XOR y = x

Diff rule:
If Diff_A_OUT = A XOR OUT = M, then A XOR M = OUT.

## MAJ
MAJ(x,y,z): bitwise majority vote.
Each output bit is 1 iff at least two of the three corresponding input bits are 1.

Equivalent formula:
MAJ(x,y,z) = (x AND y) OR (x AND z) OR (y AND z)

Special cases:
MAJ(x,x,y) = x
MAJ(x,y,00000000) = x AND y
MAJ(x,y,11111111) = x OR y

## CHOICE
CHOICE(s,a,b): bitwise selection.
For each bit position:
- if the selector bit from s is 1, take the corresponding bit from a
- if the selector bit from s is 0, take the corresponding bit from b

Equivalent formula:
CHOICE(s,a,b) = (s AND a) OR (NOT(s) AND b)

Special cases:
CHOICE(11111111,a,b) = a
CHOICE(00000000,a,b) = b
CHOICE(s,11111111,00000000) = s
CHOICE(s,00000000,11111111) = NOT(s)
