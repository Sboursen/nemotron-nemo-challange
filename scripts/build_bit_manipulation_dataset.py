from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROBLEMS_DIR = REPO_ROOT / "problems"
DEFAULT_SOLVER_LOG_JSONL = (
    REPO_ROOT
    / "logs"
    / "bit_manipulation_procedural_next_v7_compare"
    / "20260429-132559-400688-no_v6_rerun"
    / "raw"
    / "per_problem.jsonl"
)
DEFAULT_OUTPUT_JSONL = REPO_ROOT / "reasoning" / "bit_manipulation" / "problems.jsonl"
EXPECTED_ROW_COUNT = 1602
SHIFT_RE = re.compile(r"^(SHL|SHR|ROTL)_?([0-7])$")
TOKEN_RE = re.compile(r"\s+|[A-Z_][A-Z0-9_]*|[(),]")
CONSTANT_TOKENS = {"ZERO", "ONES"}

PARAMETERIZED_PREFIX_ORDER = {"SHL": 1, "SHR": 2, "ROTL": 3}
FIXED_OPERATOR_ORDER = {
    "REV": (0, 0),
    "NOT": (4, 0),
    "AND": (5, 0),
    "OR": (6, 0),
    "XOR": (7, 0),
    "MAJ": (8, 0),
    "CHOICE": (9, 0),
}


@dataclass(frozen=True)
class FormulaNode:
    op: str | None
    args: tuple["FormulaNode", ...] = ()


@dataclass(frozen=True)
class ExecutionStep:
    label: str
    expression: str


class FormulaParser:
    def __init__(self, formula: str):
        self.formula = sanitize_formula(formula)
        self.tokens = tokenize_formula(self.formula)
        self.index = 0

    def parse(self) -> FormulaNode:
        node = self._parse_expression()
        if self._peek() is not None:
            raise ValueError(
                f"Unexpected trailing token {self._peek()!r} in formula {self.formula!r}"
            )
        return node

    def _parse_expression(self) -> FormulaNode:
        node = self._parse_primary()
        while self._peek() == "XOR" and self._peek(1) != "(":
            self._consume("XOR")
            node = FormulaNode("XOR", (node, self._parse_primary()))
        return node

    def _parse_primary(self) -> FormulaNode:
        token = self._peek()
        if token is None:
            raise ValueError(f"Unexpected end of formula {self.formula!r}")

        if token == "IN":
            self._consume("IN")
            return FormulaNode(None)

        if token in CONSTANT_TOKENS:
            return FormulaNode(self._consume())

        if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", token):
            raise ValueError(f"Unexpected token {token!r} in formula {self.formula!r}")

        op = normalize_operator_name(self._consume())
        self._consume("(")
        args: list[FormulaNode] = []
        if self._peek() != ")":
            while True:
                args.append(self._parse_expression())
                if self._peek() == ",":
                    self._consume(",")
                    continue
                break
        self._consume(")")
        return validate_node(FormulaNode(op, tuple(args)))

    def _peek(self, offset: int = 0) -> str | None:
        position = self.index + offset
        if position >= len(self.tokens):
            return None
        return self.tokens[position]

    def _consume(self, expected: str | None = None) -> str:
        token = self._peek()
        if token is None:
            raise ValueError(f"Unexpected end of formula {self.formula!r}")
        if expected is not None and token != expected:
            raise ValueError(
                f"Expected {expected!r}, found {token!r} in formula {self.formula!r}"
            )
        self.index += 1
        return token


def tokenize_formula(formula: str) -> list[str]:
    tokens: list[str] = []
    position = 0
    for match in TOKEN_RE.finditer(formula):
        if match.start() != position:
            raise ValueError(
                f"Unexpected token near {formula[position:]!r} in formula {formula!r}"
            )
        token = match.group(0)
        if not token.isspace():
            tokens.append(token)
        position = match.end()
    if position != len(formula):
        raise ValueError(
            f"Unexpected token near {formula[position:]!r} in formula {formula!r}"
        )
    return tokens


def sanitize_formula(formula: str) -> str:
    for constant_token in CONSTANT_TOKENS:
        if (
            formula.endswith("(IN)")
            and constant_token in formula
            and "IN" not in formula[:-4]
        ):
            return formula[:-4]
    return formula


def normalize_operator_name(name: str) -> str:
    uppercase = name.upper()
    shift_match = SHIFT_RE.fullmatch(uppercase)
    if shift_match:
        prefix, amount = shift_match.groups()
        return f"{prefix}_{amount}"

    if uppercase in CONSTANT_TOKENS:
        return uppercase

    if uppercase in FIXED_OPERATOR_ORDER:
        return uppercase

    raise ValueError(f"Unsupported operator {name!r}")


def validate_node(node: FormulaNode) -> FormulaNode:
    if node.op is None:
        if node.args:
            raise ValueError("IN cannot take arguments")
        return node

    if node.op in CONSTANT_TOKENS:
        if node.args:
            raise ValueError(f"{node.op} cannot take arguments")
        return node

    arity = len(node.args)
    if SHIFT_RE.fullmatch(node.op) or node.op in {"REV", "NOT"}:
        if arity != 1:
            raise ValueError(f"{node.op} expects 1 argument, found {arity}")
        return node

    expected_arity = {"AND": 2, "OR": 2, "XOR": 2, "MAJ": 3, "CHOICE": 3}.get(node.op)
    if expected_arity is None:
        raise ValueError(f"Unsupported operator {node.op!r}")
    if arity != expected_arity:
        raise ValueError(f"{node.op} expects {expected_arity} arguments, found {arity}")
    return node


def parse_formula(formula: str) -> FormulaNode:
    return FormulaParser(formula).parse()


def serialize_formula(node: FormulaNode) -> str:
    if node.op is None:
        return "IN"
    if node.op in CONSTANT_TOKENS:
        return node.op
    return f"{node.op}({','.join(serialize_formula(arg) for arg in node.args)})"


def normalize_formula(formula: str) -> str:
    return serialize_formula(parse_formula(formula))


def extract_vocabulary(node: FormulaNode) -> list[str]:
    tokens: set[str] = set()

    def _visit(current: FormulaNode) -> None:
        if current.op is None or current.op in CONSTANT_TOKENS:
            return
        tokens.add(current.op)
        for child in current.args:
            _visit(child)

    _visit(node)
    return sorted(tokens, key=vocabulary_sort_key)


def build_execution_steps(node: FormulaNode) -> list[ExecutionStep]:
    steps: list[ExecutionStep] = []
    labels_by_formula: dict[str, str] = {}

    def _step_label(index: int) -> str:
        value = index + 1
        letters = ""
        while value > 0:
            value, remainder = divmod(value - 1, 26)
            letters = chr(ord("A") + remainder) + letters
        return f"Step {letters}"

    def _render_input(current: FormulaNode) -> str:
        if current.op is None:
            return "IN"
        if current.op in CONSTANT_TOKENS:
            return current.op
        rendered = serialize_formula(current)
        label = labels_by_formula.get(rendered)
        if label is None:
            raise ValueError(f"Missing execution label for subexpression {rendered}")
        return label

    def _visit(current: FormulaNode) -> None:
        if current.op is None or current.op in CONSTANT_TOKENS:
            return

        for child in current.args:
            _visit(child)

        rendered = serialize_formula(current)
        if rendered in labels_by_formula:
            return

        expression = (
            f"{current.op}({','.join(_render_input(child) for child in current.args)})"
        )
        label = _step_label(len(steps))
        labels_by_formula[rendered] = label
        steps.append(ExecutionStep(label=label, expression=expression))

    _visit(node)
    return steps


def vocabulary_sort_key(token: str) -> tuple[int, int]:
    shift_match = SHIFT_RE.fullmatch(token)
    if shift_match:
        prefix, amount = shift_match.groups()
        return (PARAMETERIZED_PREFIX_ORDER[prefix], int(amount))
    return FIXED_OPERATOR_ORDER[token]


def load_problem_rows(problems_dir: Path) -> dict[str, dict[str, object]]:
    rows: dict[str, dict[str, object]] = {}
    for path in sorted(problems_dir.glob("*.jsonl")):
        payload = json.loads(path.read_text().strip())
        if payload.get("category") != "bit_manipulation":
            continue
        problem_id = str(payload["id"])
        if problem_id in rows:
            raise ValueError(f"Duplicate problem id in source problems: {problem_id}")
        rows[problem_id] = payload
    return rows


def load_solver_rows(log_jsonl: Path) -> dict[str, dict[str, object]]:
    rows: dict[str, dict[str, object]] = {}
    for line_number, line in enumerate(log_jsonl.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        payload = json.loads(line)
        problem_id = str(payload["id"])
        if problem_id in rows:
            raise ValueError(
                f"Duplicate problem id in solver log: {problem_id} (line {line_number})"
            )
        rows[problem_id] = payload
    return rows


def build_dataset(
    *,
    problems_dir: Path = DEFAULT_PROBLEMS_DIR,
    solver_log_jsonl: Path = DEFAULT_SOLVER_LOG_JSONL,
    output_jsonl: Path = DEFAULT_OUTPUT_JSONL,
    expected_row_count: int = EXPECTED_ROW_COUNT,
) -> list[dict[str, object]]:
    problem_rows = load_problem_rows(problems_dir)
    solver_rows = load_solver_rows(solver_log_jsonl)

    if len(problem_rows) != expected_row_count:
        raise ValueError(
            f"Expected {expected_row_count} bit-manipulation source problems, found {len(problem_rows)}"
        )
    if len(solver_rows) != expected_row_count:
        raise ValueError(
            f"Expected {expected_row_count} solver rows, found {len(solver_rows)}"
        )

    problem_ids = set(problem_rows)
    solver_ids = set(solver_rows)
    missing_in_solver = sorted(problem_ids - solver_ids)
    missing_in_problems = sorted(solver_ids - problem_ids)
    if missing_in_solver:
        raise ValueError(f"Missing solver rows for ids: {missing_in_solver[:5]}")
    if missing_in_problems:
        raise ValueError(f"Missing problem rows for ids: {missing_in_problems[:5]}")

    rows: list[dict[str, object]] = []
    for problem_id in sorted(problem_rows):
        problem = problem_rows[problem_id]
        solver = solver_rows[problem_id]
        normalized_formula = normalize_formula(str(solver["v7_chosen_formula"]))
        formula_node = parse_formula(normalized_formula)
        steps = build_execution_steps(formula_node)
        rows.append(
            {
                "id": problem_id,
                "examples": problem["examples"],
                "question": problem["question"],
                "gold_answer": problem["answer"],
                "v7_formula": normalized_formula,
                "v7_steps": [
                    {"label": step.label, "expression": step.expression}
                    for step in steps
                ],
                "v7_correct": solver["v7_correct"],
            }
        )

    if len(rows) != expected_row_count:
        raise ValueError(
            f"Expected {expected_row_count} joined rows, found {len(rows)}"
        )

    output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    output_jsonl.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build the bit-manipulation JSONL dataset for the Ollama runtime."
    )
    parser.add_argument("--problems-dir", type=Path, default=DEFAULT_PROBLEMS_DIR)
    parser.add_argument(
        "--solver-log-jsonl", type=Path, default=DEFAULT_SOLVER_LOG_JSONL
    )
    parser.add_argument("--output-jsonl", type=Path, default=DEFAULT_OUTPUT_JSONL)
    parser.add_argument("--expected-row-count", type=int, default=EXPECTED_ROW_COUNT)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    rows = build_dataset(
        problems_dir=args.problems_dir,
        solver_log_jsonl=args.solver_log_jsonl,
        output_jsonl=args.output_jsonl,
        expected_row_count=args.expected_row_count,
    )
    print(f"Wrote {len(rows)} rows to {args.output_jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
