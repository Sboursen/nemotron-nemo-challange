"""Compatibility wrappers for LLM-facing packet rendering."""

from __future__ import annotations

from .candidates import VisibleCandidate
from .pattern_engine import extract_patterns, render_pattern_summaries
from .renderer import render_candidate_packet, render_observation_packet


def render_llm_observation_packet(
    *,
    step_number: int,
    step_label: str,
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    example_count: int,
) -> str:
    return render_observation_packet(
        step_number=step_number,
        step_label=step_label,
        in_values=in_values,
        out_values=out_values,
        previous_steps=previous_steps,
        example_count=example_count,
    )


def render_llm_candidate_packet(
    *,
    step_number: int,
    step_label: str,
    shown_candidates: list[VisibleCandidate],
    in_values: list[str],
    out_values: list[str],
    previous_steps: dict[str, list[str]],
    previous_step_expressions: dict[str, str],
    example_count: int,
) -> str:
    return render_candidate_packet(
        step_number=step_number,
        step_label=step_label,
        shown_candidates=shown_candidates,
        in_values=in_values,
        out_values=out_values,
        previous_steps=previous_steps,
        previous_step_expressions=previous_step_expressions,
        example_count=example_count,
    )


def summarize_patterns(columns: dict[str, list[str]], *, example_count: int) -> list[str]:
    return render_pattern_summaries(
        extract_patterns(columns, example_count=example_count),
        limit=6,
    )
