"""Self-seeded investigator for primitive bit-replacement formulas.

This is an offline discovery tool, not a runtime solver.

For each bit-manipulation problem it builds exact-cost formula catalogs over the
primitive basis:

- atoms: `I0..I7`, `C0`, `C1`
- unary: `NOT`
- binary: `AND`, `OR`, `XOR`

The search is semantic-first: formulas are deduplicated by
`(train_mask, query_bit)` per problem, while keeping representative witness
expressions for analysis.

Usage:
    uv run investigators/bit_replacement_self_seeded.py
    uv run investigators/bit_replacement_self_seeded.py --problem-id 021ed764
    uv run investigators/bit_replacement_self_seeded.py --limit 25 --max-cost 4
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
import string
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reasoners.store_types import Problem

N_BITS = 8
MAX_WITNESS_SAMPLES = 12
COMMUTATIVE_OPS = {"AND", "OR", "XOR"}
ATOM_NAMES = tuple([f"I{i}" for i in range(N_BITS)] + ["C0", "C1"])


@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple["Expr", ...] = ()
    atom: str = ""


@dataclass
class SemanticState:
    train_mask: int
    query_bit: int
    witness: Expr
    raw_count: int = 0
    sample_exprs: list[str] = field(default_factory=list)


@dataclass
class StageCatalog:
    cost: int
    states: dict[tuple[int, int], SemanticState]
    generated_candidates: int

    @property
    def unique_signatures(self) -> int:
        return len(self.states)


def expr_cost(expr: Expr) -> int:
    if expr.op == "ATOM":
        return 0
    if expr.op == "NOT":
        return 1 + expr_cost(expr.args[0])
    return 1 + expr_cost(expr.args[0]) + expr_cost(expr.args[1])


def expr_display(expr: Expr) -> str:
    if expr.op == "ATOM":
        return expr.atom
    if expr.op == "NOT":
        return f"NOT({expr_display(expr.args[0])})"
    return f"{expr.op}({expr_display(expr.args[0])}, {expr_display(expr.args[1])})"


def expr_sort_key(expr: Expr) -> tuple[int, str]:
    return (expr_cost(expr), expr_display(expr))


def is_const(expr: Expr, atom: str) -> bool:
    return expr.op == "ATOM" and expr.atom == atom


def is_negation_pair(a: Expr, b: Expr) -> bool:
    return (a.op == "NOT" and a.args[0] == b) or (b.op == "NOT" and b.args[0] == a)


def mask_from_bits(bits: str) -> int:
    mask = 0
    for ch in bits:
        mask = (mask << 1) | (1 if ch == "1" else 0)
    return mask


def invert_mask(mask: int, n_examples: int) -> int:
    return mask ^ ((1 << n_examples) - 1)


def eval_binary_mask(a: int, b: int, op: str) -> int:
    if op == "AND":
        return a & b
    if op == "OR":
        return a | b
    if op == "XOR":
        return a ^ b
    raise ValueError(f"Unknown op {op}")


def eval_binary_bit(a: int, b: int, op: str) -> int:
    if op == "AND":
        return a & b
    if op == "OR":
        return a | b
    if op == "XOR":
        return a ^ b
    raise ValueError(f"Unknown op {op}")


def make_atom(name: str) -> Expr:
    return Expr(op="ATOM", atom=name)


def make_not(child: Expr) -> Expr | None:
    if child.op == "NOT":
        return None
    if is_const(child, "C0") or is_const(child, "C1"):
        return None
    return Expr(op="NOT", args=(child,))


def make_binary(op: str, left: Expr, right: Expr) -> Expr | None:
    if op in COMMUTATIVE_OPS and expr_sort_key(left) > expr_sort_key(right):
        left, right = right, left

    if left == right:
        return None

    if op == "AND":
        if is_const(left, "C0") or is_const(right, "C0"):
            return None
        if is_const(left, "C1") or is_const(right, "C1"):
            return None
        if is_negation_pair(left, right):
            return None
    elif op == "OR":
        if is_const(left, "C1") or is_const(right, "C1"):
            return None
        if is_const(left, "C0") or is_const(right, "C0"):
            return None
        if is_negation_pair(left, right):
            return None
    elif op == "XOR":
        if is_const(left, "C0") or is_const(right, "C0"):
            return None
        if is_const(left, "C1") or is_const(right, "C1"):
            return None
        if is_negation_pair(left, right):
            return None
    else:
        raise ValueError(f"Unknown op {op}")

    return Expr(op=op, args=(left, right))


def formula_template(expr: Expr) -> str:
    mapping: dict[str, str] = {}
    symbols = list(string.ascii_uppercase)

    def assign(atom: str) -> str:
        if atom in mapping:
            return mapping[atom]
        idx = len(mapping)
        if idx < len(symbols):
            mapping[atom] = symbols[idx]
        else:
            mapping[atom] = f"X{idx}"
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


def merge_samples(
    existing: list[str], value: str, limit: int = MAX_WITNESS_SAMPLES
) -> None:
    if value in existing:
        return
    if len(existing) < limit:
        existing.append(value)


def insert_state(
    states: dict[tuple[int, int], SemanticState],
    train_mask: int,
    query_bit: int,
    expr: Expr,
) -> None:
    signature = (train_mask, query_bit)
    expr_str = expr_display(expr)
    current = states.get(signature)
    if current is None:
        states[signature] = SemanticState(
            train_mask=train_mask,
            query_bit=query_bit,
            witness=expr,
            raw_count=1,
            sample_exprs=[expr_str],
        )
        return

    current.raw_count += 1
    if expr_sort_key(expr) < expr_sort_key(current.witness):
        current.witness = expr
    merge_samples(current.sample_exprs, expr_str)


def build_stage_zero(problem: Problem) -> StageCatalog:
    n_examples = len(problem.examples)
    states: dict[tuple[int, int], SemanticState] = {}

    for name in ATOM_NAMES:
        if name == "C0":
            train_mask = 0
            query_bit = 0
        elif name == "C1":
            train_mask = (1 << n_examples) - 1
            query_bit = 1
        else:
            idx = int(name[1:])
            train_mask = mask_from_bits(
                "".join(ex.input_value[idx] for ex in problem.examples)
            )
            query_bit = 1 if problem.question[idx] == "1" else 0
        insert_state(states, train_mask, query_bit, make_atom(name))

    return StageCatalog(cost=0, states=states, generated_candidates=len(ATOM_NAMES))


def build_next_stage(
    prior: list[StageCatalog],
    cost: int,
    n_examples: int,
) -> StageCatalog:
    states: dict[tuple[int, int], SemanticState] = {}
    generated = 0

    unary_source = sorted(
        prior[cost - 1].states.values(), key=lambda s: expr_sort_key(s.witness)
    )
    for state in unary_source:
        expr = make_not(state.witness)
        if expr is None:
            continue
        generated += 1
        insert_state(
            states,
            invert_mask(state.train_mask, n_examples),
            1 - state.query_bit,
            expr,
        )

    for left_cost in range(cost):
        right_cost = cost - 1 - left_cost
        if right_cost < left_cost:
            continue

        left_states = sorted(
            prior[left_cost].states.values(), key=lambda s: expr_sort_key(s.witness)
        )
        right_states = sorted(
            prior[right_cost].states.values(), key=lambda s: expr_sort_key(s.witness)
        )
        same_catalog = left_cost == right_cost

        for op in ("AND", "OR", "XOR"):
            for i, left in enumerate(left_states):
                start_j = i if same_catalog else 0
                for j in range(start_j, len(right_states)):
                    right = right_states[j]
                    expr = make_binary(op, left.witness, right.witness)
                    if expr is None:
                        continue
                    generated += 1
                    insert_state(
                        states,
                        eval_binary_mask(left.train_mask, right.train_mask, op),
                        eval_binary_bit(left.query_bit, right.query_bit, op),
                        expr,
                    )

    return StageCatalog(cost=cost, states=states, generated_candidates=generated)


def build_catalogs(problem: Problem, max_cost: int) -> list[StageCatalog]:
    catalogs = [build_stage_zero(problem)]
    n_examples = len(problem.examples)
    for cost in range(1, max_cost + 1):
        catalogs.append(build_next_stage(catalogs, cost, n_examples))
    return catalogs


def load_problem_ids(selected_ids: list[str], limit: int | None) -> list[str]:
    if selected_ids:
        ids = selected_ids
    else:
        ids = []
        with Path("problems.jsonl").open() as f:
            for line in f:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("category") == "bit_manipulation":
                    ids.append(str(row["id"]))
    if limit is not None:
        return ids[:limit]
    return ids


def build_bit_report(
    catalogs: list[StageCatalog],
    target_mask: int,
    target_column: str,
    gold_query_bit: int,
) -> dict[str, object]:
    per_cost: dict[str, object] = {}
    minimal_fit_cost: int | None = None
    minimal_correct_cost: int | None = None
    minimal_wrong_query_cost: int | None = None
    fit_predictions_any: set[int] = set()

    for catalog in catalogs:
        correct = catalog.states.get((target_mask, gold_query_bit))
        wrong = catalog.states.get((target_mask, 1 - gold_query_bit))
        fit_states = [state for state in (correct, wrong) if state is not None]

        if fit_states and minimal_fit_cost is None:
            minimal_fit_cost = catalog.cost
        if correct is not None and minimal_correct_cost is None:
            minimal_correct_cost = catalog.cost
        if wrong is not None and minimal_wrong_query_cost is None:
            minimal_wrong_query_cost = catalog.cost
        for state in fit_states:
            fit_predictions_any.add(state.query_bit)

        fit_samples: list[str] = []
        for state in fit_states:
            for expr_str in state.sample_exprs:
                merge_samples(fit_samples, expr_str)

        wrong_witnesses = wrong.sample_exprs if wrong is not None else []
        wrong_query_canonical = (
            [expr_display(wrong.witness)] if wrong is not None else []
        )
        correct_witnesses = correct.sample_exprs if correct is not None else []
        canonical_witnesses = (
            [expr_display(correct.witness)] if correct is not None else []
        )
        fit_query_predictions = [str(state.query_bit) for state in fit_states]

        per_cost[str(catalog.cost)] = {
            "generated_candidates": catalog.generated_candidates,
            "unique_signatures": catalog.unique_signatures,
            "fit_signature_count": len(fit_states),
            "fit_raw_formula_count": sum(state.raw_count for state in fit_states),
            "fit_query_predictions": fit_query_predictions,
            "fit_witnesses_sample": fit_samples,
            "correct_signature_count": 1 if correct is not None else 0,
            "correct_raw_formula_count": correct.raw_count
            if correct is not None
            else 0,
            "correct_witnesses": correct_witnesses,
            "canonical_witnesses": canonical_witnesses,
            "wrong_query_signature_count": 1 if wrong is not None else 0,
            "wrong_query_raw_formula_count": wrong.raw_count
            if wrong is not None
            else 0,
            "wrong_query_canonical": wrong_query_canonical,
            "wrong_query_witnesses": wrong_witnesses,
        }

    if minimal_fit_cost is None:
        status = "unsolved"
    elif minimal_correct_cost is None:
        status = "fit_but_wrong_query"
    elif fit_predictions_any == {gold_query_bit}:
        status = "solved_unambiguous"
    else:
        status = "solved_ambiguous"

    minimal_correct_witnesses: list[str] = []
    minimal_correct_canonical: list[str] = []
    minimal_wrong_query_witnesses: list[str] = []
    minimal_wrong_query_canonical: list[str] = []
    if minimal_correct_cost is not None:
        cost_entry = per_cost[str(minimal_correct_cost)]
        minimal_correct_witnesses = list(cost_entry["correct_witnesses"])
        minimal_correct_canonical = list(cost_entry["canonical_witnesses"])
    if minimal_wrong_query_cost is not None:
        cost_entry = per_cost[str(minimal_wrong_query_cost)]
        minimal_wrong_query_witnesses = list(cost_entry["wrong_query_witnesses"])
        minimal_wrong_query_canonical = list(cost_entry["wrong_query_canonical"])

    return {
        "target_train_column": target_column,
        "gold_query_bit": str(gold_query_bit),
        "minimal_cost": minimal_fit_cost,
        "minimal_correct_cost": minimal_correct_cost,
        "minimal_wrong_query_cost": minimal_wrong_query_cost,
        "status": status,
        "query_predictions_among_fits": [str(x) for x in sorted(fit_predictions_any)],
        "minimal_correct_witnesses": minimal_correct_witnesses,
        "minimal_correct_canonical": minimal_correct_canonical,
        "minimal_wrong_query_witnesses": minimal_wrong_query_witnesses,
        "minimal_wrong_query_canonical": minimal_wrong_query_canonical,
        "costs": per_cost,
    }


def analyze_problem(problem: Problem, max_cost: int) -> dict[str, object]:
    catalogs = build_catalogs(problem, max_cost)
    outputs = [ex.output_value for ex in problem.examples]

    bits: list[dict[str, object]] = []
    minimal_correct_costs: list[int | None] = []
    bit_status_counts: Counter[str] = Counter()
    first_correct_counts: Counter[int] = Counter()

    for bit in range(N_BITS):
        target_column = "".join(output[bit] for output in outputs)
        target_mask = mask_from_bits(target_column)
        gold_query_bit = 1 if problem.answer[bit] == "1" else 0
        report = build_bit_report(catalogs, target_mask, target_column, gold_query_bit)
        report["bit"] = bit
        bits.append(report)

        bit_status_counts[str(report["status"])] += 1
        minimal_correct = report["minimal_correct_cost"]
        minimal_correct_costs.append(
            minimal_correct if isinstance(minimal_correct, int) else None
        )
        if isinstance(minimal_correct, int):
            first_correct_counts[minimal_correct] += 1

    fully_solved_by_cost: int | None = None
    for cost in range(max_cost + 1):
        if all(c is not None and c <= cost for c in minimal_correct_costs):
            fully_solved_by_cost = cost
            break

    unsolved_bits = [
        bit_info["bit"] for bit_info in bits if bit_info["minimal_correct_cost"] is None
    ]

    return {
        "id": problem.id,
        "question": problem.question,
        "answer": problem.answer,
        "examples": [
            {
                "input_value": ex.input_value,
                "output_value": ex.output_value,
            }
            for ex in problem.examples
        ],
        "max_cost": max_cost,
        "catalogs": [
            {
                "cost": catalog.cost,
                "generated_candidates": catalog.generated_candidates,
                "unique_signatures": catalog.unique_signatures,
            }
            for catalog in catalogs
        ],
        "fully_solved_by_cost": fully_solved_by_cost,
        "minimal_problem_cost": fully_solved_by_cost,
        "unsolved_bits_after_max_cost": unsolved_bits,
        "bit_status_counts": dict(sorted(bit_status_counts.items())),
        "num_bits_first_solved_at_cost": {
            str(cost): count for cost, count in sorted(first_correct_counts.items())
        },
        "bits": bits,
    }


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, payload: object) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    ensure_parent(path)
    with path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")


def build_run_summary(
    reports: list[dict[str, object]],
    run_dir: Path,
    max_cost: int,
) -> tuple[
    dict[str, object], dict[str, int], dict[str, int], dict[str, int], dict[str, int]
]:
    fully_solved_counts: Counter[str] = Counter()
    bit_status_counts: Counter[str] = Counter()
    minimal_correct_cost_counts: Counter[str] = Counter()
    minimal_wrong_query_cost_counts: Counter[str] = Counter()
    formula_counts: Counter[str] = Counter()
    template_counts: Counter[str] = Counter()
    negative_formula_counts: Counter[str] = Counter()
    negative_template_counts: Counter[str] = Counter()

    for report in reports:
        fully_solved = report["fully_solved_by_cost"]
        key = str(fully_solved) if fully_solved is not None else "unsolved"
        fully_solved_counts[key] += 1

        for bit_info in report["bits"]:
            bit_status_counts[str(bit_info["status"])] += 1
            minimal_correct = bit_info["minimal_correct_cost"]
            minimal_key = (
                str(minimal_correct) if minimal_correct is not None else "unsolved"
            )
            minimal_correct_cost_counts[minimal_key] += 1
            minimal_wrong_query = bit_info["minimal_wrong_query_cost"]
            negative_key = (
                str(minimal_wrong_query) if minimal_wrong_query is not None else "none"
            )
            minimal_wrong_query_cost_counts[negative_key] += 1
            for canonical in bit_info["minimal_correct_canonical"]:
                formula_counts[canonical] += 1
                template_counts[formula_template(parse_expr(canonical))] += 1
            for canonical in bit_info["minimal_wrong_query_canonical"]:
                negative_formula_counts[canonical] += 1
                negative_template_counts[formula_template(parse_expr(canonical))] += 1

    summary = {
        "run_dir": str(run_dir),
        "max_cost": max_cost,
        "total_problems": len(reports),
        "fully_solved_by_cost_counts": dict(sorted(fully_solved_counts.items())),
        "bit_status_counts": dict(sorted(bit_status_counts.items())),
        "minimal_correct_cost_counts": dict(
            sorted(minimal_correct_cost_counts.items())
        ),
        "minimal_wrong_query_cost_counts": dict(
            sorted(minimal_wrong_query_cost_counts.items())
        ),
        "top_formulas": formula_counts.most_common(50),
        "top_templates": template_counts.most_common(50),
        "top_negative_formulas": negative_formula_counts.most_common(50),
        "top_negative_templates": negative_template_counts.most_common(50),
    }
    return (
        summary,
        dict(formula_counts),
        dict(template_counts),
        dict(negative_formula_counts),
        dict(negative_template_counts),
    )


def parse_expr(text: str) -> Expr:
    text = text.strip()
    if text in {"C0", "C1"} or (text.startswith("I") and text[1:].isdigit()):
        return make_atom(text)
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problem-id", action="append", default=[])
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--max-cost", type=int, default=4)
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()

    if args.max_cost < 0:
        raise ValueError("--max-cost must be non-negative")

    problem_ids = load_problem_ids(args.problem_id, args.limit)
    problems = [Problem.load_from_json(pid) for pid in problem_ids]

    if args.output_dir:
        run_dir = Path(args.output_dir)
    else:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = Path("investigations") / "bit_replacement_self_seeded" / ts

    reports: list[dict[str, object]] = []
    rows: list[dict[str, object]] = []

    for problem in problems:
        report = analyze_problem(problem, args.max_cost)
        reports.append(report)

        rows.append(
            {
                "id": problem.id,
                "fully_solved_by_cost": report["fully_solved_by_cost"],
                "minimal_problem_cost": report["minimal_problem_cost"],
                "unsolved_bits_after_max_cost": report["unsolved_bits_after_max_cost"],
                "bit_status_counts": report["bit_status_counts"],
                "num_bits_first_solved_at_cost": report[
                    "num_bits_first_solved_at_cost"
                ],
            }
        )
        write_json(run_dir / "problems" / f"{problem.id}.json", report)

    (
        summary,
        formula_counts,
        template_counts,
        negative_formula_counts,
        negative_template_counts,
    ) = build_run_summary(
        reports,
        run_dir,
        args.max_cost,
    )

    write_json(run_dir / "summary.json", summary)
    write_jsonl(run_dir / "raw" / "per_problem.jsonl", rows)
    write_json(run_dir / "formula_dictionary.json", formula_counts)
    write_json(run_dir / "template_dictionary.json", template_counts)
    write_json(run_dir / "negative_formula_dictionary.json", negative_formula_counts)
    write_json(run_dir / "negative_template_dictionary.json", negative_template_counts)

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
