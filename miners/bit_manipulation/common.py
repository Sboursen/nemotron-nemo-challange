from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import string
from typing import Any


@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple["Expr", ...] = ()
    atom: str = ""


@dataclass(frozen=True)
class AnchorBit:
    bit: int
    formula: str
    template: str
    top_op: str
    operands: tuple[str, ...]


@dataclass(frozen=True)
class Candidate:
    role: str
    formula_raw: str
    formula_canonical: str
    template: str
    top_op: str
    operands: tuple[str, ...]
    cost: int
    stage_kind: str


def load_json(path: Path) -> dict[str, Any]:
    with path.open() as f:
        return json.load(f)


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.write("\n")


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for row in rows:
            json.dump(row, f, sort_keys=True)
            f.write("\n")


def load_status_map(path: Path) -> dict[str, str]:
    status_map: dict[str, str] = {}
    with path.open() as f:
        for line in f:
            row = json.loads(line)
            if row.get("category") == "bit_manipulation":
                status_map[str(row["id"])] = str(row["status"])
    return status_map


def parse_expr(text: str) -> Expr:
    text = text.strip()
    if text in {"C0", "C1"} or (text.startswith("I") and text[1:].isdigit()):
        return Expr(op="ATOM", atom=text)
    if text.startswith("NOT(") and text.endswith(")"):
        return Expr(op="NOT", args=(parse_expr(text[4:-1]),))

    open_paren = text.find("(")
    close_paren = text.rfind(")")
    if open_paren == -1 or close_paren == -1:
        raise ValueError(f"Cannot parse expression: {text}")

    op = text[:open_paren]
    inner = text[open_paren + 1 : close_paren]
    depth = 0
    split_idx = -1
    for idx, ch in enumerate(inner):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            split_idx = idx
            break
    if split_idx == -1:
        raise ValueError(f"Cannot parse binary expression: {text}")
    left = inner[:split_idx].strip()
    right = inner[split_idx + 1 :].strip()
    return Expr(op=op, args=(parse_expr(left), parse_expr(right)))


def expr_display(expr: Expr) -> str:
    if expr.op == "ATOM":
        return expr.atom
    if expr.op == "NOT":
        return f"NOT({expr_display(expr.args[0])})"
    return f"{expr.op}({expr_display(expr.args[0])}, {expr_display(expr.args[1])})"


def formula_template(expr: Expr) -> str:
    mapping: dict[str, str] = {}
    symbols = list(string.ascii_uppercase)

    def assign(atom: str) -> str:
        if atom in mapping:
            return mapping[atom]
        idx = len(mapping)
        mapping[atom] = symbols[idx] if idx < len(symbols) else f"X{idx}"
        return mapping[atom]

    def walk(node: Expr) -> str:
        if node.op == "ATOM":
            if node.atom in {"C0", "C1"}:
                return node.atom
            return assign(node.atom)
        if node.op == "NOT":
            return f"NOT({walk(node.args[0])})"
        return f"{node.op}({walk(node.args[0])}, {walk(node.args[1])})"

    return walk(expr)


def formula_top_op(expr: Expr) -> str:
    return "ATOM" if expr.op == "ATOM" else expr.op


def formula_operands(expr: Expr) -> tuple[str, ...]:
    seen: set[str] = set()

    def walk(node: Expr) -> None:
        if node.op == "ATOM":
            if node.atom.startswith("I") and node.atom[1:].isdigit():
                seen.add(node.atom)
            return
        for child in node.args:
            walk(child)

    walk(expr)
    return tuple(sorted(seen))


def canonicalize_formula(text: str) -> str:
    return expr_display(parse_expr(text))


def make_candidate(role: str, formula: str, cost: int, stage_kind: str) -> Candidate:
    expr = parse_expr(formula)
    return Candidate(
        role=role,
        formula_raw=formula,
        formula_canonical=expr_display(expr),
        template=formula_template(expr),
        top_op=formula_top_op(expr),
        operands=formula_operands(expr),
        cost=cost,
        stage_kind=stage_kind,
    )


def dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        ordered.append(value)
    return ordered


def ambiguity_type(bit_report: dict[str, object]) -> str | None:
    wrong_cost = bit_report.get("observed_wrong_query_cost")
    if wrong_cost is None:
        return None
    correct_cost = bit_report.get("first_correct_cost")
    if wrong_cost == correct_cost:
        return "same_stage"
    if (
        isinstance(wrong_cost, int)
        and isinstance(correct_cost, int)
        and wrong_cost < correct_cost
    ):
        return "earlier_stage"
    return None


def build_anchor_bits(problem_report: dict[str, object]) -> list[AnchorBit]:
    anchors: list[AnchorBit] = []
    for bit_report in problem_report["bits"]:
        status = bit_report.get("status_at_stop")
        formulas = bit_report.get("first_correct_witnesses") or []
        if status != "solved_unambiguous" or not formulas:
            continue
        formula = str(formulas[0])
        expr = parse_expr(formula)
        anchors.append(
            AnchorBit(
                bit=int(bit_report["bit"]),
                formula=formula,
                template=formula_template(expr),
                top_op=formula_top_op(expr),
                operands=formula_operands(expr),
            )
        )
    return anchors


def build_candidates_for_bit(
    bit_report: dict[str, object],
) -> tuple[str | None, list[Candidate], list[Candidate]]:
    kind = ambiguity_type(bit_report)
    if kind is None:
        return None, [], []

    correct_cost = int(bit_report["first_correct_cost"])
    wrong_cost = int(bit_report["observed_wrong_query_cost"])
    observed_costs = bit_report["observed_costs"]
    stop_stage = observed_costs[str(correct_cost)]
    wrong_stage = observed_costs[str(wrong_cost)]

    positives = [
        make_candidate("positive", formula, correct_cost, "winning_stage")
        for formula in dedupe_preserve_order(list(stop_stage["correct_witnesses"]))
    ]
    negatives = [
        make_candidate(
            "negative",
            formula,
            wrong_cost,
            "winning_stage" if wrong_cost == correct_cost else "earlier_stage",
        )
        for formula in dedupe_preserve_order(list(wrong_stage["wrong_query_witnesses"]))
    ]
    return kind, positives, negatives


def anchor_counters(anchors: list[AnchorBit]) -> dict[str, Counter[str]]:
    template_counter: Counter[str] = Counter(anchor.template for anchor in anchors)
    top_op_counter: Counter[str] = Counter(anchor.top_op for anchor in anchors)
    operand_counter: Counter[str] = Counter(
        operand for anchor in anchors for operand in anchor.operands
    )
    return {
        "templates": template_counter,
        "top_ops": top_op_counter,
        "operands": operand_counter,
    }


def compute_anchor_features(
    candidate: Candidate, anchors: list[AnchorBit], bit_index: int
) -> dict[str, object]:
    counters = anchor_counters(anchors)
    candidate_operands = set(candidate.operands)
    shared_operand_bits = 0
    neighbor_operand_overlap = 0
    neighbor_template_match = 0

    for anchor in anchors:
        overlap = candidate_operands & set(anchor.operands)
        if overlap:
            shared_operand_bits += 1
            if abs(anchor.bit - bit_index) == 1:
                neighbor_operand_overlap += 1
        if anchor.template == candidate.template and abs(anchor.bit - bit_index) == 1:
            neighbor_template_match += 1

    return {
        "shared_template_anchor_bits": counters["templates"][candidate.template],
        "shared_top_op_anchor_bits": counters["top_ops"][candidate.top_op],
        "shared_operand_anchor_bits": shared_operand_bits,
        "shared_operand_total_occurrences": sum(
            counters["operands"][operand] for operand in candidate.operands
        ),
        "neighbor_operand_overlap": neighbor_operand_overlap,
        "neighbor_template_match": neighbor_template_match,
        "anchor_count": len(anchors),
        "operand_count": len(candidate.operands),
        "is_atom": int(candidate.top_op == "ATOM"),
        "is_composite": int(candidate.top_op != "ATOM"),
        "is_constant": int(candidate.formula_canonical in {"C0", "C1"}),
        "is_input_atom": int(
            candidate.formula_canonical.startswith("I")
            and candidate.formula_canonical[1:].isdigit()
        ),
    }


def candidate_sort_key(candidate_row: dict[str, object]) -> tuple[object, ...]:
    features = candidate_row["anchor_features"]
    assert isinstance(features, dict)
    ambiguity_type = str(candidate_row["ambiguity_type"])
    template = str(candidate_row["template"])
    top_op = str(candidate_row["top_op"])

    same_stage_template_bonus = {
        "XOR(A, NOT(B))": 8,
        "NOT(XOR(A, B))": 7,
        "OR(A, NOT(B))": 6,
        "AND(A, NOT(B))": 5,
        "AND(A, XOR(B, C))": 3,
        "OR(A, XOR(B, C))": 2,
        "XOR(A, XOR(B, C))": -5,
        "XOR(A, OR(B, C))": -4,
        "XOR(A, AND(B, C))": -2,
    }
    same_stage_top_op_bonus = {
        "NOT": 3,
        "OR": 1,
        "AND": 1,
        "XOR": -1,
        "ATOM": -2,
    }
    earlier_stage_template_bonus = {
        "A": -8,
        "C0": -8,
        "C1": -8,
        "OR(A, NOT(B))": 8,
        "OR(A, XOR(B, C))": 8,
        "AND(A, XOR(B, C))": 8,
        "AND(A, NOT(B))": 7,
        "XOR(A, NOT(B))": 7,
        "OR(A, AND(B, C))": 6,
        "OR(A, OR(B, C))": 6,
        "NOT(XOR(A, B))": 5,
        "AND(A, B)": 4,
        "OR(A, B)": 2,
    }
    earlier_stage_top_op_bonus = {
        "ATOM": -6,
        "NOT": 1,
        "OR": 2,
        "AND": 2,
        "XOR": 3,
    }

    if ambiguity_type == "same_stage":
        primary_score = (
            6 * int(features["shared_template_anchor_bits"])
            + 3 * int(features["shared_top_op_anchor_bits"])
            + 5 * int(features["neighbor_template_match"])
            + 1 * int(features["shared_operand_anchor_bits"])
            + 1 * int(features["neighbor_operand_overlap"])
            + 1 * int(features["shared_operand_total_occurrences"])
            + same_stage_template_bonus.get(template, 0)
            + same_stage_top_op_bonus.get(top_op, 0)
        )
    else:
        primary_score = (
            1 * int(features["shared_template_anchor_bits"])
            + 1 * int(features["shared_top_op_anchor_bits"])
            + 5 * int(features["shared_operand_anchor_bits"])
            + 2 * int(features["neighbor_operand_overlap"])
            + 3 * int(features["shared_operand_total_occurrences"])
            + 6 * int(features["is_composite"])
            - 6 * int(features["is_atom"])
            + 2 * int(candidate_row["cost"])
            + earlier_stage_template_bonus.get(template, 0)
            + earlier_stage_top_op_bonus.get(top_op, 0)
        )

    return (
        primary_score,
        int(features["shared_template_anchor_bits"]),
        int(features["shared_top_op_anchor_bits"]),
        int(features["neighbor_template_match"]),
        int(features["shared_operand_anchor_bits"]),
        int(features["neighbor_operand_overlap"]),
        int(features["shared_operand_total_occurrences"]),
        int(features["is_composite"]),
        -int(features["is_atom"]),
        int(candidate_row["cost"]),
        -len(str(candidate_row["formula_canonical"])),
        str(candidate_row["formula_canonical"]),
    )
