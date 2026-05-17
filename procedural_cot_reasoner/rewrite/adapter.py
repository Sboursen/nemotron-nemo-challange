"""Toggleable rewrite adapter over grounded summaries.

Consumes GroundedProblemSummary and optionally polishes it via an LLM client.
When rewrite is disabled or no client is provided, returns the grounded
output unmodified.

The rewrite adapter never changes phase decisions — it only polishes prose.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..contracts.schemas import GroundedProblemSummary


@dataclass
class RewriteConfig:
    """Configuration for the rewrite adapter."""

    enabled: bool = True
    max_tokens: int = 2048
    temperature: float = 0.3


class RewriteAdapter:
    """Toggleable rewrite adapter.

    If enabled and a client is provided, rewrites grounded summaries
    for narrative polish. Otherwise returns grounded output as-is.
    """

    def __init__(
        self,
        config: RewriteConfig | None = None,
        client=None,
    ):
        self.config = config or RewriteConfig()
        self.client = client

    def rewrite(
        self,
        summary: GroundedProblemSummary,
    ) -> str:
        """Rewrite a grounded problem summary into final CoT text.

        Returns the grounded output as-is if rewrite is disabled or
        no client is available.
        """
        if not self.config.enabled or self.client is None:
            return self._render_grounded(summary)

        # With a real client, would call LLM here.
        # For v1, this is a passthrough stub.
        return self._render_grounded(summary)

    def _render_grounded(self, summary: GroundedProblemSummary) -> str:
        """Render a grounded summary as deterministic text."""
        lines: list[str] = []
        lines.append(f"Problem: {summary.problem_id}")
        lines.append(f"Target input: {summary.target_input}")
        lines.append("")

        for step_summary in summary.step_summaries:
            lines.append(f"## {step_summary.step_id}")
            lines.append("")

            # Observations
            for obs in step_summary.observations:
                lines.append(f"**{obs.claim_id}**: {obs.claim_summary}")
                for hyp_text in obs.hypothesis_summaries:
                    lines.append(f"  - {hyp_text}")
                if obs.seed_ids:
                    lines.append(f"  Seeds: {', '.join(obs.seed_ids)}")
            lines.append("")

            # Candidates
            for cs in step_summary.candidate_summaries:
                status = (
                    "✓ materialized" if cs.decision == "materialize" else "✗ rejected"
                )
                lines.append(
                    f"**{cs.label}** ({cs.expression}): {cs.fit_summary} [{status}]"
                )
            lines.append("")

            # Deduction
            lines.append(f"Deduction: {step_summary.deduction_summary.justification}")
            if step_summary.materialized_columns:
                lines.append(
                    f"Materialized columns: {', '.join(step_summary.materialized_columns)}"
                )
            lines.append("")

        # Final
        lines.append("## Final Answer")
        lines.append(f"Formula: {summary.final_formula_summary}")
        lines.append(f"Evaluation: {summary.target_evaluation_summary}")
        lines.append(f"Answer: {summary.final_answer}")

        return "\n".join(lines)
