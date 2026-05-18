"""Grounded-summary rewrite adapter."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Literal

from ..contracts.schemas import GroundedProblemSummary
from .prompts import build_rewrite_prompt


RewriteMode = Literal["disabled", "skip", "client"]


@dataclass
class RewriteConfig:
    enabled: bool = True
    missing_client_policy: Literal["error", "skip"] = "error"
    max_tokens: int = 2048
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
            output=_validate_markdown_output(output),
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
            for observation in step_summary.observations:
                hypothesis_text = "; ".join(observation.hypothesis_summaries) or "none"
                seed_text = ", ".join(observation.seed_ids) or "none"
                lines.append(
                    f"- {observation.claim_id}: {observation.claim_summary} (evidence: {', '.join(observation.evidence_refs)})"
                )
                lines.append(f"  Hypotheses: {hypothesis_text}")
                lines.append(f"  Seed ids: {seed_text}")
            for candidate in step_summary.candidate_summaries:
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
            lines.append(f"- Deduction: {step_summary.deduction_summary.justification}")
            for group in step_summary.deduction_summary.groups:
                lines.append(
                    f"- Group {group['group_id']} ({group['group_basis']}): {', '.join(group['candidate_ids'])}"
                )
            if step_summary.materialized_columns:
                lines.append(
                    f"- Materialized columns: {', '.join(step_summary.materialized_columns)}"
                )
            lines.append("")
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
            }
            for step_summary in summary.step_summaries
        ],
        "final_formula_summary": summary.final_formula_summary,
        "target_evaluation_summary": summary.target_evaluation_summary,
        "final_answer": summary.final_answer,
    }


def _validate_markdown_output(output: str) -> str:
    stripped = output.strip()
    if not stripped:
        raise RuntimeError("Rewrite client returned empty output")
    if (stripped.startswith("{") and stripped.endswith("}")) or (
        stripped.startswith("[") and stripped.endswith("]")
    ):
        raise RuntimeError(
            "Rewrite client returned JSON-like output; final rewrite output must be markdown"
        )
    return output
