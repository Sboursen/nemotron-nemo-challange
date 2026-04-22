from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    build_anchor_bits,
    build_candidates_for_bit,
    candidate_sort_key,
    compute_anchor_features,
    load_json,
    load_status_map,
    write_json,
    write_jsonl,
)


DEFAULT_SOURCE_RUN = Path(
    "investigations/bit_replacement_self_seeded_early_stop/20260421-155815"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-run-dir", default=str(DEFAULT_SOURCE_RUN))
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--problem-id", action="append", default=[])
    parser.add_argument(
        "--ambiguity-type",
        choices=["same_stage", "earlier_stage", "both"],
        default="both",
    )
    parser.add_argument(
        "--status-filter",
        action="append",
        default=[],
        choices=["rule_found", "hypothesis_formed", "rule_unknown"],
    )
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def keep_problem(
    problem_id: str,
    status: str,
    args: argparse.Namespace,
) -> bool:
    if args.problem_id and problem_id not in set(args.problem_id):
        return False
    if args.status_filter and status not in set(args.status_filter):
        return False
    return True


def keep_ambiguity(kind: str, args: argparse.Namespace) -> bool:
    return args.ambiguity_type == "both" or kind == args.ambiguity_type


def build_candidate_row(
    problem_id: str,
    status: str,
    bit_report: dict[str, object],
    kind: str,
    candidate,
    anchors,
) -> dict[str, object]:
    features = compute_anchor_features(candidate, anchors, int(bit_report["bit"]))
    return {
        "problem_id": problem_id,
        "status": status,
        "bit": int(bit_report["bit"]),
        "role": candidate.role,
        "ambiguity_type": kind,
        "first_correct_cost": int(bit_report["first_correct_cost"]),
        "observed_wrong_query_cost": int(bit_report["observed_wrong_query_cost"]),
        "formula_raw": candidate.formula_raw,
        "formula_canonical": candidate.formula_canonical,
        "template": candidate.template,
        "top_op": candidate.top_op,
        "operands": list(candidate.operands),
        "cost": candidate.cost,
        "stage_kind": candidate.stage_kind,
        "anchor_features": features,
    }


def candidate_score_summary(candidate_row: dict[str, object]) -> dict[str, object]:
    features = candidate_row["anchor_features"]
    assert isinstance(features, dict)
    return {
        "shared_template_anchor_bits": int(features["shared_template_anchor_bits"]),
        "shared_top_op_anchor_bits": int(features["shared_top_op_anchor_bits"]),
        "shared_operand_anchor_bits": int(features["shared_operand_anchor_bits"]),
        "neighbor_template_match": int(features["neighbor_template_match"]),
        "neighbor_operand_overlap": int(features["neighbor_operand_overlap"]),
        "shared_operand_total_occurrences": int(
            features["shared_operand_total_occurrences"]
        ),
        "is_composite": int(features["is_composite"]),
        "is_atom": int(features["is_atom"]),
    }


def main() -> None:
    args = parse_args()

    source_run_dir = Path(args.source_run_dir)
    problems_dir = source_run_dir / "problems"
    if not problems_dir.exists():
        raise FileNotFoundError(f"No problems dir found at {problems_dir}")

    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        output_dir = Path("miners") / "bit_manipulation" / "artifacts" / ts

    status_map = load_status_map(Path("problems.jsonl"))
    problem_paths = sorted(problems_dir.glob("*.json"))
    if args.limit is not None:
        problem_paths = problem_paths[: args.limit]

    problem_rows: list[dict[str, object]] = []
    bit_rows: list[dict[str, object]] = []
    pair_rows: list[dict[str, object]] = []
    summary_counts: Counter[str] = Counter()
    bit_success_by_kind: Counter[str] = Counter()
    bit_total_by_kind: Counter[str] = Counter()
    bit_success_by_status: Counter[str] = Counter()
    bit_total_by_status: Counter[str] = Counter()
    problem_unlocks_by_status: Counter[str] = Counter()
    problem_totals_by_status: Counter[str] = Counter()
    template_wins: Counter[str] = Counter()
    template_losses: Counter[str] = Counter()
    top_op_wins: Counter[str] = Counter()
    top_op_losses: Counter[str] = Counter()

    for path in problem_paths:
        report = load_json(path)
        problem_id = path.stem
        status = status_map.get(problem_id, "unknown")
        if not keep_problem(problem_id, status, args):
            continue

        anchors = build_anchor_bits(report)
        same_bits = 0
        earlier_bits = 0
        ambiguous_bit_rows: list[dict[str, object]] = []

        for bit_report in report["bits"]:
            kind, positives, negatives = build_candidates_for_bit(bit_report)
            if kind is None or not keep_ambiguity(kind, args):
                continue
            if kind == "same_stage":
                same_bits += 1
            else:
                earlier_bits += 1

            candidate_rows = [
                build_candidate_row(
                    problem_id, status, bit_report, kind, candidate, anchors
                )
                for candidate in positives + negatives
            ]
            ranked = sorted(candidate_rows, key=candidate_sort_key, reverse=True)
            top = ranked[0]
            bit_success = top["role"] == "positive"

            bit_total_by_kind[kind] += 1
            bit_success_by_kind[kind] += int(bit_success)
            bit_total_by_status[status] += 1
            bit_success_by_status[status] += int(bit_success)
            summary_counts["ambiguous_bits"] += 1
            summary_counts[f"ambiguous_bits_{kind}"] += 1
            summary_counts[f"ambiguous_bits_status_{status}"] += 1
            summary_counts["ambiguous_bits_success"] += int(bit_success)

            if not anchors:
                summary_counts["anchorless_ambiguous_bits"] += 1

            bit_row = {
                "problem_id": problem_id,
                "status": status,
                "bit": int(bit_report["bit"]),
                "ambiguity_type": kind,
                "first_correct_cost": int(bit_report["first_correct_cost"]),
                "observed_wrong_query_cost": int(
                    bit_report["observed_wrong_query_cost"]
                ),
                "anchor_bits": [anchor.bit for anchor in anchors],
                "anchor_count": len(anchors),
                "positive_candidates": [
                    {
                        key: row[key]
                        for key in (
                            "formula_raw",
                            "formula_canonical",
                            "template",
                            "top_op",
                            "operands",
                            "cost",
                            "stage_kind",
                            "anchor_features",
                        )
                    }
                    for row in candidate_rows
                    if row["role"] == "positive"
                ],
                "negative_candidates": [
                    {
                        key: row[key]
                        for key in (
                            "formula_raw",
                            "formula_canonical",
                            "template",
                            "top_op",
                            "operands",
                            "cost",
                            "stage_kind",
                            "anchor_features",
                        )
                    }
                    for row in candidate_rows
                    if row["role"] == "negative"
                ],
                "top_candidate": {
                    key: top[key]
                    for key in (
                        "role",
                        "formula_raw",
                        "formula_canonical",
                        "template",
                        "top_op",
                        "operands",
                        "cost",
                        "stage_kind",
                        "anchor_features",
                    )
                },
                "top_candidate_score": list(candidate_sort_key(top)),
                "top_candidate_positive": bit_success,
            }
            ambiguous_bit_rows.append(bit_row)
            bit_rows.append(bit_row)

            if bit_success:
                template_wins[str(top["template"])] += 1
                top_op_wins[str(top["top_op"])] += 1
            else:
                template_losses[str(top["template"])] += 1
                top_op_losses[str(top["top_op"])] += 1

            for pos in [row for row in candidate_rows if row["role"] == "positive"]:
                for neg in [row for row in candidate_rows if row["role"] == "negative"]:
                    pos_features = candidate_score_summary(pos)
                    neg_features = candidate_score_summary(neg)
                    pair_rows.append(
                        {
                            "problem_id": problem_id,
                            "status": status,
                            "bit": int(bit_report["bit"]),
                            "ambiguity_type": kind,
                            "positive_formula": pos["formula_canonical"],
                            "negative_formula": neg["formula_canonical"],
                            "positive_template": pos["template"],
                            "negative_template": neg["template"],
                            "positive_top_op": pos["top_op"],
                            "negative_top_op": neg["top_op"],
                            "positive_stage_kind": pos["stage_kind"],
                            "negative_stage_kind": neg["stage_kind"],
                            "positive_anchor_features": pos_features,
                            "negative_anchor_features": neg_features,
                            "feature_deltas": {
                                key: int(pos_features[key]) - int(neg_features[key])
                                for key in pos_features
                            },
                        }
                    )

        problem_totals_by_status[status] += 1
        unlocked = bool(ambiguous_bit_rows) and all(
            row["top_candidate_positive"] for row in ambiguous_bit_rows
        )
        already_safe = not ambiguous_bit_rows
        if unlocked or already_safe:
            problem_unlocks_by_status[status] += 1
        summary_counts["problems"] += 1
        summary_counts["problems_already_safe"] += int(already_safe)
        summary_counts["problems_with_ambiguity"] += int(not already_safe)
        summary_counts["problems_resolved_by_top1"] += int(unlocked or already_safe)

        problem_rows.append(
            {
                "id": problem_id,
                "status": status,
                "fully_solved_by_cost": report["fully_solved_by_cost"],
                "num_anchor_bits": len(anchors),
                "num_same_stage_ambiguous_bits": same_bits,
                "num_earlier_stage_ambiguous_bits": earlier_bits,
                "num_total_ambiguous_bits": same_bits + earlier_bits,
                "already_safe": already_safe,
                "resolved_by_top1": unlocked or already_safe,
            }
        )

    summary = {
        "source_run_dir": str(source_run_dir),
        "total_problems": summary_counts["problems"],
        "problems_already_safe": summary_counts["problems_already_safe"],
        "problems_with_ambiguity": summary_counts["problems_with_ambiguity"],
        "problems_resolved_by_top1": summary_counts["problems_resolved_by_top1"],
        "ambiguous_bits": summary_counts["ambiguous_bits"],
        "ambiguous_bits_same_stage": summary_counts["ambiguous_bits_same_stage"],
        "ambiguous_bits_earlier_stage": summary_counts["ambiguous_bits_earlier_stage"],
        "anchorless_ambiguous_bits": summary_counts["anchorless_ambiguous_bits"],
        "bit_top1_accuracy": round(
            summary_counts["ambiguous_bits_success"]
            / max(1, summary_counts["ambiguous_bits"]),
            4,
        ),
        "bit_top1_accuracy_by_ambiguity_type": {
            kind: round(bit_success_by_kind[kind] / max(1, bit_total_by_kind[kind]), 4)
            for kind in sorted(bit_total_by_kind)
        },
        "bit_counts_by_ambiguity_type": dict(sorted(bit_total_by_kind.items())),
        "bit_top1_accuracy_by_status": {
            status: round(
                bit_success_by_status[status] / max(1, bit_total_by_status[status]),
                4,
            )
            for status in sorted(bit_total_by_status)
        },
        "problem_resolution_rate_by_status": {
            status: round(
                problem_unlocks_by_status[status]
                / max(1, problem_totals_by_status[status]),
                4,
            )
            for status in sorted(problem_totals_by_status)
        },
        "top_winning_templates": template_wins.most_common(25),
        "top_losing_templates": template_losses.most_common(25),
        "top_winning_top_ops": top_op_wins.most_common(10),
        "top_losing_top_ops": top_op_losses.most_common(10),
    }

    write_json(output_dir / "summary.json", summary)
    write_jsonl(output_dir / "problem_index.jsonl", problem_rows)
    write_jsonl(output_dir / "ambiguous_bits.jsonl", bit_rows)
    write_jsonl(output_dir / "candidate_pairs.jsonl", pair_rows)

    print(summary)


if __name__ == "__main__":
    main()
