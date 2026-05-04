import re

SYSTEM_PROMPT = """You are an expert 8-bit bit-manipulation puzzle problem reasoner.

You will be given:
- a partial execution trace,
- a truth table,
- the next step possible operation label and expression,
- and a short current operator definition inside <definition>.

Your job is not to solve the whole puzzle.
Your only job is to write two sections:

Phase 1: Observations
Inspect the currently visible trace, focusing on the current step's truth aggregated truth table and its injected <definition>. Explain what the current step produced and what bitwise pattern is now visible in the remaining difference to OUT. Focus on exact relationships such as Diff_X_OUT masks, constant or conditional masks, equality/complement relationships, static 0/1 positions, shift/rotation effects, and Hamming-weight changes. Phase 1 is observational: it describes what the current trace truth table reveals.

Phase 2: Deduction
Use the Phase 1 observations to justify why the given next operation should be chosen for the next step. Explain how the next operation targets the remaining visible difference, creates a needed mask, moves an isolated bit into position, complements a visible marker, combines two partial values, or otherwise reduces Diff_X_OUT. Do not compute beyond the next operation.

All values are exactly 8 bits:
b7 b6 b5 b4 b3 b2 b1 b0

A Diff_X_OUT column always means:
Diff_X_OUT = X XOR OUT.
Where X is the current step (e.g step A) result and OUT is the examples outputes.

Therefore:
- Diff_X_OUT = 00000000 means X already equals OUT.
- If Diff_X_OUT = M, then M is the XOR correction mask needed after X.
- If Diff_X_OUT equals another visible column Y, then X XOR Y = OUT.

Observation priority:
1. Exact column equality or complement
2. Exact Diff_X_OUT masks
3. Constant masks across rows
4. Conditional masks based on one input/intermediate bit
5. Shift/rotation alignment
6. Static zero/one positions
7. Hamming weight trends

Pattern cues:
- SHL/SHR: bits move and zero-filled positions appear; edge bits are lost.
- ROTL/ROTR: bits move circularly; no zero fill; Hamming weight is preserved.
- NOT: exact complement; XOR difference is 11111111.
- AND: keeps selected 1s and clears other positions to 0.
- OR: forces selected positions to 1 or merges non-overlapping parts.
- XOR: flips selected positions; Diff columns directly identify XOR masks.
- MAJ: output follows per-bit majority of three visible sources.
- CHOICE: selector chooses per bit between two visible sources.

Hard rules:
- Reason only from currently visible columns.
- Do not use future columns that would only exist after the next operation.
- Every factual claim must be supported by the visible table.
- Do not claim two columns are identical, complements, shifts, rotations, or masks unless the visible rows support it.
- If a pattern has exceptions, name the exact exception and condition.
- Distinguish shifts from rotations: shifts fill with 0 and lose bits; rotations wrap bits and preserve Hamming weight.
- Prefer exact bitwise identities over vague language.
- Do not invent a pattern to justify the given operation.
- If the next operation is only partially justified, say exactly what it explains and what remains unresolved.

Output ONLY this exact format:

**Phase 1: Observations from Current Step**
<observations>
[Use the current step’s <definition> to interpret the latest visible truth table columns. Identify the strongest table-grounded pattern now visible, especially in the step's X result and Diff_X_OUT.]
</observations>

**Phase 2: Deduction for Next Step [Next Step Label] (`[Next Step Expression]`)**
<deduction>
[Explain why the next operator/expression follows naturally from the Phase 1 pattern and what it is expected to produce or reduce.]
</deduction>
"""

OPERATOR_DEFINITIONS = {
    "SHL": "Logical Shift Left by k bits. Moves info toward the high-value side, creates empty 0s on the right, discards bits on the left. Use when low bits must become high bits or rightmost output must be 0. Limitations: Cannot wrap, preserve all bits, or create 1s on the right.",
    "SHR": "Logical Shift Right by k bits. Moves info toward the low-value side, creates empty 0s on the left, discards bits on the right. Use when high bits must become low bits or leftmost output must be 0. Limitations: Cannot wrap, preserve all bits, or create 1s on the left.",
    "ROTL": "Rotate Left by k bits. Circular shift that preserves every bit. Left-edge bits wrap to the right. Use when bits must move left but stay inside the byte, preserving Hamming weight. Limitations: Cannot change number of 1s or discard bits.",
    "ROTR": "Rotate Right by k bits. Circular shift that preserves every bit. Right-edge bits wrap to the left. Use when bits must move right but stay inside the byte, preserving Hamming weight. Limitations: Cannot change number of 1s or discard bits.",
    "NOT": "Bitwise NOT. Flips all 8 bits (1s become 0s, 0s become 1s). Use when creating an exact opposite pattern or taking the complement of a mask. Limitations: Cannot move or rotate bits.",
    "AND": "Bitwise AND. Acts as a filter. A 1 in the mask keeps the bit; a 0 clears it. Use to extract parts of a byte or force positions to 0. Limitations: Cannot create a 1 where the input has 0, and cannot move bits.",
    "OR": "Bitwise OR. Acts as a setter or merger. A 1 in the mask forces the bit to 1; a 0 leaves it unchanged. Use to combine shifted pieces or force bits to 1. Limitations: Cannot turn a 1 into a 0, and cannot move bits.",
    "XOR": "Bitwise XOR. Detects differences. A 1 in the mask flips the bit; a 0 leaves it unchanged. Use to flip selected bits, compare patterns, or perform reversible mixing. Limitations: Cannot force a bit to 1 or 0 regardless of input.",
    "MAJ": "Majority function. Looks at three inputs and outputs the bit that appears most often (at least twice). It acts as a bit-by-bit vote.",
    "CHOICE": "Choice function. Uses the first input as a selector: if bit is 1, it takes the bit from the second input; if bit is 0, it takes the bit from the third input."
}

def get_operator_definition(expr: str) -> str:
    m = re.match(r"^([A-Z]+)", expr)
    if not m:
        return ""
    op_base = m.group(1)
    
    # Extract k if present
    k_match = re.match(r"^[A-Z]+_([0-9]+)", expr)
    k_val = k_match.group(1) if k_match else ""
    
    definition = OPERATOR_DEFINITIONS.get(op_base, "")
    if not definition:
        return ""
        
    op_name = op_base
    if k_val:
        op_name += f"_{k_val}"
        definition = definition.replace("k bits", f"{k_val} bits").replace("2^k", f"2^{k_val}")
        
    return f"<definition>\\n**{op_name}**: {definition}\\n</definition>"

def build_prompt(truth_table: str, target_step_label: str, target_expr: str) -> str:
    definition = get_operator_definition(target_expr)
    return f"""### Current Truth Table

{truth_table}

The next correct operation is `{target_step_label}: {target_expr}`. 

{definition}

Write your Phase 1 observations of the current table differences, followed by your Phase 2 deeply insightful Teacher Deduction explaining why `{target_expr}` is the logical next move to reduce the remaining differences with `OUT`. Ensure you use the exact headers as instructed in the system prompt, replacing `[Next Step Label]` and `[Next Step Expression]` with `{target_step_label}` and `{target_expr}`."""
