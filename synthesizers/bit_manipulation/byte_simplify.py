from __future__ import annotations

from .dsl import ByteExpr, expr_display

COMMUTATIVE = {"AND", "OR", "XOR", "MAJ"}


def expr_depth(expr: ByteExpr) -> int:
    if expr.op in {"I", "C0", "C1"}:
        return 0
    if expr.op in {"NOT", "ROTL", "SHL", "SHR"}:
        return 1 + expr_depth(expr.args[0])
    return 1 + max(expr_depth(arg) for arg in expr.args)


def _sort_args(args: tuple[ByteExpr, ...]) -> tuple[ByteExpr, ...]:
    return tuple(sorted(args, key=expr_display))


def _is_const(expr: ByteExpr, name: str) -> bool:
    return expr.op == name


def _is_not_of(expr: ByteExpr, other: ByteExpr) -> bool:
    return expr.op == "NOT" and expr.args[0] == other


def simplify_byte(expr: ByteExpr) -> ByteExpr:
    if expr.op in {"I", "C0", "C1"}:
        return expr

    if expr.op == "NOT":
        child = simplify_byte(expr.args[0])
        if child.op == "NOT":
            return child.args[0]
        if _is_const(child, "C0"):
            return ByteExpr(op="C1")
        if _is_const(child, "C1"):
            return ByteExpr(op="C0")
        return ByteExpr(op="NOT", args=(child,))

    if expr.op in {"ROTL", "SHL", "SHR"}:
        child = simplify_byte(expr.args[0])
        k = int(expr.k or 0)
        if expr.op == "ROTL":
            k %= 8
            if k == 0:
                return child
            if child.op in {"C0", "C1"}:
                return child
            if child.op == "ROTL":
                return simplify_byte(
                    ByteExpr(
                        op="ROTL", args=(child.args[0],), k=(int(child.k or 0) + k) % 8
                    )
                )
            return ByteExpr(op="ROTL", args=(child,), k=k)
        if k <= 0:
            return child
        if child.op in {"C0", "C1"}:
            return child
        if child.op == expr.op:
            combined = min(8, int(child.k or 0) + k)
            if combined >= 8:
                return ByteExpr(op="C0")
            return simplify_byte(
                ByteExpr(op=expr.op, args=(child.args[0],), k=combined)
            )
        if k >= 8:
            return ByteExpr(op="C0")
        return ByteExpr(op=expr.op, args=(child,), k=k)

    if expr.op in COMMUTATIVE:
        args = tuple(simplify_byte(arg) for arg in expr.args)
        args = _sort_args(args)
    else:
        args = tuple(simplify_byte(arg) for arg in expr.args)

    if expr.op == "AND":
        a, b = args
        if a == b:
            return a
        if _is_const(a, "C0") or _is_const(b, "C0"):
            return ByteExpr(op="C0")
        if _is_const(a, "C1"):
            return b
        if _is_const(b, "C1"):
            return a
        if _is_not_of(a, b) or _is_not_of(b, a):
            return ByteExpr(op="C0")
        return ByteExpr(op="AND", args=(a, b))

    if expr.op == "OR":
        a, b = args
        if a == b:
            return a
        if _is_const(a, "C1") or _is_const(b, "C1"):
            return ByteExpr(op="C1")
        if _is_const(a, "C0"):
            return b
        if _is_const(b, "C0"):
            return a
        if _is_not_of(a, b) or _is_not_of(b, a):
            return ByteExpr(op="C1")
        return ByteExpr(op="OR", args=(a, b))

    if expr.op == "XOR":
        a, b = args
        if a == b:
            return ByteExpr(op="C0")
        if _is_const(a, "C0"):
            return b
        if _is_const(b, "C0"):
            return a
        if _is_const(a, "C1"):
            return simplify_byte(ByteExpr(op="NOT", args=(b,)))
        if _is_const(b, "C1"):
            return simplify_byte(ByteExpr(op="NOT", args=(a,)))
        if _is_not_of(a, b) or _is_not_of(b, a):
            return ByteExpr(op="C1")
        return ByteExpr(op="XOR", args=(a, b))

    if expr.op == "CH":
        cond, on_true, on_false = args
        if on_true == on_false:
            return on_true
        if _is_const(cond, "C1"):
            return on_true
        if _is_const(cond, "C0"):
            return on_false
        if _is_const(on_true, "C1") and _is_const(on_false, "C0"):
            return cond
        if _is_const(on_true, "C0") and _is_const(on_false, "C1"):
            return simplify_byte(ByteExpr(op="NOT", args=(cond,)))
        return ByteExpr(op="CH", args=(cond, on_true, on_false))

    if expr.op == "MAJ":
        a, b, c = args
        if a == b or a == c:
            return a
        if b == c:
            return b
        if _is_const(a, "C1") and _is_const(b, "C0"):
            return c
        if _is_const(a, "C0") and _is_const(b, "C1"):
            return c
        if _is_const(a, "C1") and _is_const(c, "C0"):
            return b
        if _is_const(a, "C0") and _is_const(c, "C1"):
            return b
        if _is_const(b, "C1") and _is_const(c, "C0"):
            return a
        if _is_const(b, "C0") and _is_const(c, "C1"):
            return a
        return ByteExpr(op="MAJ", args=(a, b, c))

    raise ValueError(f"Unsupported op: {expr.op}")
