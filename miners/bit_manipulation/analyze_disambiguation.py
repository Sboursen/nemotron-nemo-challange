from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import load_json, write_json  # noqa: E402


DEFAULT_ARTIFACT_DIR = Path("miners/bit_manipulation/artifacts/20260421-184334")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-dir", default=str(DEFAULT_ARTIFACT_DIR))
    return parser.parse_args()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open() as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def feature_preferences(
    rows: list[dict[str, Any]],
) -> dict[str, dict[str, dict[str, Any]]]:
    features = [
        "shared_template_anchor_bits",
        "shared_top_op_anchor_bits",
        "shared_operand_anchor_bits",
        "neighbor_template_match",
        "neighbor_operand_overlap",
        "shared_operand_total_occurrences",
        "is_composite",
        "is_atom",
    ]
    result: dict[str, dict[str, dict[str, Any]]] = {}
    for kind in sorted({row["ambiguity_type"] for row in rows}):
        subset = [row for row in rows if row["ambiguity_type"] == kind]
        kind_stats: dict[str, dict[str, Any]] = {}
        for feature in features:
            gt = sum(1 for row in subset if row["feature_deltas"][feature] > 0)
            eq = sum(1 for row in subset if row["feature_deltas"][feature] == 0)
            lt = sum(1 for row in subset if row["feature_deltas"][feature] < 0)
            directional = gt + lt
            confidence = gt / directional if directional else None
            kind_stats[feature] = {
                "positive_gt": gt,
                "equal": eq,
                "positive_lt": lt,
                "directional_total": directional,
                "positive_preference": confidence,
            }
        result[kind] = kind_stats
    return result


def directional_rules(
    rows: list[dict[str, Any]],
    pos_field: str,
    neg_field: str,
    *,
    min_support: int,
    max_rules: int,
) -> dict[str, list[dict[str, Any]]]:
    pair_counts = Counter(
        (row["ambiguity_type"], row[pos_field], row[neg_field]) for row in rows
    )
    examples_by_pair: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    rules: dict[str, list[dict[str, Any]]] = {}
    seen: set[tuple[str, str, str]] = set()

    for kind, a, b in list(pair_counts):
        if a == b:
            continue
        unordered = (kind, min(a, b), max(a, b))
        if unordered in seen:
            continue
        seen.add(unordered)
        ab = pair_counts[(kind, a, b)]
        ba = pair_counts[(kind, b, a)]
        support = ab + ba
        if support < min_support:
            continue
        if ab >= ba:
            winner, loser, wins, losses = a, b, ab, ba
        else:
            winner, loser, wins, losses = b, a, ba, ab
        confidence = wins / support
        key = (kind, winner, loser)
        if key not in examples_by_pair:
            matching = [
                row
                for row in rows
                if row["ambiguity_type"] == kind
                and row[pos_field] == winner
                and row[neg_field] == loser
            ]
            deduped_examples: list[dict[str, Any]] = []
            example_seen: set[tuple[str, int]] = set()
            for row in matching:
                example_key = (str(row["problem_id"]), int(row["bit"]))
                if example_key in example_seen:
                    continue
                example_seen.add(example_key)
                deduped_examples.append(
                    {
                        "problem_id": row["problem_id"],
                        "bit": row["bit"],
                        "positive": row[pos_field],
                        "negative": row[neg_field],
                    }
                )
                if len(deduped_examples) >= 3:
                    break
            examples_by_pair[key] = deduped_examples
        rules.setdefault(kind, []).append(
            {
                "winner": winner,
                "loser": loser,
                "wins": wins,
                "losses": losses,
                "support": support,
                "confidence": confidence,
                "margin": wins - losses,
                "examples": examples_by_pair[key],
            }
        )

    for kind in rules:
        rules[kind].sort(
            key=lambda rule: (
                -rule["margin"],
                -rule["support"],
                -rule["wins"],
                rule["winner"],
                rule["loser"],
            )
        )
        rules[kind] = rules[kind][:max_rules]
    return rules


def top_templates(
    rows: list[dict[str, Any]], role: str, *, kind: str, n: int
) -> list[list[Any]]:
    field = "positive_template" if role == "positive" else "negative_template"
    counter = Counter(row[field] for row in rows if row["ambiguity_type"] == kind)
    return [[template, count] for template, count in counter.most_common(n)]


def write_report(
    artifact_dir: Path,
    summary: dict[str, Any],
    feature_stats: dict[str, dict[str, dict[str, Any]]],
    top_op_rules: dict[str, list[dict[str, Any]]],
    template_rules: dict[str, list[dict[str, Any]]],
    rows: list[dict[str, Any]],
) -> None:
    lines: list[str] = []
    lines.append("# Disambiguation Miner Rule Report")
    lines.append("")
    lines.append(f"Artifact dir: `{artifact_dir}`")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append(
        f"- The baseline anchor heuristic resolves `{summary['problems_resolved_by_top1']} / {summary['total_problems']}` problems."
    )
    lines.append(
        f"- It scores the correct candidate top-1 on `{summary['ambiguous_bits']}` ambiguous bits with overall accuracy `{summary['bit_top1_accuracy']:.4f}`."
    )
    lines.append(
        f"- Same-stage bits are easier than earlier-stage bits under this heuristic: `{summary['bit_top1_accuracy_by_ambiguity_type']['same_stage']:.4f}` vs `{summary['bit_top1_accuracy_by_ambiguity_type']['earlier_stage']:.4f}`."
    )
    lines.append("")

    for kind, title in [
        ("same_stage", "Same-Stage Tie-Break Rules"),
        ("earlier_stage", "Earlier-Stage Veto Rules"),
    ]:
        lines.append(f"## {title}")
        lines.append("")
        lines.append("Feature-direction evidence:")
        lines.append("")
        for feature, stats in feature_stats[kind].items():
            conf = stats["positive_preference"]
            conf_text = "n/a" if conf is None else f"{conf:.3f}"
            lines.append(
                f"- `{feature}`: positive higher `{stats['positive_gt']}`, equal `{stats['equal']}`, positive lower `{stats['positive_lt']}`, directional confidence `{conf_text}`"
            )
        lines.append("")
        lines.append("Top operator-family preferences:")
        lines.append("")
        for rule in top_op_rules.get(kind, [])[:8]:
            lines.append(
                f"- Prefer `{rule['winner']}` over `{rule['loser']}`: `{rule['wins']}` wins vs `{rule['losses']}` losses (`support={rule['support']}`, `confidence={rule['confidence']:.3f}`)"
            )
        lines.append("")
        lines.append("Top template-level preferences:")
        lines.append("")
        for rule in template_rules.get(kind, [])[:12]:
            example_text = ", ".join(
                f"`{ex['problem_id']}` bit `{ex['bit']}`" for ex in rule["examples"]
            )
            lines.append(
                f"- Prefer `{rule['winner']}` over `{rule['loser']}`: `{rule['wins']}` wins vs `{rule['losses']}` losses (`support={rule['support']}`, `confidence={rule['confidence']:.3f}`); examples: {example_text}"
            )
        lines.append("")
        lines.append("Most common positive templates in this bucket:")
        lines.append("")
        for template, count in top_templates(rows, "positive", kind=kind, n=10):
            lines.append(f"- `{template}`: `{count}`")
        lines.append("")
        lines.append("Most common negative templates in this bucket:")
        lines.append("")
        for template, count in top_templates(rows, "negative", kind=kind, n=10):
            lines.append(f"- `{template}`: `{count}`")
        lines.append("")

    lines.append("## Mined Heuristic Bundle")
    lines.append("")
    lines.append("The full-run miner suggests the following first explicit rules:")
    lines.append("")
    lines.append(
        "- Earlier-stage veto 1: reject bare atom / constant competitors when a composite candidate has materially stronger anchor support."
    )
    lines.append(
        "- Earlier-stage veto 2: reject simpler binary `OR(A, B)` and `AND(A, B)` competitors when richer `OR(A, NOT(B))`, `OR(A, XOR(B, C))`, `AND(A, NOT(B))`, or `AND(A, XOR(B, C))` variants carry more anchor reuse."
    )
    lines.append(
        "- Same-stage tie-break 1: prefer candidates with higher template and top-op reuse against anchor bits."
    )
    lines.append(
        "- Same-stage tie-break 2: prefer `NOT(XOR(...))`, `XOR(A, NOT(B))`, and `OR(A, NOT(B))` patterns over flatter `OR` / `XOR` multi-operand alternatives when anchor support is not worse."
    )
    lines.append(
        "- Same-stage tie-break 3: use neighbor-template and neighbor-operand agreement as a secondary resolver, especially when both sides are similarly complex."
    )
    lines.append("")
    lines.append("## Caveat")
    lines.append("")
    lines.append(
        "- This report mines the current training-side artifact set, so the rules are proposal candidates rather than held-out-validated solver policies."
    )
    lines.append(
        "- The next step is to turn these into explicit scoring rules and re-run the miner evaluation with the new bundle."
    )
    lines.append("")

    report_path = artifact_dir / "rule_report.md"
    report_path.write_text("\n".join(lines) + "\n")


def main() -> None:
    args = parse_args()
    artifact_dir = Path(args.artifact_dir)
    summary = load_json(artifact_dir / "summary.json")
    rows = load_jsonl(artifact_dir / "candidate_pairs.jsonl")

    feature_stats = feature_preferences(rows)
    top_op_rules = directional_rules(
        rows,
        "positive_top_op",
        "negative_top_op",
        min_support=30,
        max_rules=20,
    )
    template_rules = directional_rules(
        rows,
        "positive_template",
        "negative_template",
        min_support=25,
        max_rules=40,
    )

    payload = {
        "artifact_dir": str(artifact_dir),
        "feature_preferences": feature_stats,
        "top_op_rules": top_op_rules,
        "template_rules": template_rules,
    }
    write_json(artifact_dir / "rule_proposals.json", payload)
    write_report(
        artifact_dir, summary, feature_stats, top_op_rules, template_rules, rows
    )

    print(
        {
            "artifact_dir": str(artifact_dir),
            "same_stage_top_template_rule": template_rules.get("same_stage", [None])[0],
            "earlier_stage_top_template_rule": template_rules.get(
                "earlier_stage", [None]
            )[0],
        }
    )


if __name__ == "__main__":
    main()
