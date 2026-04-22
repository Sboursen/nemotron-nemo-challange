from __future__ import annotations

from dataclasses import dataclass

COMMUTATIVE = {"AND", "OR", "XOR"}


@dataclass(frozen=True)
class BitExpr:
    op: str
    args: tuple["BitExpr", ...] = ()
    atom: str = ""


def atom(name: str) -> BitExpr:
    return BitExpr(op="ATOM", atom=name)


def is_const(expr: BitExpr, name: str) -> bool:
    return expr.op == "ATOM" and expr.atom == name


def expr_display(expr: BitExpr) -> str:
    if expr.op == "ATOM":
        return expr.atom
    if expr.op == "NOT":
        return f"NOT({expr_display(expr.args[0])})"
    return f"{expr.op}({expr_display(expr.args[0])}, {expr_display(expr.args[1])})"


def expr_sort_key(expr: BitExpr) -> tuple[int, str]:
    return (expr_depth(expr), expr_display(expr))


def expr_depth(expr: BitExpr) -> int:
    if expr.op == "ATOM":
        return 0
    if expr.op == "NOT":
        return 1 + expr_depth(expr.args[0])
    return 1 + max(expr_depth(expr.args[0]), expr_depth(expr.args[1]))


def normalize_commutative(
    op: str, left: BitExpr, right: BitExpr
) -> tuple[BitExpr, BitExpr]:
    if op in COMMUTATIVE and expr_sort_key(left) > expr_sort_key(right):
        return right, left
    return left, right


def is_negation_pair(left: BitExpr, right: BitExpr) -> bool:
    return (left.op == "NOT" and left.args[0] == right) or (
        right.op == "NOT" and right.args[0] == left
    )


def make_not(child: BitExpr) -> BitExpr:
    child = simplify(child)
    if is_const(child, "C0"):
        return atom("C1")
    if is_const(child, "C1"):
        return atom("C0")
    if child.op == "NOT":
        return simplify(child.args[0])
    return BitExpr(op="NOT", args=(child,))


def make_binary(op: str, left: BitExpr, right: BitExpr) -> BitExpr:
    left = simplify(left)
    right = simplify(right)
    left, right = normalize_commutative(op, left, right)

    if op == "AND":
        if is_const(left, "C0") or is_const(right, "C0"):
            return atom("C0")
        if is_const(left, "C1"):
            return right
        if is_const(right, "C1"):
            return left
        if left == right:
            return left
        if is_negation_pair(left, right):
            return atom("C0")
        return BitExpr(op="AND", args=(left, right))

    if op == "OR":
        if is_const(left, "C1") or is_const(right, "C1"):
            return atom("C1")
        if is_const(left, "C0"):
            return right
        if is_const(right, "C0"):
            return left
        if left == right:
            return left
        if is_negation_pair(left, right):
            return atom("C1")
        return BitExpr(op="OR", args=(left, right))

    if op == "XOR":
        if is_const(left, "C0"):
            return right
        if is_const(right, "C0"):
            return left
        if is_const(left, "C1"):
            return make_not(right)
        if is_const(right, "C1"):
            return make_not(left)
        if left == right:
            return atom("C0")
        if is_negation_pair(left, right):
            return atom("C1")
        return BitExpr(op="XOR", args=(left, right))

    raise ValueError(f"Unsupported op: {op}")


def simplify(expr: BitExpr) -> BitExpr:
    if expr.op == "ATOM":
        return expr
    if expr.op == "NOT":
        return make_not(expr.args[0])
    return make_binary(expr.op, expr.args[0], expr.args[1])
