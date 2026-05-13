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

## NOT_SHL_0
NOT_SHL_0(x): apply SHL_0 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_0(x) = NOT(SHL_0(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_0(x) = b7 b6 b5 b4 b3 b2 b1 b0.
NOT_SHL_0(x) = !b7 !b6 !b5 !b4 !b3 !b2 !b1 !b0.
The shift leaves the bits unchanged.
No bits are discarded.
No wrap occurs.

## NOT_SHL_1
NOT_SHL_1(x): apply SHL_1 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_1(x) = NOT(SHL_1(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_1(x) = b6 b5 b4 b3 b2 b1 b0 0.
NOT_SHL_1(x) = !b6 !b5 !b4 !b3 !b2 !b1 !b0 1.
Original b7 is discarded before the final NOT.
The inserted 0 at b0 becomes 1 after the final NOT.
No wrap occurs.

## NOT_SHL_2
NOT_SHL_2(x): apply SHL_2 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_2(x) = NOT(SHL_2(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_2(x) = b5 b4 b3 b2 b1 b0 0 0.
NOT_SHL_2(x) = !b5 !b4 !b3 !b2 !b1 !b0 1 1.
Original b7..b6 are discarded before the final NOT.
The inserted 0s at b1..b0 become 1s after the final NOT.
No wrap occurs.

## NOT_SHL_3
NOT_SHL_3(x): apply SHL_3 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_3(x) = NOT(SHL_3(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_3(x) = b4 b3 b2 b1 b0 0 0 0.
NOT_SHL_3(x) = !b4 !b3 !b2 !b1 !b0 1 1 1.
Original b7..b5 are discarded before the final NOT.
The inserted 0s at b2..b0 become 1s after the final NOT.
No wrap occurs.

## NOT_SHL_4
NOT_SHL_4(x): apply SHL_4 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_4(x) = NOT(SHL_4(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_4(x) = b3 b2 b1 b0 0 0 0 0.
NOT_SHL_4(x) = !b3 !b2 !b1 !b0 1 1 1 1.
Original b7..b4 are discarded before the final NOT.
The inserted 0s at b3..b0 become 1s after the final NOT.
No wrap occurs.

## NOT_SHL_5
NOT_SHL_5(x): apply SHL_5 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_5(x) = NOT(SHL_5(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_5(x) = b2 b1 b0 0 0 0 0 0.
NOT_SHL_5(x) = !b2 !b1 !b0 1 1 1 1 1.
Original b7..b3 are discarded before the final NOT.
The inserted 0s at b4..b0 become 1s after the final NOT.
No wrap occurs.

## NOT_SHL_6
NOT_SHL_6(x): apply SHL_6 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_6(x) = NOT(SHL_6(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_6(x) = b1 b0 0 0 0 0 0 0.
NOT_SHL_6(x) = !b1 !b0 1 1 1 1 1 1.
Original b7..b2 are discarded before the final NOT.
The inserted 0s at b5..b0 become 1s after the final NOT.
No wrap occurs.

## NOT_SHL_7
NOT_SHL_7(x): apply SHL_7 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHL_7(x) = NOT(SHL_7(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHL_7(x) = b0 0 0 0 0 0 0 0.
NOT_SHL_7(x) = !b0 1 1 1 1 1 1 1.
Original b7..b1 are discarded before the final NOT.
The inserted 0s at b6..b0 become 1s after the final NOT.
No wrap occurs.

## NOT_SHR_0
NOT_SHR_0(x): apply SHR_0 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_0(x) = NOT(SHR_0(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_0(x) = b7 b6 b5 b4 b3 b2 b1 b0.
NOT_SHR_0(x) = !b7 !b6 !b5 !b4 !b3 !b2 !b1 !b0.
The shift leaves the bits unchanged.
No bits are discarded.
No wrap occurs.

## NOT_SHR_1
NOT_SHR_1(x): apply SHR_1 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_1(x) = NOT(SHR_1(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_1(x) = 0 b7 b6 b5 b4 b3 b2 b1.
NOT_SHR_1(x) = 1 !b7 !b6 !b5 !b4 !b3 !b2 !b1.
Original b0 is discarded before the final NOT.
The inserted 0 at b7 becomes 1 after the final NOT.
No wrap occurs.

## NOT_SHR_2
NOT_SHR_2(x): apply SHR_2 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_2(x) = NOT(SHR_2(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_2(x) = 0 0 b7 b6 b5 b4 b3 b2.
NOT_SHR_2(x) = 1 1 !b7 !b6 !b5 !b4 !b3 !b2.
Original b1..b0 are discarded before the final NOT.
The inserted 0s at b7..b6 become 1s after the final NOT.
No wrap occurs.

## NOT_SHR_3
NOT_SHR_3(x): apply SHR_3 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_3(x) = NOT(SHR_3(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_3(x) = 0 0 0 b7 b6 b5 b4 b3.
NOT_SHR_3(x) = 1 1 1 !b7 !b6 !b5 !b4 !b3.
Original b2..b0 are discarded before the final NOT.
The inserted 0s at b7..b5 become 1s after the final NOT.
No wrap occurs.

## NOT_SHR_4
NOT_SHR_4(x): apply SHR_4 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_4(x) = NOT(SHR_4(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_4(x) = 0 0 0 0 b7 b6 b5 b4.
NOT_SHR_4(x) = 1 1 1 1 !b7 !b6 !b5 !b4.
Original b3..b0 are discarded before the final NOT.
The inserted 0s at b7..b4 become 1s after the final NOT.
No wrap occurs.

## NOT_SHR_5
NOT_SHR_5(x): apply SHR_5 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_5(x) = NOT(SHR_5(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_5(x) = 0 0 0 0 0 b7 b6 b5.
NOT_SHR_5(x) = 1 1 1 1 1 !b7 !b6 !b5.
Original b4..b0 are discarded before the final NOT.
The inserted 0s at b7..b3 become 1s after the final NOT.
No wrap occurs.

## NOT_SHR_6
NOT_SHR_6(x): apply SHR_6 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_6(x) = NOT(SHR_6(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_6(x) = 0 0 0 0 0 0 b7 b6.
NOT_SHR_6(x) = 1 1 1 1 1 1 !b7 !b6.
Original b5..b0 are discarded before the final NOT.
The inserted 0s at b7..b2 become 1s after the final NOT.
No wrap occurs.

## NOT_SHR_7
NOT_SHR_7(x): apply SHR_7 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_SHR_7(x) = NOT(SHR_7(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
SHR_7(x) = 0 0 0 0 0 0 0 b7.
NOT_SHR_7(x) = 1 1 1 1 1 1 1 !b7.
Original b6..b0 are discarded before the final NOT.
The inserted 0s at b7..b1 become 1s after the final NOT.
No wrap occurs.

## NOT_ROTL_0
NOT_ROTL_0(x): apply ROTL_0 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_0(x) = NOT(ROTL_0(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_0(x) = b7 b6 b5 b4 b3 b2 b1 b0.
NOT_ROTL_0(x) = !b7 !b6 !b5 !b4 !b3 !b2 !b1 !b0.
The rotation leaves the bits unchanged.
No bits are discarded.

## NOT_ROTL_1
NOT_ROTL_1(x): apply ROTL_1 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_1(x) = NOT(ROTL_1(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_1(x) = b6 b5 b4 b3 b2 b1 b0 b7.
NOT_ROTL_1(x) = !b6 !b5 !b4 !b3 !b2 !b1 !b0 !b7.
Original b7 wraps into b0 before the final NOT.
No bits are discarded.

## NOT_ROTL_2
NOT_ROTL_2(x): apply ROTL_2 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_2(x) = NOT(ROTL_2(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_2(x) = b5 b4 b3 b2 b1 b0 b7 b6.
NOT_ROTL_2(x) = !b5 !b4 !b3 !b2 !b1 !b0 !b7 !b6.
Original b7..b6 wrap into b1..b0 before the final NOT.
No bits are discarded.

## NOT_ROTL_3
NOT_ROTL_3(x): apply ROTL_3 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_3(x) = NOT(ROTL_3(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_3(x) = b4 b3 b2 b1 b0 b7 b6 b5.
NOT_ROTL_3(x) = !b4 !b3 !b2 !b1 !b0 !b7 !b6 !b5.
Original b7..b5 wrap into b2..b0 before the final NOT.
No bits are discarded.

## NOT_ROTL_4
NOT_ROTL_4(x): apply ROTL_4 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_4(x) = NOT(ROTL_4(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_4(x) = b3 b2 b1 b0 b7 b6 b5 b4.
NOT_ROTL_4(x) = !b3 !b2 !b1 !b0 !b7 !b6 !b5 !b4.
Original b7..b4 wrap into b3..b0 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTR_4 for 8-bit values.

## NOT_ROTL_5
NOT_ROTL_5(x): apply ROTL_5 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_5(x) = NOT(ROTL_5(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_5(x) = b2 b1 b0 b7 b6 b5 b4 b3.
NOT_ROTL_5(x) = !b2 !b1 !b0 !b7 !b6 !b5 !b4 !b3.
Original b7..b3 wrap into b4..b0 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTR_3 for 8-bit values.

## NOT_ROTL_6
NOT_ROTL_6(x): apply ROTL_6 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_6(x) = NOT(ROTL_6(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_6(x) = b1 b0 b7 b6 b5 b4 b3 b2.
NOT_ROTL_6(x) = !b1 !b0 !b7 !b6 !b5 !b4 !b3 !b2.
Original b7..b2 wrap into b5..b0 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTR_2 for 8-bit values.

## NOT_ROTL_7
NOT_ROTL_7(x): apply ROTL_7 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTL_7(x) = NOT(ROTL_7(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTL_7(x) = b0 b7 b6 b5 b4 b3 b2 b1.
NOT_ROTL_7(x) = !b0 !b7 !b6 !b5 !b4 !b3 !b2 !b1.
Original b7..b1 wrap into b6..b0 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTR_1 for 8-bit values.

## NOT_ROTR_0
NOT_ROTR_0(x): apply ROTR_0 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_0(x) = NOT(ROTR_0(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_0(x) = b7 b6 b5 b4 b3 b2 b1 b0.
NOT_ROTR_0(x) = !b7 !b6 !b5 !b4 !b3 !b2 !b1 !b0.
The rotation leaves the bits unchanged.
No bits are discarded.
Equivalent to NOT_ROTL_0 for 8-bit values.

## NOT_ROTR_1
NOT_ROTR_1(x): apply ROTR_1 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_1(x) = NOT(ROTR_1(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_1(x) = b0 b7 b6 b5 b4 b3 b2 b1.
NOT_ROTR_1(x) = !b0 !b7 !b6 !b5 !b4 !b3 !b2 !b1.
Original b0 wraps into b7 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTL_7 for 8-bit values.

## NOT_ROTR_2
NOT_ROTR_2(x): apply ROTR_2 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_2(x) = NOT(ROTR_2(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_2(x) = b1 b0 b7 b6 b5 b4 b3 b2.
NOT_ROTR_2(x) = !b1 !b0 !b7 !b6 !b5 !b4 !b3 !b2.
Original b1..b0 wrap into b7..b6 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTL_6 for 8-bit values.

## NOT_ROTR_3
NOT_ROTR_3(x): apply ROTR_3 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_3(x) = NOT(ROTR_3(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_3(x) = b2 b1 b0 b7 b6 b5 b4 b3.
NOT_ROTR_3(x) = !b2 !b1 !b0 !b7 !b6 !b5 !b4 !b3.
Original b2..b0 wrap into b7..b5 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTL_5 for 8-bit values.

## NOT_ROTR_4
NOT_ROTR_4(x): apply ROTR_4 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_4(x) = NOT(ROTR_4(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_4(x) = b3 b2 b1 b0 b7 b6 b5 b4.
NOT_ROTR_4(x) = !b3 !b2 !b1 !b0 !b7 !b6 !b5 !b4.
Original b3..b0 wrap into b7..b4 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTL_4 for 8-bit values.

## NOT_ROTR_5
NOT_ROTR_5(x): apply ROTR_5 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_5(x) = NOT(ROTR_5(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_5(x) = b4 b3 b2 b1 b0 b7 b6 b5.
NOT_ROTR_5(x) = !b4 !b3 !b2 !b1 !b0 !b7 !b6 !b5.
Original b4..b0 wrap into b7..b3 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTL_3 for 8-bit values.

## NOT_ROTR_6
NOT_ROTR_6(x): apply ROTR_6 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_6(x) = NOT(ROTR_6(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_6(x) = b5 b4 b3 b2 b1 b0 b7 b6.
NOT_ROTR_6(x) = !b5 !b4 !b3 !b2 !b1 !b0 !b7 !b6.
Original b5..b0 wrap into b7..b2 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTL_2 for 8-bit values.

## NOT_ROTR_7
NOT_ROTR_7(x): apply ROTR_7 first, then bitwise NOT over the 8-bit result.
Equivalent formula: NOT_ROTR_7(x) = NOT(ROTR_7(x)).
If x = b7 b6 b5 b4 b3 b2 b1 b0, then:
ROTR_7(x) = b6 b5 b4 b3 b2 b1 b0 b7.
NOT_ROTR_7(x) = !b6 !b5 !b4 !b3 !b2 !b1 !b0 !b7.
Original b6..b0 wrap into b7..b1 before the final NOT.
No bits are discarded.
Equivalent to NOT_ROTL_1 for 8-bit values.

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
Each output bit is 1 iff at least one corresponding input bits is 1.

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
