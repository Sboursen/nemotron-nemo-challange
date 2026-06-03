# Standalone Contract: Formula, Bit Operations, And Replay

This file is the local source of truth for formula parsing, normalization, exact 8-bit operations, and private replay.

## Bit Strings And Bit Labels

- Every proof-facing value is exactly 8 characters from `[01]`.
- Public bit labels run from most significant bit `b7` to least significant bit `b0`.
- String index `0` is `b7`; string index `7` is `b0`.
- Public bit-slice labels are inclusive. `b5..b3` means `b5`, `b4`, and `b3`.
- DTOs must not expose half-open slice notation.

## Exact 8-Bit Operations

All operations validate inputs before computing and return an 8-bit binary string.

- `NOT(x)`: bitwise invert.
- `SHL_k(x)`: logical shift left by `k`; result `b7..bk = source b(7-k)..b0`; result `b(k-1)..b0 = 0`.
- `SHR_k(x)`: logical shift right by `k`; result `b7..b(8-k) = 0`; result `b(7-k)..b0 = source b7..bk`.
- `ROTL_k(x)`: rotate left by `k` under 8-bit semantics.
- `ROTR_k(x)`: normalize to `ROTL_(8-k)%8(x)` before public planning/rendering.
- `AND(a,b)`: bitwise and.
- `OR(a,b)`: bitwise or.
- `XOR(a,b)`: bitwise xor.
- `MAJ(a,b,c)`: per bit, output `1` when at least two sources are `1`, else `0`.
- `CHOICE(selector,true_source,false_source)`: per bit, choose `true_source` when selector bit is `1`, else `false_source`.

Shift/rotate suffix amounts are operator parameters in the inclusive integer domain `0..7`. Reject negative, non-integer, missing, or out-of-range amounts with `formula_parse_error` or `unsupported_formula_shape`. Do not normalize amount `8` to `0`. Formula constants are unsupported v1 formula shapes.

## Formula Grammar

Supported syntax tokens:

- `IN`
- unary tokens: `NOT(expr)`, `SHL_k(expr)`, `SHR_k(expr)`, `ROTL_k(expr)`, `ROTR_k(expr)`
- compact unary suffixes: `SHL1(IN)`, `SHR4(IN)`, `ROTL2(IN)`, `ROTR3(IN)`
- underscored unary suffixes: `SHL_1(IN)`, `SHR_4(IN)`, `ROTL_2(IN)`, `ROTR_3(IN)`
- binary: `XOR(left,right)`, `AND(left,right)`, `OR(left,right)`
- ternary: `MAJ(a,b,c)`, `CHOICE(selector,true_source,false_source)`
- alias: `CH(selector,true_source,false_source)` normalizes to `CHOICE(...)`
- top-level infix ` XOR ` at parser depth `0`; normalize to `XOR(left,right)` AST form before lowering.

Accepted v1 formula shapes are stricter than the syntax tokens:

- `IN` is a valid source atom inside formulas and replay, but reject bare root `IN` in v1 materialization planning.
- Unary materialized leaves are transforms of `IN` only: `NOT(IN)`, `SHL_k(IN)`, `SHR_k(IN)`, `ROTL_k(IN)`, `ROTR_k(IN)`, and fused negated shift/rotate forms derived from `NOT(SHL_k(IN))`, `NOT(SHR_k(IN))`, or `NOT(ROTL_k(IN))`.
- Public unary expressions render only as unary operations over `IN`, including fused `NOT_SHL_k(IN)`, `NOT_SHR_k(IN)`, and `NOT_ROTL_k(IN)`.
- Composition nodes use only `IN` or materialized public columns `Col_N` as public sources.
- Composition lowering may consume private AST children, but the public expression must render as `XOR(IN,Col_1)`, `AND(Col_1,Col_2)`, `OR(IN,Col_2)`, `MAJ(IN,Col_1,Col_2)`, or `CHOICE(Col_1,IN,Col_2)`-style flat forms.
- Hard-fail unary-over-composition, nested unary-over-unary shapes not listed above, inline nested public composition expressions, and any formula that cannot be lowered to the v1 leaf-plus-composition model.
- A single accepted unary root is supported because it is a unary leaf over `IN` and also the root.

## Normalization Rules

- Normalize `CH` to `CHOICE`.
- Normalize `ROTR_k` to `ROTL_(8-k)%8`.
- Normalize compact suffixes to underscore public spelling, such as `SHL_1` and `ROTL_2`.
- Public DTO expressions always render flat functional form, never infix form.
- Fused negated shift/rotate leaves render as `NOT_SHL_k(IN)`, `NOT_SHR_k(IN)`, and `NOT_ROTL_k(IN)`.
- `NOT(IN)` remains a direct unary form because there is no shifted or rotated child to fuse.
- Do not render nested public unary spelling like `NOT(SHL_7(IN))`.
- Do not render composition expressions with inline formula arguments such as `XOR(SHL_1(IN),Col_2)`.

## Formula AST And Canonical Keys

Implement a normalized formula AST with fields equivalent to:

```python
@dataclass(frozen=True)
class FormulaNode:
    operator: str | None  # None or "IN" for input leaf
    args: tuple[FormulaNode, ...]
    shift_amount: int | None
```

Canonical structural keys are private. They exist only for equivalence/deduping and must not enter public DTOs or rewrite input.

Canonical-key rules:

- Dedup structurally equivalent formula subexpressions after operator normalization.
- Dedup commutative operation keys for `XOR`, `AND`, `OR`, and `MAJ`.
- Preserve ordered keys for `CHOICE(selector,true_source,false_source)`.
- Do not dedup expressions merely because they produce the same support-row values.
- Do not algebraically simplify expressions.
- Do not collapse `ROTL_0(IN)` into `IN`.
- Do not collapse `XOR(x,x)` into a constant.
- Do not collapse `AND(x,x)` or `OR(x,x)` into `x`.
- Do not rewrite `MAJ` or `CHOICE` into lower-level gates.

## Private Replay

Private replay evaluates `problem.chosen_formula` over each support-row `IN` and the query `target_input`.

Required checks:

- Every support-row replay value equals support-row `OUT`.
- Target replay value equals the exact fixture answer table in `README.md` for the required seven fixtures.
- Replay details, `chosen_formula`, formula DAG ids, and canonical keys remain private and are not public proof evidence.

Formula replay mismatch is a hard fail with `formula_replay_mismatch`.
