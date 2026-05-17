"""Expression parsing and lowering for flat operator expressions.

Copied from procedural_reasoner/expressions.py and adapted for standalone use.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

EXPRESSION_PATTERN = re.compile(r"^([A-Z0-9_]+)\((.*)\)$")
SUPPORTED_BASE_OPERATORS = {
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
SHIFT_OPERATORS = {"SHL", "SHR", "ROTL", "ROTR"}
DEFINITION_ALIASES = {"CH": "CHOICE"}


@dataclass(frozen=True)
class ParsedExpression:
    operator: str
    arguments: tuple[str, ...]
    amount: str | None = None

    @property
    def base_operator(self) -> str:
        return self.operator.split("_", 1)[0]


@dataclass(frozen=True)
class LoweredExpression:
    operator: str
    arguments: tuple[str, ...]
    runtime_op: str
    runtime_k: str | None = None


def parse_expression(expr: str) -> ParsedExpression:
    match = EXPRESSION_PATTERN.match(expr.strip())
    if not match:
        raise ValueError(f"Invalid expression format: {expr}")

    operator = match.group(1).upper()
    args = tuple(arg.strip() for arg in match.group(2).split(",") if arg.strip())
    if not args:
        raise ValueError(f"Expression must include arguments: {expr}")

    if operator.count("_") > 1:
        raise ValueError(f"Invalid operator format: {operator}")

    base_operator, _, amount = operator.partition("_")
    if base_operator not in SUPPORTED_BASE_OPERATORS:
        raise ValueError(f"Unsupported operator: {base_operator}")

    if len(args) != OPERATOR_ARITY[base_operator]:
        raise ValueError(
            f"Operator {base_operator} expects {OPERATOR_ARITY[base_operator]} args"
        )

    if base_operator in SHIFT_OPERATORS:
        if not amount or not amount.isdigit() or not 0 <= int(amount) <= 7:
            raise ValueError(f"Invalid shift/rotation amount in {operator}")
    elif amount:
        raise ValueError(f"Operator {base_operator} does not accept a suffix")

    return ParsedExpression(operator=operator, arguments=args, amount=amount or None)


def lower_expression(expr: str) -> LoweredExpression:
    parsed = parse_expression(expr)
    base_operator = parsed.base_operator

    if base_operator in {"CH", "CHOICE"}:
        return LoweredExpression(
            operator=parsed.operator,
            arguments=parsed.arguments,
            runtime_op="ch",
        )

    if base_operator == "ROTR":
        runtime_k = str((8 - int(parsed.amount or "0")) % 8)
        return LoweredExpression(
            operator=parsed.operator,
            arguments=parsed.arguments,
            runtime_op="rotl",
            runtime_k=runtime_k,
        )

    runtime_k = parsed.amount if base_operator in SHIFT_OPERATORS else None
    return LoweredExpression(
        operator=parsed.operator,
        arguments=parsed.arguments,
        runtime_op=base_operator.lower(),
        runtime_k=runtime_k,
    )


def is_supported_expression(expr: str) -> bool:
    try:
        parse_expression(expr)
    except ValueError:
        return False
    return True


def get_definition_key(expr: str) -> str | None:
    match = re.match(r"^([A-Z0-9_]+)", expr.strip())
    if not match:
        return None

    operator = match.group(1).upper()
    base_operator = operator.split("_", 1)[0]
    if base_operator not in SUPPORTED_BASE_OPERATORS:
        return None

    if base_operator in DEFINITION_ALIASES:
        return DEFINITION_ALIASES[base_operator]
    return operator
