"""Formula parsing, normalization, and private replay."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reasoners.bit_manipulation.bit_ops import (
    bit_and,
    bit_choice,
    bit_maj,
    bit_not,
    bit_or,
    bit_rotl,
    bit_shl,
    bit_shr,
    bit_xor,
)
from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail
from reasoners.bit_manipulation.input import BitInvestigationProblem


@dataclass(frozen=True)
class FormulaNode:
    operator: str | None
    args: tuple[FormulaNode, ...] = ()
    shift_amount: int | None = None


@dataclass(frozen=True)
class FormulaReplay:
    root: FormulaNode
    support_outputs: tuple[str, ...]
    target_output: str


_UNARY_RE = re.compile(r"^(NOT|SHL|SHR|ROTL|ROTR)(?:_?(\d+))?$")
_CONSTANT_RE = re.compile(r"^[01]+$")
_COMMUTATIVE_OPS = {"XOR", "AND", "OR", "MAJ"}


def parse_formula(formula: str) -> FormulaNode:
    if not isinstance(formula, str) or not formula.strip():
        _formula_fail("formula_parse_error", "Formula must be a non-empty string.")
    node = _parse_expr(formula.strip())
    if node.operator == "IN":
        _formula_fail("unsupported_formula_shape", "Bare IN root is unsupported.")
    _validate_v1_formula_shape(node)
    return node


def public_formula(node: FormulaNode) -> str:
    if node.operator == "IN":
        return "IN"
    if node.operator == "NOT" and len(node.args) == 1:
        child = node.args[0]
        if child.operator in {"SHL", "SHR", "ROTL"}:
            return f"NOT_{child.operator}_{child.shift_amount}({public_formula(child.args[0])})"
    if node.operator == "NOT":
        return f"NOT({public_formula(node.args[0])})"
    if node.operator in {"SHL", "SHR", "ROTL"}:
        return f"{node.operator}_{node.shift_amount}({public_formula(node.args[0])})"
    if node.operator in {"XOR", "AND", "OR", "MAJ", "CHOICE"}:
        return f"{node.operator}({','.join(public_formula(arg) for arg in node.args)})"
    _formula_fail(
        "unsupported_operator", f"Unsupported formula operator: {node.operator}"
    )


def canonical_key(node: FormulaNode) -> tuple[object, ...]:
    if node.operator == "IN":
        return ("IN",)
    arg_keys = tuple(canonical_key(arg) for arg in node.args)
    if node.operator in _COMMUTATIVE_OPS:
        arg_keys = tuple(sorted(arg_keys))
    return (node.operator, node.shift_amount, arg_keys)


def evaluate_formula(node: FormulaNode, input_value: str) -> str:
    if node.operator == "IN":
        return input_value
    values = tuple(evaluate_formula(arg, input_value) for arg in node.args)
    try:
        if node.operator == "NOT":
            return bit_not(values[0])
        if node.operator == "SHL":
            return bit_shl(values[0], _require_amount(node))
        if node.operator == "SHR":
            return bit_shr(values[0], _require_amount(node))
        if node.operator == "ROTL":
            return bit_rotl(values[0], _require_amount(node))
        if node.operator == "AND":
            return bit_and(values[0], values[1])
        if node.operator == "OR":
            return bit_or(values[0], values[1])
        if node.operator == "XOR":
            return bit_xor(values[0], values[1])
        if node.operator == "MAJ":
            return bit_maj(values[0], values[1], values[2])
        if node.operator == "CHOICE":
            return bit_choice(values[0], values[1], values[2])
    except (IndexError, ValueError) as exc:
        _formula_fail("unsupported_formula_shape", str(exc))
    _formula_fail(
        "unsupported_operator", f"Unsupported formula operator: {node.operator}"
    )


def replay_formula(problem: BitInvestigationProblem) -> FormulaReplay:
    root = parse_formula(problem.chosen_formula)
    support_outputs = tuple(
        evaluate_formula(root, example.input_value) for example in problem.examples
    )
    mismatches = tuple(
        example.row_id
        for example, observed in zip(problem.examples, support_outputs)
        if observed != example.output_value
    )
    if mismatches:
        raise BitReasonerHardFail(
            BitReasonerFailure(
                problem_id=problem.id,
                code="formula_replay_mismatch",
                stage="formula_replay",
                message="Formula replay did not match support-row outputs.",
                details={"mismatched_rows": mismatches},
            )
        )
    return FormulaReplay(
        root=root,
        support_outputs=support_outputs,
        target_output=evaluate_formula(root, problem.target_input),
    )


def _parse_expr(expr: str) -> FormulaNode:
    expr = expr.strip()
    if expr == "IN":
        return FormulaNode(operator="IN")
    if _CONSTANT_RE.fullmatch(expr):
        _formula_fail("unsupported_formula_shape", "Formula constants are unsupported.")

    infix = _split_top_level_infix_xor(expr)
    if infix is not None:
        left, right = infix
        return FormulaNode(operator="XOR", args=(_parse_expr(left), _parse_expr(right)))

    open_index = expr.find("(")
    if open_index <= 0 or not expr.endswith(")"):
        _formula_fail(
            "formula_parse_error", f"Could not parse formula expression: {expr}"
        )
    if not _has_wrapping_call_parentheses(expr, open_index):
        _formula_fail(
            "formula_parse_error", f"Could not parse formula expression: {expr}"
        )

    raw_operator = expr[:open_index].strip()
    arg_text = expr[open_index + 1 : -1]
    args = tuple(_parse_expr(arg) for arg in _split_top_level_args(arg_text))
    operator, amount = _normalize_operator(raw_operator)
    _validate_arity(operator, args)
    return FormulaNode(operator=operator, args=args, shift_amount=amount)


def _normalize_operator(raw_operator: str) -> tuple[str, int | None]:
    operator = raw_operator.strip().upper()
    if operator == "CH":
        return "CHOICE", None
    if operator in {"XOR", "AND", "OR", "MAJ", "CHOICE"}:
        return operator, None
    match = _UNARY_RE.fullmatch(operator)
    if match is None:
        _formula_fail(
            "unsupported_operator", f"Unsupported formula operator: {raw_operator}"
        )
    base, amount_text = match.groups()
    if base == "NOT":
        if amount_text is not None:
            _formula_fail("formula_parse_error", "NOT does not accept a shift suffix.")
        return "NOT", None
    if amount_text is None:
        _formula_fail("formula_parse_error", f"{base} requires a shift/rotate suffix.")
    amount = int(amount_text)
    if not 0 <= amount <= 7:
        _formula_fail(
            "unsupported_formula_shape", "Shift/rotate amount must be in 0..7."
        )
    if base == "ROTR":
        return "ROTL", (8 - amount) % 8
    return base, amount


def _validate_arity(operator: str, args: tuple[FormulaNode, ...]) -> None:
    expected = {
        "NOT": 1,
        "SHL": 1,
        "SHR": 1,
        "ROTL": 1,
        "XOR": 2,
        "AND": 2,
        "OR": 2,
        "MAJ": 3,
        "CHOICE": 3,
    }[operator]
    if len(args) != expected:
        _formula_fail(
            "formula_parse_error",
            f"{operator} expects {expected} argument(s), got {len(args)}.",
        )


def _validate_v1_formula_shape(node: FormulaNode) -> None:
    if node.operator == "IN":
        return
    if node.operator in {"SHL", "SHR", "ROTL"}:
        if node.args[0].operator != "IN":
            _formula_fail(
                "unsupported_formula_shape",
                f"{node.operator} is only supported as a transform of IN.",
            )
        return
    if node.operator == "NOT":
        child = node.args[0]
        if child.operator == "IN":
            return
        if child.operator in {"SHL", "SHR", "ROTL"} and child.args[0].operator == "IN":
            return
        _formula_fail(
            "unsupported_formula_shape",
            "NOT is only supported over IN or a shift/rotate transform of IN.",
        )
    if node.operator in {"XOR", "AND", "OR", "MAJ", "CHOICE"}:
        for arg in node.args:
            _validate_v1_formula_shape(arg)
        return


def _split_top_level_args(arg_text: str) -> list[str]:
    args: list[str] = []
    depth = 0
    start = 0
    for index, char in enumerate(arg_text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                _formula_fail("formula_parse_error", "Unbalanced formula parentheses.")
        elif char == "," and depth == 0:
            args.append(arg_text[start:index].strip())
            start = index + 1
    if depth != 0:
        _formula_fail("formula_parse_error", "Unbalanced formula parentheses.")
    tail = arg_text[start:].strip()
    if not tail:
        _formula_fail("formula_parse_error", "Formula argument is missing.")
    args.append(tail)
    return args


def _split_top_level_infix_xor(expr: str) -> tuple[str, str] | None:
    depth = 0
    marker = " XOR "
    index = 0
    while index < len(expr):
        char = expr[index]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                _formula_fail("formula_parse_error", "Unbalanced formula parentheses.")
        elif depth == 0 and expr.startswith(marker, index):
            return expr[:index].strip(), expr[index + len(marker) :].strip()
        index += 1
    if depth != 0:
        _formula_fail("formula_parse_error", "Unbalanced formula parentheses.")
    return None


def _has_wrapping_call_parentheses(expr: str, open_index: int) -> bool:
    depth = 0
    for index, char in enumerate(expr[open_index:], start=open_index):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index == len(expr) - 1
    return False


def _require_amount(node: FormulaNode) -> int:
    if node.shift_amount is None:
        _formula_fail(
            "unsupported_formula_shape", f"{node.operator} requires an amount."
        )
    return node.shift_amount


def _formula_fail(code: str, message: str) -> None:
    raise BitReasonerHardFail(
        BitReasonerFailure(
            problem_id=None,
            code=code,  # type: ignore[arg-type]
            stage="formula_parse",
            message=message,
            details={},
        )
    )
