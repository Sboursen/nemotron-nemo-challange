"""Self-contained CoT builder.

Produces a pedagogical, fully self-contained chain-of-thought trace
that teaches a student model how to reason about bit-manipulation
transformations. No XML blocks, no evidence IDs, no noise — just
clear step-by-step reasoning grounded in actual bit arithmetic.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from .bit_ops import (
    xor_bits,
)
from .dag import DagNode, build_dag
from .evaluator import Evaluator, _execute_op
from .formula import canonicalize, parse_formula
from .investigation_loader import InvestigationRow
from .llm_client import LLMClient, LLMConfig

logger = logging.getLogger(__name__)

# ── Operator definitions for pedagogical explanations ─────────────────────

_OP_DEFINITIONS: dict[str, str] = {
    "NOT": (
        "NOT(x) inverts every bit: 0→1, 1→0.\n"
        "If x = b7 b6 b5 b4 b3 b2 b1 b0, then NOT(x) = ~b7 ~b6 ~b5 ~b4 ~b3 ~b2 ~b1 ~b0."
    ),
    "SHL": (
        "SHL_{k}(x) shifts every bit left by {k} positions.\n"
        "Bits that shift past b7 are discarded. New bits at the right are 0.\n"
        "If x = b7 b6 b5 b4 b3 b2 b1 b0, then SHL_{k}(x) = b{7m} b{6m} ... 0 0 (last {k} bits are 0)."
    ),
    "SHR": (
        "SHR_{k}(x) shifts every bit right by {k} positions.\n"
        "Bits that shift past b0 are discarded. New bits at the left are 0.\n"
        "If x = b7 b6 b5 b4 b3 b2 b1 b0, then SHR_{k}(x) = 0 0 ... b7 b{7m} (first {k} bits are 0)."
    ),
    "ROTL": (
        "ROTL_{k}(x) rotates every bit left by {k} positions.\n"
        "Bits that rotate past b7 wrap around to b0.\n"
        "If x = b7 b6 b5 b4 b3 b2 b1 b0, then ROTL_{k}(x) = b{7m} ... b7 b6 ... ."
    ),
    "ROTR": (
        "ROTR_{k}(x) rotates every bit right by {k} positions.\n"
        "Bits that rotate past b0 wrap around to b7."
    ),
    "XOR": (
        "XOR(a, b) compares bits pairwise: if they differ the result is 1, if they match the result is 0.\n"
        "XOR is its own inverse: XOR(XOR(a,b), b) = a."
    ),
    "AND": (
        "AND(a, b) produces 1 only where both bits are 1.\n"
        "If either bit is 0, the result bit is 0."
    ),
    "OR": (
        "OR(a, b) produces 1 where either bit is 1.\n"
        "The result is 0 only when both bits are 0."
    ),
    "MAJ": (
        "MAJ(a, b, c) produces the majority vote of each bit position.\n"
        "The output bit is 1 if at least 2 of the 3 input bits are 1."
    ),
    "CHOICE": (
        "CHOICE(s, a, b) selects: where s=1 take the bit from a, where s=0 take the bit from b.\n"
        "Also known as CH or multiplexer."
    ),
    "CH": (
        "CH(s, a, b) selects: where s=1 take the bit from a, where s=0 take the bit from b."
    ),
}


def _op_definition(operator: str, amount: int | None) -> str:
    """Get a human-readable operator definition."""
    tmpl = _OP_DEFINITIONS.get(
        operator, f"{operator}: applies the {operator} operation."
    )
    if isinstance(tmpl, str) and amount is not None:
        tmpl = tmpl.replace("{k}", str(amount))
        tmpl = tmpl.replace("{7m}", str(7 - amount))
        tmpl = tmpl.replace("{6m}", str(6 - amount))
    return tmpl


def _op_label(operator: str, amount: int | None) -> str:
    if amount is not None:
        return f"{operator}_{amount}"
    return operator


def _bits_str(val: str) -> str:
    """Format a bitstring with spaces: 10110001 → 1 0 1 1 0 0 0 1"""
    return " ".join(val)


# ── Core CoT builder ──────────────────────────────────────────────────────


@dataclass
class CotBuilder:
    """Builds self-contained pedagogical CoT for bit-manipulation problems."""

    row: InvestigationRow
    client: LLMClient | None = None
    llm_config: LLMConfig | None = None

    def build(self) -> str:
        """Build the full CoT trace."""
        formula = parse_formula(self.row.chosen_formula)
        canonical = canonicalize(formula)

        in_arr = [e["input_value"] for e in self.row.examples] + [self.row.target]
        out_arr = [e["output_value"] for e in self.row.examples] + ["?"]

        evaluator = Evaluator(in_arr)
        evaluator.state["OUT"] = out_arr
        full_result = evaluator.evaluate_formula(formula)
        gold = full_result[-1]

        dag = build_dag(formula)
        example_count = len(self.row.examples)

        # ── Evaluate each DAG node ─────────────────────────
        for node in dag:
            if node.operator is None:
                continue
            dep_values = []
            for dep_id in node.dependencies:
                dep_node = dag[dep_id]
                if dep_node.operator is None:
                    dep_values.append(
                        evaluator.state.get(dep_node.label, ["?"] * len(in_arr))
                    )
                else:
                    dep_values.append(
                        evaluator.state.get(f"_node_{dep_id}", ["?"] * len(in_arr))
                    )
            valid_indices = [
                i
                for i in range(len(in_arr))
                if not any(dv[i] == "?" for dv in dep_values)
            ]
            if valid_indices:
                valid_dep_values = [[dv[i] for i in valid_indices] for dv in dep_values]
                valid_results = _execute_op(
                    node.operator, node.amount, valid_dep_values
                )
                node_result = []
                vptr = 0
                for i in range(len(in_arr)):
                    if i in valid_indices:
                        node_result.append(valid_results[vptr])
                        vptr += 1
                    else:
                        node_result.append("?")
            else:
                node_result = ["?"] * len(in_arr)
            evaluator.state[f"_node_{node.node_id}"] = node_result

        # ── Assign step labels ─────────────────────────────
        step_labels: dict[int, str] = {}
        step_exprs: dict[str, str] = {}
        step_num = 0
        for node in dag:
            if node.operator is None:
                continue
            step_num += 1
            label = f"Step {chr(64 + step_num)}"
            step_labels[node.node_id] = label
            node.display_label = label
            # Build expression string showing args
            dep_args = []
            for dep_id in node.dependencies:
                dep_node = dag[dep_id]
                if dep_node.operator is None:
                    dep_args.append(dep_node.label)
                else:
                    dep_args.append(step_labels.get(dep_id, f"node_{dep_id}"))
            op_label = _op_label(node.operator, node.amount)
            step_exprs[label] = f"{op_label}({','.join(dep_args)})"

        # ── Build CoT sections ─────────────────────────────
        sections: list[str] = []

        # 1. Problem statement
        sections.append(
            f"### Problem\n"
            f"Given {example_count} input→output examples of an 8-bit transformation, "
            f"determine the output for the target input `{self.row.target}`.\n"
        )

        # 2. Initial state — compact truth table with IN, OUT only
        table_lines = ["| Row | IN | OUT |", "| --- | --- | --- |"]
        for i in range(example_count):
            table_lines.append(f"| {i} | {in_arr[i]} | {out_arr[i]} |")
        table_lines.append(f"| **Target** | {self.row.target} | ? |")
        sections.append("### Given Examples\n" + "\n".join(table_lines))

        # 3. Step-by-step derivation
        sections.append("### Step-by-Step Derivation\n")

        # Track accumulated state columns for diff calculation
        state_columns: dict[str, list[str]] = {
            "IN": in_arr,
            "OUT": out_arr,
        }

        for node in dag:
            if node.operator is None:
                continue

            label = step_labels[node.node_id]
            expr = step_exprs[label]
            node_values = evaluator.state.get(
                f"_node_{node.node_id}", ["?"] * len(in_arr)
            )
            op_label = _op_label(node.operator, node.amount)

            # Compute diff with OUT
            diff_values = []
            for i in range(len(in_arr)):
                if node_values[i] != "?" and out_arr[i] != "?":
                    diff_values.append(xor_bits(node_values[i], out_arr[i]))
                else:
                    diff_values.append("?")

            state_columns[label] = node_values
            state_columns[f"Diff_{label}_OUT"] = diff_values

            # ── Section for this step ────────────────────
            step_section = []

            # Step header with operator definition
            step_section.append(f"#### {label}: `{expr}`\n")
            step_section.append(
                f"**Operator:** {_op_definition(node.operator, node.amount)}\n"
            )

            # Truth table with step result and diff
            step_header = f"{label} ({expr})"
            diff_header = f"Diff_{label.split()[-1]}_OUT"
            st = [
                f"| Row | {step_header} | {diff_header} |",
                "| --- | --- | --- |",
            ]
            for i in range(example_count):
                st.append(f"| {i} | {node_values[i]} | {diff_values[i]} |")
            st.append(f"| **Target** | {node_values[-1]} | {diff_values[-1]} |")
            step_section.append("\n".join(st))

            # Check if this step matches OUT exactly
            matches = sum(
                1 for i in range(example_count) if node_values[i] == out_arr[i]
            )
            if matches == example_count:
                step_section.append(
                    f"\n✓ **{label} matches OUT for all {example_count} examples.** "
                    f"This confirms `{expr}` is part of the correct formula."
                )
            else:
                step_section.append(
                    f"\n{label} matches OUT for {matches}/{example_count} examples. "
                    f"This intermediate result will be combined in the next step."
                )

            # LLM narration: ask for a focused analysis
            if self.client:
                narration = self._request_step_narration(
                    label=label,
                    expr=expr,
                    operator=node.operator,
                    amount=node.amount,
                    in_arr=in_arr,
                    out_arr=out_arr,
                    node_values=node_values,
                    diff_values=diff_values,
                    example_count=example_count,
                    previous_steps=state_columns,
                )
                step_section.append(f"\n{narration}")

            sections.append("\n".join(step_section))

        # 4. Final formula
        sections.append(f"### Final Formula\n```\nout = {canonical}\n```")

        # 5. Self-contained target calculation
        target_calc = self._build_target_calculation(
            dag, step_labels, step_exprs, evaluator, self.row.target, gold
        )
        sections.append(target_calc)

        return "\n\n".join(sections)

    def _build_target_calculation(
        self,
        dag: list[DagNode],
        step_labels: dict[int, str],
        step_exprs: dict[str, str],
        evaluator: Evaluator,
        target_input: str,
        gold_answer: str,
    ) -> str:
        """Build the explicit target calculation showing every bit operation."""
        lines = [
            "### Target Calculation",
            "Bit order: `b7 b6 b5 b4 b3 b2 b1 b0`\n",
            f"**Input:** `{target_input}` = `{_bits_str(target_input)}`\n",
        ]

        for node in dag:
            if node.operator is None:
                continue
            label = step_labels[node.node_id]
            node_values = evaluator.state.get(f"_node_{node.node_id}", ["?"] * 10)
            target_val = node_values[-1]

            # Show the actual bit-level operation
            dep_args = []
            dep_vals = []
            for dep_id in node.dependencies:
                dep_node = dag[dep_id]
                if dep_node.operator is None:
                    dep_args.append(dep_node.label)
                    dep_vals.append(target_input)
                else:
                    dep_label = step_labels.get(dep_id, f"node_{dep_id}")
                    dep_args.append(dep_label)
                    dep_node_values = evaluator.state.get(f"_node_{dep_id}", ["?"] * 10)
                    dep_vals.append(dep_node_values[-1])

            op_label = _op_label(node.operator, node.amount)

            if len(dep_vals) == 1:
                lines.append(
                    f"**{label}:** `{op_label}({dep_args[0]})` = "
                    f"`{op_label}({dep_vals[0]})` = **`{target_val}`**"
                )
                lines.append(
                    f"  {_bits_str(dep_vals[0])}  →  {_bits_str(target_val)}\n"
                )
            elif len(dep_vals) == 2:
                lines.append(
                    f"**{label}:** `{op_label}({dep_args[0]}, {dep_args[1]})` = "
                    f"`{op_label}({dep_vals[0]}, {dep_vals[1]})` = **`{target_val}`**"
                )
                lines.append(f"  {_bits_str(dep_vals[0])}")
                lines.append(f"  {_bits_str(dep_vals[1])}")
                lines.append(f"  {'─' * 15}")
                lines.append(f"  {_bits_str(target_val)}\n")
            elif len(dep_vals) == 3:
                lines.append(
                    f"**{label}:** `{op_label}({dep_args[0]}, {dep_args[1]}, {dep_args[2]})` = **`{target_val}`**"
                )
                for dv in dep_vals:
                    lines.append(f"  {_bits_str(dv)}")
                lines.append(f"  {'─' * 15}")
                lines.append(f"  {_bits_str(target_val)}\n")

        lines.append(f"**Output:** `{gold_answer}`\n")
        lines.append(f"\\boxed{{{gold_answer}}}")

        return "\n".join(lines)

    def _request_step_narration(
        self,
        *,
        label: str,
        expr: str,
        operator: str,
        amount: int | None,
        in_arr: list[str],
        out_arr: list[str],
        node_values: list[str],
        diff_values: list[str],
        example_count: int,
        previous_steps: dict[str, list[str]],
    ) -> str:
        """Request a focused narration from the LLM for one step."""
        if not self.client:
            return ""

        op_def = _op_definition(operator, amount)

        # Match count
        matches = sum(1 for i in range(example_count) if node_values[i] == out_arr[i])
        is_final = matches == example_count

        # Build a compact prompt with just the data the LLM needs
        prompt_lines = [
            f"Explain step `{label}: {expr}` in this 8-bit formula derivation.",
            "",
            f"**Operator definition:** {op_def}",
            "",
            "**Data for this step:**",
            f"| Row | IN | {label} ({expr}) | OUT | Diff |",
            "| --- | --- | --- | --- | --- |",
        ]
        for i in range(min(example_count, 4)):  # Show first 4 rows only
            prompt_lines.append(
                f"| {i} | {in_arr[i]} | {node_values[i]} | {out_arr[i]} | {diff_values[i]} |"
            )
        if example_count > 4:
            prompt_lines.append(f"| ... | ({example_count - 4} more rows) | | | |")
        prompt_lines.append(
            f"| **Target** | {in_arr[-1]} | {node_values[-1]} | ? | ? |"
        )

        prompt_lines.append(
            f"\n**Result:** {matches}/{example_count} rows match OUT exactly."
        )

        # Context about what previous steps have computed
        prev_step_names = [
            k
            for k in previous_steps
            if k.startswith("Step") and not k.startswith("Diff")
        ]
        if prev_step_names:
            prompt_lines.append(
                f"\n**Previous steps computed:** {', '.join(prev_step_names)}"
            )

        if is_final:
            system_prompt = (
                "You are a clear, concise math tutor. This is the FINAL step — the result matches "
                "the target output for all examples. Write 2-3 sentences that:\n"
                "1. Describe what this operation does to its inputs (be specific about bit positions)\n"
                "2. Confirm the result matches OUT for all rows, completing the derivation\n\n"
                "Write in plain prose. No XML tags, no bullet lists. Be concise."
            )
        else:
            system_prompt = (
                "You are a clear, concise math tutor explaining an intermediate step in a "
                "bit-manipulation derivation. Write 2-3 sentences that:\n"
                "1. Describe specifically what this operation does to the input bits "
                "(mention which bit positions are affected)\n"
                "2. Note this is an intermediate result that will be combined with other steps\n\n"
                "Write in plain prose. No XML tags, no bullet lists. "
                "Be specific about bit-level effects. Do NOT repeat the table values."
            )

        try:
            resp = self.client.chat(
                system_prompt=system_prompt,
                user_prompt="\n".join(prompt_lines),
            )
            return resp.content.strip()
        except Exception as exc:
            logger.warning("LLM narration failed for %s: %s", label, exc)
            return ""
