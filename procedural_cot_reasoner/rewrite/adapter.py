"""Grounded-summary rewrite adapter."""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Literal

from ..contracts.schemas import GroundedProblemSummary
from .prompts import build_rewrite_prompt


RewriteMode = Literal["disabled", "skip", "client"]


@dataclass
class RewriteConfig:
    enabled: bool = True
    missing_client_policy: Literal["error", "skip"] = "error"
    max_tokens: int = 7200
    temperature: float = 0.2


@dataclass(frozen=True)
class RewriteResult:
    mode: RewriteMode
    prompt: str | None
    output: str


class RewriteAdapter:
    def __init__(self, config: RewriteConfig | None = None, client=None):
        self.config = config or RewriteConfig()
        self.client = client

    def rewrite(self, summary: GroundedProblemSummary) -> str:
        return self.rewrite_with_artifacts(summary).output

    def rewrite_with_artifacts(self, summary: GroundedProblemSummary) -> RewriteResult:
        if not self.config.enabled:
            return RewriteResult(
                mode="disabled",
                prompt=None,
                output=self._render_grounded(summary),
            )
        if self.client is None:
            if self.config.missing_client_policy == "skip":
                return RewriteResult(
                    mode="skip",
                    prompt=None,
                    output=self._render_grounded(summary),
                )
            raise RuntimeError(
                "Rewrite is enabled but no compatible Ollama-style rewrite client was provided"
            )
        prompt = build_rewrite_prompt(summary)
        output = self.client.rewrite_markdown(prompt=prompt, summary=summary)
        return RewriteResult(
            mode="client",
            prompt=prompt,
            output=_validate_markdown_output(output, summary),
        )

    def _render_grounded(self, summary: GroundedProblemSummary) -> str:
        lines = [
            f"# Problem {summary.problem_id}",
            "",
            f"Target input: `{summary.target_input}`",
            "",
        ]
        if summary.original_prompt:
            lines.extend(["## Original Prompt", summary.original_prompt, ""])
        for step_summary in summary.step_summaries:
            lines.append(f"## {step_summary.step_id}")
            if step_summary.visible_columns:
                visible_column_text = ", ".join(step_summary.visible_columns)
                lines.append(f"- Public visible columns: {visible_column_text}")
            for observation in step_summary.observations:
                hypothesis_text = "; ".join(observation.hypothesis_summaries) or "none"
                seed_text = ", ".join(observation.seed_ids) or "none"
                lines.append(
                    f"- {observation.claim_id}: {observation.claim_summary} (evidence: {', '.join(observation.evidence_refs)})"
                )
                lines.append(f"  Hypotheses: {hypothesis_text}")
                lines.append(f"  Seed ids: {seed_text}")
                lines.extend(
                    f"  {line}"
                    for line in _observation_range_lines(
                        step_summary, observation.evidence_refs
                    )
                )
            for candidate in step_summary.candidate_summaries:
                candidate_payload = _candidate_payload(
                    step_summary, candidate.candidate_id
                )
                decision_payload = _decision_payload(
                    step_summary, candidate.candidate_id
                )
                lines.append(
                    f"- {candidate.label} `{candidate.expression}`: {candidate.fit_summary}; decision={candidate.decision}/{candidate.decision_basis}"
                )
                lines.append(
                    f"  Observation refs: {', '.join(candidate.observation_refs) or 'none'}"
                )
                lines.append(
                    f"  Candidate refs: {', '.join(candidate.candidate_refs) or 'none'}"
                )
                lines.append(f"  Symbolic relation: {candidate.symbolic_relation}")
                decision_note = decision_payload.get("justification")
                if isinstance(decision_note, str) and decision_note:
                    lines.append(f"  Decision note: {decision_note}")
                evidence_lines = _candidate_evidence_lines(candidate_payload)
                lines.extend(f"  {line}" for line in evidence_lines)
            lines.append(f"- Deduction: {step_summary.deduction_summary.justification}")
            for group in step_summary.deduction_summary.groups:
                lines.append(
                    f"- Group {group['group_id']} ({group['group_basis']}): {', '.join(group['candidate_ids'])}"
                )
                justification = group.get("justification")
                if isinstance(justification, str) and justification:
                    lines.append(f"  Group note: {justification}")
            if step_summary.materialized_columns:
                lines.append(
                    f"- Materialized columns: {', '.join(step_summary.materialized_columns)}"
                )
            for binding in step_summary.materialized_column_bindings:
                lines.append(
                    "- Public binding "
                    f"{binding['column_id']}: {binding['expression']} "
                    f"from {binding['candidate_id']}"
                )
            lines.append("")
        if summary.final_answer_path:
            lines.extend(
                [
                    "## Public Final Path",
                    f"Column: {summary.final_answer_path.get('column_id')}",
                    f"Candidate: {summary.final_answer_path.get('candidate_id')}",
                    f"Expression: {summary.final_answer_path.get('expression')}",
                    "",
                ]
            )
        lines.extend(
            [
                "## Final Answer",
                f"Formula: {summary.final_formula_summary}",
                f"Evaluation: {summary.target_evaluation_summary}",
                f"Answer: {summary.final_answer}",
                "",
                "## Grounded Summary JSON",
                json.dumps(_json_ready(summary), indent=2, sort_keys=True),
            ]
        )
        return "\n".join(lines)


def _json_ready(summary: GroundedProblemSummary) -> dict[str, object]:
    return {
        "problem_id": summary.problem_id,
        "target_input": summary.target_input,
        "original_prompt": summary.original_prompt,
        "step_summaries": [
            {
                "step_id": step_summary.step_id,
                "observations": [
                    {
                        "claim_id": observation.claim_id,
                        "claim_summary": observation.claim_summary,
                        "evidence_refs": observation.evidence_refs,
                        "hypothesis_summaries": observation.hypothesis_summaries,
                        "seed_ids": observation.seed_ids,
                    }
                    for observation in step_summary.observations
                ],
                "candidate_summaries": [
                    {
                        "candidate_id": candidate.candidate_id,
                        "label": candidate.label,
                        "expression": candidate.expression,
                        "observation_refs": candidate.observation_refs,
                        "candidate_refs": candidate.candidate_refs,
                        "matched_rows": candidate.matched_rows,
                        "excluded_rows": candidate.excluded_rows,
                        "fit_summary": candidate.fit_summary,
                        "symbolic_relation": candidate.symbolic_relation,
                        "decision": candidate.decision,
                        "decision_basis": candidate.decision_basis,
                    }
                    for candidate in step_summary.candidate_summaries
                ],
                "deduction_summary": {
                    "materialized_ids": step_summary.deduction_summary.materialized_ids,
                    "rejected_ids": step_summary.deduction_summary.rejected_ids,
                    "group_summaries": step_summary.deduction_summary.group_summaries,
                    "justification": step_summary.deduction_summary.justification,
                    "groups": step_summary.deduction_summary.groups,
                },
                "materialized_columns": step_summary.materialized_columns,
                "materialized_column_bindings": step_summary.materialized_column_bindings,
                "visible_columns": step_summary.visible_columns,
                "observation_output": step_summary.observation_output,
                "candidate_output": step_summary.candidate_output,
                "deduction_output": step_summary.deduction_output,
            }
            for step_summary in summary.step_summaries
        ],
        "final_formula_summary": summary.final_formula_summary,
        "target_evaluation_summary": summary.target_evaluation_summary,
        "final_answer": summary.final_answer,
        "final_answer_path": summary.final_answer_path,
    }


def _candidate_payload(step_summary, candidate_id: str) -> dict[str, object]:
    candidates = step_summary.candidate_output.get("candidates", [])
    if not isinstance(candidates, list):
        return {}
    for candidate in candidates:
        if (
            isinstance(candidate, dict)
            and candidate.get("candidate_id") == candidate_id
        ):
            return candidate
    return {}


def _decision_payload(step_summary, candidate_id: str) -> dict[str, object]:
    decisions = step_summary.deduction_output.get("candidate_decisions", [])
    if not isinstance(decisions, list):
        return {}
    for decision in decisions:
        if isinstance(decision, dict) and decision.get("candidate_id") == candidate_id:
            return decision
    return {}


def _observation_range_lines(step_summary, evidence_refs: list[str]) -> list[str]:
    detectors = step_summary.observation_output.get("detector_records", [])
    if not isinstance(detectors, list):
        return []
    ref_set = set(evidence_refs)
    lines: list[str] = []
    for detector in detectors:
        if not isinstance(detector, dict) or detector.get("pattern_id") not in ref_set:
            continue
        source_range = detector.get("source_range")
        target_range = detector.get("target_range")
        range_parts = []
        if isinstance(source_range, dict):
            range_parts.append(f"IN {_range_label(source_range)}")
        if isinstance(target_range, dict):
            range_parts.append(f"OUT {_range_label(target_range)}")
        if range_parts:
            lines.append(
                f"Bit ranges for {detector['pattern_id']}: " + " -> ".join(range_parts)
            )
    return lines


def _range_label(range_payload: dict[str, object]) -> str:
    bit_labels = range_payload.get("bit_labels")
    machine_slice = range_payload.get("machine_slice")
    if bit_labels and machine_slice:
        return f"{bit_labels} ({machine_slice})"
    if bit_labels:
        return str(bit_labels)
    if machine_slice:
        return str(machine_slice)
    return _compact_json(range_payload)


def _candidate_evidence_lines(candidate: dict[str, object]) -> list[str]:
    if not candidate:
        return []
    lines: list[str] = []
    excluded_rows = candidate.get("excluded_rows")
    if isinstance(excluded_rows, list) and excluded_rows:
        lines.append(f"Exceptions: {', '.join(str(row) for row in excluded_rows)}")
    stable_slices = candidate.get("stable_matching_slices")
    if isinstance(stable_slices, list) and stable_slices:
        slice_labels = [
            str(slice_info.get("bit_label"))
            for slice_info in stable_slices
            if isinstance(slice_info, dict) and slice_info.get("bit_label")
        ]
        if slice_labels:
            lines.append(f"Stable matching slices: {', '.join(slice_labels)}")
    residual_summary = candidate.get("residual_summary")
    if isinstance(residual_summary, dict) and residual_summary:
        lines.append(f"Residual evidence: {_compact_json(residual_summary)}")
    complementarity_summary = candidate.get("complementarity_summary")
    if isinstance(complementarity_summary, dict) and complementarity_summary:
        lines.append(f"Complementarity: {_compact_json(complementarity_summary)}")
    redundancy_summary = candidate.get("redundancy_summary")
    if isinstance(redundancy_summary, dict) and redundancy_summary:
        lines.append(f"Redundancy: {_compact_json(redundancy_summary)}")
    materialization_value_summary = candidate.get("materialization_value_summary")
    if (
        isinstance(materialization_value_summary, dict)
        and materialization_value_summary
    ):
        target_value = materialization_value_summary.get("candidate_target_value")
        if isinstance(target_value, str):
            lines.append(f"Public target-row candidate value: {target_value}")
    return lines


def _compact_json(value: dict[str, object]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _validate_markdown_output(output: str, summary: GroundedProblemSummary) -> str:
    stripped = output.strip()
    if not stripped:
        raise RuntimeError("Rewrite client returned empty output")
    if (stripped.startswith("{") and stripped.endswith("}")) or (
        stripped.startswith("[") and stripped.endswith("]")
    ):
        raise RuntimeError(
            "Rewrite client returned JSON-like output; final rewrite output must be markdown"
        )
    _validate_final_answer_rendering(stripped, summary.final_answer)
    missing_tokens = [
        token for token in _required_public_tokens(summary) if token not in stripped
    ]
    if missing_tokens:
        joined_tokens = ", ".join(missing_tokens[:5])
        raise RuntimeError(
            f"Rewrite client omitted required public ids or decisions: {joined_tokens}"
        )
    if not _candidate_order_is_preserved(stripped, summary):
        raise RuntimeError("Rewrite client changed public candidate ordering")
    return output


def _validate_final_answer_rendering(output: str, final_answer: str) -> None:
    if not final_answer:
        return
    rendered_answers = _rendered_final_answers(output)
    if not rendered_answers:
        raise RuntimeError("Rewrite client omitted the grounded final answer")
    conflicting_answers = [
        answer for answer in rendered_answers if answer != final_answer
    ]
    if conflicting_answers:
        raise RuntimeError("Rewrite client altered the grounded final answer")
    if len(rendered_answers) != 1:
        raise RuntimeError(
            "Rewrite client must render exactly one grounded final answer"
        )


def _rendered_final_answers(output: str) -> list[str]:
    answers: list[str] = []
    answer_line_re = re.compile(
        r"(?im)^\s*(?:#{1,6}\s*)?(?:final\s+)?answer\s*:\s*(.+?)\s*$"
    )
    boxed_re = re.compile(r"\\boxed\{([^{}]+)\}")
    for match in answer_line_re.finditer(output):
        answers.append(_normalize_rendered_answer(match.group(1)))
    for match in boxed_re.finditer(output):
        answers.append(_normalize_rendered_answer(match.group(1)))
    return [answer for answer in answers if answer]


def _normalize_rendered_answer(value: str) -> str:
    return value.strip().strip("`*_ ")


def _required_public_tokens(summary: GroundedProblemSummary) -> list[str]:
    tokens = [summary.problem_id]
    for step_summary in summary.step_summaries:
        tokens.append(step_summary.step_id)
        for observation in step_summary.observations:
            tokens.append(observation.claim_id)
        for candidate in step_summary.candidate_summaries:
            tokens.extend(
                [
                    candidate.candidate_id,
                    candidate.decision,
                    candidate.decision_basis,
                ]
            )
        tokens.extend(step_summary.deduction_summary.materialized_ids)
        tokens.extend(step_summary.deduction_summary.rejected_ids)
        for group in step_summary.deduction_summary.groups:
            group_id = group.get("group_id")
            if isinstance(group_id, str):
                tokens.append(group_id)
    final_candidate_id = summary.final_answer_path.get("candidate_id")
    final_column_id = summary.final_answer_path.get("column_id")
    if isinstance(final_candidate_id, str):
        tokens.append(final_candidate_id)
    if isinstance(final_column_id, str):
        tokens.append(final_column_id)
    return _dedupe_nonempty(tokens)


def _dedupe_nonempty(tokens: list[str]) -> list[str]:
    seen: set[str] = set()
    deduped: list[str] = []
    for token in tokens:
        if token and token not in seen:
            seen.add(token)
            deduped.append(token)
    return deduped


def _candidate_order_is_preserved(output: str, summary: GroundedProblemSummary) -> bool:
    last_position = -1
    for step_summary in summary.step_summaries:
        for candidate in step_summary.candidate_summaries:
            position = output.find(candidate.candidate_id)
            if position < last_position:
                return False
            last_position = position
    return True
