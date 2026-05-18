"""Expression parsing, normalization, and lowering for flat expressions."""

from __future__ import annotations

import re
from dataclasses import dataclass

COMMUTATIVE_OPERATORS = frozenset({"XOR", "AND", "OR", "MAJ"})
CHOICE_OPERATORS = frozenset({"CHOICE", "CH"})
SUPPORTED_BASE_OPERATORS = frozenset(
    {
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
)
SHIFT_OPERATORS = frozenset({"SHL", "SHR", "ROTL", "ROTR"})
UNARY_OPERATORS = frozenset({"NOT", "SHL", "SHR", "ROTL", "ROTR"})
OPERATOR_ARITY = {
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
EXPRESSION_PATTERN = re.compile(r"^([A-Z0-9_]+)\((.*)\)$")
COMPACT_OPERATOR_RE = re.compile(r"^([A-Z]+?)(?:_(\d+)|(\d+))?$")


@dataclass(frozen=True)
class ParsedOperator:
    operator: str
    base_operator: str
    amount: int | None
    negated: bool = False


@dataclass(frozen=True)
class ParsedExpression:
    operator: str
    arguments: tuple[str, ...]
    base_operator: str
    amount: int | None = None
    negated: bool = False


@dataclass(frozen=True)
class LoweredExpression:
    operator: str
    arguments: tuple[str, ...]
    runtime_steps: tuple[tuple[str, int | None], ...]


def _split_args(text: str) -> tuple[str, ...]:
    args: list[str] = []
    depth = 0
    start = 0
    for idx, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            args.append(text[start:idx].strip())
            start = idx + 1
    tail = text[start:].strip()
    if tail:
        args.append(tail)
    return tuple(args)


def parse_operator_token(operator: str) -> ParsedOperator:
    token = operator.strip().upper()
    negated = False
    if token.startswith("NOT_"):
        negated = True
        token = token[4:]

    match = COMPACT_OPERATOR_RE.match(token)
    if not match:
        raise ValueError(f"Invalid operator format: {operator}")

    base_operator = match.group(1)
    amount_str = match.group(2) or match.group(3)
    amount = int(amount_str) if amount_str is not None else None
    if base_operator not in SUPPORTED_BASE_OPERATORS:
        raise ValueError(f"Unsupported operator: {base_operator}")
    if base_operator in CHOICE_OPERATORS:
        base_operator = "CHOICE"
    if base_operator in SHIFT_OPERATORS:
        if amount is None or not 0 <= amount <= 7:
            raise ValueError(f"Invalid shift/rotation amount in {operator}")
        if base_operator == "ROTR":
            base_operator = "ROTL"
            amount = (8 - amount) % 8
    elif amount is not None:
        raise ValueError(f"Operator {base_operator} does not accept a suffix")

    if negated and base_operator not in SHIFT_OPERATORS:
        raise ValueError(
            f"Fused negation is only allowed for unary shifts/rotations: {operator}"
        )

    normalized = _render_operator(base_operator, amount, negated)
    return ParsedOperator(
        operator=normalized,
        base_operator=base_operator,
        amount=amount,
        negated=negated,
    )


def _render_operator(base_operator: str, amount: int | None, negated: bool) -> str:
    operator = f"{base_operator}_{amount}" if amount is not None else base_operator
    return f"NOT_{operator}" if negated else operator


def parse_expression(expr: str) -> ParsedExpression:
    match = EXPRESSION_PATTERN.match(expr.strip())
    if not match:
        raise ValueError(f"Invalid expression format: {expr}")
    parsed_operator = parse_operator_token(match.group(1))
    arguments = _split_args(match.group(2))
    if len(arguments) != OPERATOR_ARITY[parsed_operator.base_operator]:
        raise ValueError(
            f"Operator {parsed_operator.base_operator} expects "
            f"{OPERATOR_ARITY[parsed_operator.base_operator]} args"
        )
    return ParsedExpression(
        operator=parsed_operator.operator,
        arguments=arguments,
        base_operator=parsed_operator.base_operator,
        amount=parsed_operator.amount,
        negated=parsed_operator.negated,
    )


def normalize_expression(expr: str) -> str:
    parsed = parse_expression(expr)
    normalized_args = [
        normalize_expression(arg) if "(" in arg else arg.strip()
        for arg in parsed.arguments
    ]
    if parsed.base_operator in COMMUTATIVE_OPERATORS:
        normalized_args = sorted(normalized_args)
    return f"{parsed.operator}({','.join(normalized_args)})"


def lower_expression(expr: str) -> LoweredExpression:
    parsed = parse_expression(expr)
    if any("(" in arg for arg in parsed.arguments):
        raise ValueError("Flat-expression lowering only supports identifier arguments")
    runtime_steps: list[tuple[str, int | None]] = [
        (parsed.base_operator, parsed.amount)
    ]
    if parsed.negated:
        runtime_steps.append(("NOT", None))
    return LoweredExpression(
        operator=parsed.operator,
        arguments=parsed.arguments,
        runtime_steps=tuple(runtime_steps),
    )


def is_supported_expression(expr: str) -> bool:
    try:
        parse_expression(expr)
    except ValueError:
        return False
    return True


def get_definition_key(expr: str) -> str | None:
    try:
        return parse_expression(expr).operator
    except ValueError:
        return None
