"""Recursive-descent parser for bit-manipulation formulas.

Handles:
- Compact syntax: SHL1(IN), ROTL6(IN)
- Canonical syntax: SHL_1(IN), ROTL_6(IN)
- Nested: OR(SHR3(IN),XOR(ROTL1(IN),NOT(SHL3(IN))))
- Top-level infix XOR: expr1 XOR expr2
- Rejects: REV, ZERO, ONES
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Union

# ---------------------------------------------------------------------------
# AST node
# ---------------------------------------------------------------------------

FormulaArg = Union["FormulaNode", str]


@dataclass(frozen=True)
class FormulaNode:
    """A node in the formula AST.

    ``operator`` is the base operator name (e.g. ``SHL``, ``NOT``, ``XOR``).
    ``arguments`` is a tuple of child nodes or literal names like ``"IN"``.
    ``amount`` is the shift/rotate amount (only for SHL/SHR/ROTL/ROTR).
    """

    operator: str
    arguments: tuple[FormulaArg, ...]
    amount: int | None


# ---------------------------------------------------------------------------
# Operator metadata
# ---------------------------------------------------------------------------

SUPPORTED_OPERATORS: set[str] = {
    "NOT",
    "SHL",
    "SHR",
    "ROTL",
    "ROTR",
    "AND",
    "OR",
    "XOR",
    "MAJ",
    "CH",
    "CHOICE",
}

BANNED_OPERATORS: set[str] = {"REV", "ZERO", "ONES"}

SHIFT_OPERATORS: set[str] = {"SHL", "SHR", "ROTL", "ROTR"}

OPERATOR_ARITY: dict[str, int] = {
    "NOT": 1,
    "SHL": 1,
    "SHR": 1,
    "ROTL": 1,
    "ROTR": 1,
    "AND": 2,
    "OR": 2,
    "XOR": 2,
    "MAJ": 3,
    "CH": 3,
    "CHOICE": 3,
}

# Pattern to split a compact operator name: SHL1 → (SHL, 1), NOT → (NOT, None)
_OP_RE = re.compile(r"^([A-Z]+)(\d+)?$")


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def _split_operator(name: str) -> tuple[str, int | None]:
    """Split e.g. ``SHL1`` into (``SHL``, 1) or ``NOT`` into (``NOT``, None)."""
    # Also handle canonical form SHL_1
    if "_" in name:
        parts = name.split("_", 1)
        base = parts[0]
        try:
            amount = int(parts[1])
        except ValueError as exc:
            raise ValueError(f"Invalid operator suffix in '{name}'") from exc
    else:
        m = _OP_RE.match(name)
        if not m:
            raise ValueError(f"Invalid operator name: '{name}'")
        base = m.group(1)
        amount = int(m.group(2)) if m.group(2) is not None else None

    if base in BANNED_OPERATORS:
        raise ValueError(f"Banned/unsupported operator: {base}")
    if base not in SUPPORTED_OPERATORS:
        raise ValueError(f"Unsupported operator: {base}")

    if base in SHIFT_OPERATORS:
        if amount is None:
            raise ValueError(f"Shift/rotate operator {base} requires an amount")
        if not 0 <= amount <= 7:
            raise ValueError(
                f"Shift/rotate amount must be 0-7, got {amount} in '{name}'"
            )
    else:
        if amount is not None:
            raise ValueError(f"Operator {base} does not accept a numeric suffix")

    return base, amount


def _find_matching_close(text: str, start: int) -> int:
    """Find the index of the closing paren matching the open paren at ``start``."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    raise ValueError(f"Unmatched parenthesis at position {start} in '{text}'")


def _split_args(text: str) -> list[str]:
    """Split a comma-separated argument list respecting parenthesis nesting."""
    args: list[str] = []
    depth = 0
    start = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            args.append(text[start:i].strip())
            start = i + 1
    tail = text[start:].strip()
    if tail:
        args.append(tail)
    return args


def _parse_atom(text: str) -> FormulaArg:
    """Parse a single formula expression (not containing top-level infix XOR)."""
    text = text.strip()
    if not text:
        raise ValueError("Empty formula expression")

    # Check for function call: NAME(...)
    paren_idx = text.find("(")
    if paren_idx == -1:
        # Bare identifier like "IN"
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_ ]*$", text):
            raise ValueError(f"Invalid identifier: '{text}'")
        return text

    # Must end with closing paren
    if text[-1] != ")":
        raise ValueError(f"Malformed expression: '{text}'")

    op_name = text[:paren_idx]
    inner = text[paren_idx + 1 : -1]

    base, amount = _split_operator(op_name)

    # Parse arguments
    arg_strs = _split_args(inner)
    expected_arity = OPERATOR_ARITY[base]
    if len(arg_strs) != expected_arity:
        raise ValueError(
            f"Operator {base} expects {expected_arity} argument(s), got {len(arg_strs)}"
        )

    args = tuple(_parse_atom(a) for a in arg_strs)
    return FormulaNode(operator=base, arguments=args, amount=amount)


def parse_formula(text: str) -> FormulaNode:
    """Parse a formula string into a FormulaNode AST.

    Supports compact (``SHL1(IN)``), canonical (``SHL_1(IN)``),
    nested expressions, and top-level infix `` XOR ``.

    Raises ``ValueError`` on invalid input.
    """
    text = text.strip()
    if not text:
        raise ValueError("Empty formula string")

    # Handle top-level infix XOR: split at " XOR " that is at depth 0
    depth = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif depth == 0 and text[i : i + 5] == " XOR " and i > 0 and i + 5 < len(text):
            left = _parse_atom(text[:i])
            right = _parse_atom(text[i + 5 :])
            return FormulaNode(
                operator="XOR",
                arguments=(left, right),
                amount=None,
            )

    result = _parse_atom(text)
    if isinstance(result, str):
        raise ValueError(f"Expected a formula, got bare identifier: '{result}'")
    return result


# ---------------------------------------------------------------------------
# Canonicalization
# ---------------------------------------------------------------------------


def canonicalize(node: FormulaNode) -> str:
    """Render a FormulaNode as a deterministic canonical string.

    Shift/rotate operators always use underscore form: ``SHL_1(IN)``.
    """
    if node.amount is not None:
        op_str = f"{node.operator}_{node.amount}"
    else:
        op_str = node.operator

    rendered_args = []
    for arg in node.arguments:
        if isinstance(arg, FormulaNode):
            rendered_args.append(canonicalize(arg))
        else:
            rendered_args.append(str(arg))

    return f"{op_str}({','.join(rendered_args)})"


# ---------------------------------------------------------------------------
# Traversal
# ---------------------------------------------------------------------------


def iter_nodes(node: FormulaNode) -> list[FormulaArg]:
    """Post-order traversal of all nodes and leaf identifiers."""
    result: list[FormulaArg] = []
    for arg in node.arguments:
        if isinstance(arg, FormulaNode):
            result.extend(iter_nodes(arg))
        else:
            result.append(arg)
    result.append(node)
    return result
