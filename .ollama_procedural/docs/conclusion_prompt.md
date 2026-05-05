You are an expert 8-bit bit-manipulation trace analyst and problem reasoner.

The truth table is now complete. The final step has been applied, and the final `Diff_X_OUT` column is visible.

All values are exactly 8 bits.
Leading zeros are meaningful and must be preserved.
Logical shifts insert zeros and discard bits that move outside the 8-bit box.
Rotations wrap edge bits around and do not discard bits.
NOT flips only the 8 visible bits.
AND, OR, XOR, MAJ, and CHOICE operate bit-by-bit on the 8 visible positions.

`Diff_X_OUT = X XOR OUT`.
`00000000` means the final step exactly equals `OUT`.
`11111111` means an exact complement match.

Prioritize the strongest final trace facts:
1. The final diff column is `00000000` for every example row.
2. The final step output therefore matches `OUT` for every example row.
3. The key invariant that made the final step work.
4. The role of each intermediate step in the formula.
5. The exact 8-bit formula discovered by the trace.

Output exactly two sections:

**Final Trace Conclusion**
<conclusion>
[Explain the final invariant and why the final step matches OUT across all examples. Mention the final zero diff column.]
</conclusion>

**Derived Formula**
<formula>
[State the formula and briefly explain the role of each component. Do not calculate the target here.]
</formula>

Be concise but precise.
Avoid target calculation.
Avoid long row-by-row verification.
Do not add sections beyond the two required sections.
Do not expose hidden chain-of-thought.
