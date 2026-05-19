"""Recursive parser and canonicalizer for nested formulas."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Union

from .expressions import COMMUTATIVE_OPERATORS, OPERATOR_ARITY, parse_operator_token

FormulaArg = Union["FormulaNode", str]


@dataclass(frozen=True)
class FormulaNode:
    operator: str
    arguments: tuple[FormulaArg, ...]
    amount: int | None = None


def _split_args(text: str) -> list[str]:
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
    return args


def _parse_atom(text: str) -> FormulaArg:
    text = text.strip()
    if not text:
        raise ValueError("Empty formula expression")
    paren_idx = text.find("(")
    if paren_idx == -1:
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_ ]*$", text):
            raise ValueError(f"Invalid identifier: '{text}'")
        return text
    if text[-1] != ")":
        raise ValueError(f"Malformed expression: '{text}'")
    parsed_operator = parse_operator_token(text[:paren_idx])
    args = tuple(_parse_atom(arg) for arg in _split_args(text[paren_idx + 1 : -1]))
    expected_arity = OPERATOR_ARITY[parsed_operator.base_operator]
    if len(args) != expected_arity:
        raise ValueError(
            f"Operator {parsed_operator.base_operator} expects {expected_arity} argument(s), got {len(args)}"
        )
    return FormulaNode(
        operator=parsed_operator.base_operator,
        arguments=args,
        amount=parsed_operator.amount,
    )


def parse_formula(text: str) -> FormulaNode:
    text = text.strip()
    if not text:
        raise ValueError("Empty formula string")
    depth = 0
    for idx, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif depth == 0 and text[idx : idx + 5] == " XOR " and idx > 0:
            left = _parse_atom(text[:idx])
            right = _parse_atom(text[idx + 5 :])
            return FormulaNode(operator="XOR", arguments=(left, right))
    result = _parse_atom(text)
    if isinstance(result, str):
        raise ValueError(f"Expected a formula, got bare identifier: '{result}'")
    return result


def canonicalize(node: FormulaNode) -> str:
    rendered_args: list[str] = []
    for arg in node.arguments:
        if isinstance(arg, FormulaNode):
            rendered_args.append(canonicalize(arg))
        else:
            rendered_args.append(str(arg).strip())
    base_operator = node.operator
    if base_operator in COMMUTATIVE_OPERATORS:
        rendered_args = sorted(rendered_args)
    operator = (
        f"{node.operator}_{node.amount}" if node.amount is not None else node.operator
    )
    return f"{operator}({','.join(rendered_args)})"


def iter_nodes(node: FormulaNode) -> list[FormulaArg]:
    result: list[FormulaArg] = []
    for arg in node.arguments:
        if isinstance(arg, FormulaNode):
            result.extend(iter_nodes(arg))
        else:
            result.append(arg)
    result.append(node)
    return result
