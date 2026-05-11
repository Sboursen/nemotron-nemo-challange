"""Multi-phase generator for procedural CoT traces."""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .candidates import (
    VisibleCandidate,
    build_negative_vocabulary,
    build_visible_candidate_ranking,
    build_visible_frontier,
)
from .dag import build_dag
from .evaluator import Evaluator, _execute_op
from .formula import canonicalize, parse_formula
from .investigation_loader import InvestigationRow, load_investigation_rows
from .llm_client import LLMClient, LLMConfig
from .llm_renderer import render_llm_candidate_packet, render_llm_observation_packet
from .prompts import (
    REASONER_SYSTEM_PROMPT,
    build_candidates_prompt,
    build_compacting_prompt,
    build_deducation_prompt,
    build_observations_prompt,
)
from .validator import (
    ValidationResult,
    validate_candidate_response,
    validate_compacted_response,
    validate_deduction_response,
    validate_observation_response,
)

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEDULER_POOL_SIZE = 8
LLM_CANDIDATE_LIMIT = 4
HARD_MAX_SHOWN = 6


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ObservationFields(_StrictModel):
    pattern_definitions: list[dict[str, str]] = Field(min_length=1)
    current_trace_patterns: str
    diff_patterns: str
    cross_column_relationships: str
    row_exceptions: str
    next_operation_hypothesis: str


class ObservationResponse(_StrictModel):
    observations: ObservationFields


class CandidateEvaluation(_StrictModel):
    label: str
    support: Literal["strong", "medium", "weak"]
    fit: str


class CandidateResponse(_StrictModel):
    candidates: list[CandidateEvaluation] = Field(min_length=1)


class DeductionResponse(_StrictModel):
    deduction: str
    chosen: str


@dataclass
class GeneratorConfig:
    llm_config: LLMConfig | None = None


@dataclass
class GenerationStepRecord:
    step_number: int
    step_label: str
    step_expression: str
    preferred_label: str
    preferred_expression: str
    observation_response: dict | str | None
    candidate_response: dict | str | None
    deduction_response: dict | str | None
    compacted_response: dict | str | None
    scheduler_diagnostics: dict[str, object] = field(default_factory=dict)
    selected_pattern_summaries: list[str] = field(default_factory=list)


@dataclass
class GenerationResult:
    problem_id: str
    success: bool
    cot: str | None = None
    error: str | None = None
    steps: list[GenerationStepRecord] = field(default_factory=list)


def _evaluate_dag_nodes(dag: list, evaluator: Evaluator, in_arr: list[str]) -> None:
    for node in dag:
        if node.operator is None:
            continue
        dep_values = []
        for dep_id in node.dependencies:
            dep_node = dag[dep_id]
            if dep_node.operator is None:
                dep_values.append(evaluator.state.get(dep_node.label, ["?"] * len(in_arr)))
            else:
                dep_values.append(evaluator.state.get(f"_node_{dep_id}", ["?"] * len(in_arr)))

        valid_indices = [
            i for i in range(len(in_arr)) if not any(dv[i] == "?" for dv in dep_values)
        ]
        if valid_indices:
            valid_dep_values = [[dv[i] for i in valid_indices] for dv in dep_values]
            valid_results = _execute_op(node.operator, node.amount, valid_dep_values)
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


def _close_score(a: int, b: int) -> bool:
    if a == b:
        return True
    gap = abs(a - b)
    return gap <= max(1, a // 100)


def _build_competitor_set(
    *,
    preferred: VisibleCandidate,
    positive_candidates: list[VisibleCandidate],
    visible_frontier: list[VisibleCandidate],
) -> list[VisibleCandidate]:
    shown: list[VisibleCandidate] = []
    seen: set[str] = set()

    def add(candidate: VisibleCandidate) -> None:
        if candidate.expression in seen or len(shown) >= HARD_MAX_SHOWN:
            return
        shown.append(candidate)
        seen.add(candidate.expression)

    add(preferred)
    for candidate in positive_candidates[: max(0, LLM_CANDIDATE_LIMIT - 1)]:
        add(candidate)

    vocabulary = build_negative_vocabulary(
        available_values={candidate.expression: candidate.values for candidate in visible_frontier},
        exclude_expressions=seen,
        exclude_labels={candidate.label for candidate in shown},
    )
    competitor_labels: list[str] = []
    if preferred.label.startswith("SHL_"):
        competitor_labels.extend([preferred.label.replace("SHL_", "ROTL_"), f"NOT_{preferred.label}"])
    if preferred.label.startswith("SHR_"):
        competitor_labels.extend([preferred.label.replace("SHR_", "ROTR_"), f"NOT_{preferred.label}"])
    if preferred.label.startswith("ROTL_"):
        competitor_labels.extend([preferred.label.replace("ROTL_", "SHL_"), f"NOT_{preferred.label}"])
    if preferred.label.startswith("ROTR_"):
        competitor_labels.extend([preferred.label.replace("ROTR_", "SHR_"), f"NOT_{preferred.label}"])

    for label in competitor_labels:
        match = next((candidate for candidate in vocabulary if candidate.label == label), None)
        if match is not None:
            add(match)

    for candidate in positive_candidates[LLM_CANDIDATE_LIMIT - 1 :]:
        add(candidate)
    return shown


def _parse_or_keep_raw(
    raw_text: str,
    validation: ValidationResult,
) -> dict | str:
    return validation.parsed_json if validation.is_valid and validation.parsed_json is not None else raw_text


def _trim_step_heading(packet: str) -> str:
    lines = packet.splitlines()
    if lines and lines[0].startswith("### Step "):
        lines = lines[1:]
        if lines and not lines[0].strip():
            lines = lines[1:]
    return "\n".join(lines).strip()


def _render_compacted_dict_as_markdown(compacted: dict[str, object]) -> str:
    observations = compacted.get("observations")
    candidates = compacted.get("candidates")
    deduction = compacted.get("deduction")
    chosen = compacted.get("chosen")
    if not isinstance(observations, dict) or not isinstance(candidates, list):
        return json.dumps(compacted, indent=2)

    sections = ["#### Observations"]
    pattern_definitions = observations.get("pattern_definitions")
    if isinstance(pattern_definitions, list) and pattern_definitions:
        sections.append("**Pattern definitions**")
        for pattern in pattern_definitions:
            if not isinstance(pattern, dict):
                continue
            pattern_name = str(pattern.get("pattern", "")).strip()
            definition = str(pattern.get("definition", "")).strip()
            if pattern_name and definition:
                sections.append(f"- **{pattern_name}:** {definition}")
    for title, key in [
        ("Current trace patterns", "current_trace_patterns"),
        ("Diff patterns", "diff_patterns"),
        ("Cross-column relationships", "cross_column_relationships"),
        ("Row exceptions", "row_exceptions"),
        ("Next operation hypothesis", "next_operation_hypothesis"),
    ]:
        value = observations.get(key)
        if isinstance(value, str) and value.strip():
            sections.append(f"- **{title}:** {value.strip()}")

    sections.append("#### Candidate Evaluations")
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        label = str(candidate.get("label", "")).strip()
        support = str(candidate.get("support", "")).strip()
        fit = str(candidate.get("fit", "")).strip()
        if label and support and fit:
            sections.append(f"- `{label}` (`{support}`): {fit}")

    if isinstance(deduction, str) and deduction.strip():
        sections.append("#### Deduction")
        sections.append(deduction.strip())

    if isinstance(chosen, str) and chosen.strip():
        sections.append("#### Chosen Candidate")
        sections.append(f"`{chosen.strip()}`")
    return "\n\n".join(sections)


def _format_compacted_for_cot(compacted: dict | str) -> str:
    if isinstance(compacted, dict):
        return _render_compacted_dict_as_markdown(compacted)
    stripped = compacted.strip()
    if not stripped:
        return stripped
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        return stripped
    if isinstance(parsed, dict):
        return _render_compacted_dict_as_markdown(parsed)
    return stripped


def _render_step_cot_section(
    *,
    step_heading: str,
    observation_packet: str,
    candidate_packet: str,
    compacted_payload: dict | str | None,
    preferred_label: str,
    is_terminal_step: bool,
) -> str:
    sections = [f"### {step_heading}", _trim_step_heading(observation_packet), _trim_step_heading(candidate_packet)]
    if compacted_payload is not None:
        sections.append(_format_compacted_for_cot(compacted_payload))
    elif is_terminal_step:
        sections.append("#### Deduction")
        sections.append(
            f"Terminal step selected by the scheduler. No compacting call was run for this final step, so the visible trace and candidate tables above are the canonical record for `{preferred_label}`."
        )
        sections.append("#### Chosen Candidate")
        sections.append(f"`{preferred_label}`")
    return "\n\n".join(section for section in sections if section)


def generate_cot_v2(
    row: InvestigationRow,
    config: GeneratorConfig,
    *,
    client: LLMClient | None = None,
) -> GenerationResult:
    try:
        formula = parse_formula(row.chosen_formula)
    except ValueError as exc:
        return GenerationResult(problem_id=row.id, success=False, error=f"Formula parse error: {exc}")

    in_arr = [example["input_value"] for example in row.examples] + [row.target]
    out_arr = [example["output_value"] for example in row.examples] + ["?"]
    evaluator = Evaluator(in_arr)
    evaluator.state["OUT"] = out_arr

    try:
        result = evaluator.evaluate_formula(formula)
    except Exception as exc:
        return GenerationResult(problem_id=row.id, success=False, error=f"Evaluation error: {exc}")

    dag = build_dag(formula)
    _evaluate_dag_nodes(dag, evaluator, in_arr)

    example_count = len(row.examples)
    processed_node_ids = {node.node_id for node in dag if node.operator is None}
    materialized_expressions: set[str] = set()
    previous_steps: dict[str, list[str]] = {}
    previous_step_expressions: dict[str, str] = {}
    cot_sections: list[str] = []
    step_records: list[GenerationStepRecord] = []
    step_num = 0

    while True:
        visible_frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=evaluator.state,
            processed_node_ids=processed_node_ids,
            materialized_expressions=materialized_expressions,
        )
        if not visible_frontier:
            break

        ranking = build_visible_candidate_ranking(
            visible_candidates=visible_frontier[:SCHEDULER_POOL_SIZE],
            out_values=out_arr,
            previous_steps=previous_steps,
            example_count=example_count,
        )
        preferred_visible = ranking.preferred.candidate
        positives = [entry.candidate for entry in ranking.positives]
        next_processed_node_ids = processed_node_ids | set(preferred_visible.consumed_node_ids)
        next_materialized_expressions = materialized_expressions | {preferred_visible.expression}
        is_final_step = not build_visible_frontier(
            dag=dag,
            evaluator_state=evaluator.state,
            processed_node_ids=next_processed_node_ids,
            materialized_expressions=next_materialized_expressions,
        )

        step_num += 1
        step_letter = chr(64 + step_num)
        step_label = f"Step {step_letter}"
        shown_candidates = _build_competitor_set(
            preferred=preferred_visible,
            positive_candidates=positives,
            visible_frontier=visible_frontier,
        )

        observation_packet = render_llm_observation_packet(
            step_number=step_num,
            step_label=step_label,
            in_values=in_arr,
            out_values=out_arr,
            previous_steps=previous_steps,
            example_count=example_count,
        )
        candidate_packet = render_llm_candidate_packet(
            step_number=step_num,
            step_label=step_label,
            shown_candidates=shown_candidates,
            in_values=in_arr,
            out_values=out_arr,
            previous_steps=previous_steps,
            previous_step_expressions=previous_step_expressions,
            example_count=example_count,
        )

        observation_payload: dict | str | None = None
        candidate_payload: dict | str | None = None
        deduction_payload: dict | str | None = None
        compacted_payload: dict | str | None = None

        should_run_llm = client is not None and (not is_final_step or step_num == 1)
        if should_run_llm:
            try:
                observation_prompt = build_observations_prompt(
                    observation_packet,
                    step_label,
                    preferred_visible.expression,
                )
                observation_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=observation_prompt,
                    format=ObservationResponse.model_json_schema(),
                )
                observation_validation = validate_observation_response(observation_response.content)
                observation_payload = _parse_or_keep_raw(
                    observation_response.content,
                    observation_validation,
                )

                candidate_prompt = build_candidates_prompt(
                    json.dumps(observation_payload, indent=2)
                    if isinstance(observation_payload, dict)
                    else str(observation_payload),
                    candidate_packet,
                    step_label,
                    preferred_visible.expression,
                )
                candidate_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=candidate_prompt,
                    format=CandidateResponse.model_json_schema(),
                )
                candidate_validation = validate_candidate_response(candidate_response.content)
                candidate_payload = _parse_or_keep_raw(
                    candidate_response.content,
                    candidate_validation,
                )

                deduction_prompt = build_deducation_prompt(
                    json.dumps(observation_payload, indent=2)
                    if isinstance(observation_payload, dict)
                    else str(observation_payload),
                    json.dumps(candidate_payload, indent=2)
                    if isinstance(candidate_payload, dict)
                    else str(candidate_payload),
                    candidate_packet,
                    preferred_visible.label,
                    preferred_visible.expression,
                )
                deduction_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=deduction_prompt,
                    format=DeductionResponse.model_json_schema(),
                )
                deduction_validation = validate_deduction_response(deduction_response.content)
                deduction_payload = _parse_or_keep_raw(
                    deduction_response.content,
                    deduction_validation,
                )

                compacting_prompt = build_compacting_prompt(
                    json.dumps(observation_payload, indent=2)
                    if isinstance(observation_payload, dict)
                    else str(observation_payload),
                    json.dumps(candidate_payload, indent=2)
                    if isinstance(candidate_payload, dict)
                    else str(candidate_payload),
                    json.dumps(deduction_payload, indent=2)
                    if isinstance(deduction_payload, dict)
                    else str(deduction_payload),
                )
                compacted_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=compacting_prompt,
                )
                compacted_validation = validate_compacted_response(compacted_response.content)
                compacted_payload = _parse_or_keep_raw(
                    compacted_response.content,
                    compacted_validation,
                )
            except Exception as exc:
                return GenerationResult(
                    problem_id=row.id,
                    success=False,
                    error=f"Step {step_num} LLM error: {exc}",
                )

        cot_sections.append(
            _render_step_cot_section(
                step_heading=step_label,
                observation_packet=observation_packet,
                candidate_packet=candidate_packet,
                compacted_payload=compacted_payload,
                preferred_label=preferred_visible.label,
                is_terminal_step=is_final_step,
            )
        )

        step_records.append(
            GenerationStepRecord(
                step_number=step_num,
                step_label=step_label,
                step_expression=preferred_visible.expression,
                preferred_label=preferred_visible.label,
                preferred_expression=preferred_visible.expression,
                observation_response=observation_payload,
                candidate_response=candidate_payload,
                deduction_response=deduction_payload,
                compacted_response=compacted_payload,
                scheduler_diagnostics={
                    "packed_score": ranking.preferred.packed_score,
                    "score_vector": list(ranking.preferred.score_vector),
                    "close_top_scores": bool(
                        ranking.positives
                        and _close_score(
                            ranking.preferred.packed_score,
                            ranking.positives[0].packed_score,
                        )
                    ),
                },
                selected_pattern_summaries=[],
            )
        )

        previous_steps[step_label] = preferred_visible.values
        previous_step_expressions[step_label] = preferred_visible.expression
        processed_node_ids.update(preferred_visible.consumed_node_ids)
        materialized_expressions.add(preferred_visible.expression)

    canonical = canonicalize(formula)
    target_result = result[-1] if result else "?"
    cot_sections.append(f"### Final Formula\n```text\nout = {canonical}\n```")
    cot_sections.append(f"### Target Answer\n\\boxed{{{target_result}}}")
    return GenerationResult(
        problem_id=row.id,
        success=True,
        cot="\n\n".join(cot_sections),
        steps=step_records,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate CoT traces (v2)")
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--model", type=str, default="gemma4:31b-cloud")
    parser.add_argument("--id", type=str, help="Specific problem ID")
    parser.add_argument("--base-url", type=str, default="http://localhost:11434/v1")
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = (
        REPO_ROOT
        / "references"
        / "tonghuikang"
        / "ollama_procedural"
        / ".tmp"
        / "ollama-procedural-v2"
        / timestamp
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    problems_with_cot_file = out_dir / "problems_with_cot.jsonl"
    all_llm_responses_file = out_dir / "all_llm_responses.jsonl"

    rows = load_investigation_rows()
    if args.id:
        rows = [row for row in rows if row.id == args.id]
        if not rows:
            print(f"Problem ID {args.id} not found.")
            return
    else:
        rows = rows[: args.limit]

    llm_config = LLMConfig(model=args.model, base_url=args.base_url)
    client = LLMClient(llm_config)
    config = GeneratorConfig(llm_config=llm_config)

    print(f"Processing {len(rows)} problems...")
    with problems_with_cot_file.open("w", encoding="utf-8") as problems_file, all_llm_responses_file.open(
        "w", encoding="utf-8"
    ) as responses_file:
        for row in rows:
            print(f"  {row.id}...", end=" ")
            result = generate_cot_v2(row, config, client=client)
            if not result.success:
                print(f"FAILED: {result.error}")
                problems_file.write(json.dumps({"id": row.id, "error": result.error}) + "\n")
                continue

            print("OK")
            (out_dir / f"cot_{row.id}.md").write_text(result.cot or "", encoding="utf-8")
            phase_md: list[str] = []
            for step in result.steps:
                phase_md.append(f"## {step.step_label}")
                phase_md.append("### Observation Response")
                phase_md.append("```json")
                phase_md.append(json.dumps(step.observation_response, indent=2))
                phase_md.append("```")
                phase_md.append("### Candidate Response")
                phase_md.append("```json")
                phase_md.append(json.dumps(step.candidate_response, indent=2))
                phase_md.append("```")
                phase_md.append("### Deduction Response")
                phase_md.append("```json")
                phase_md.append(json.dumps(step.deduction_response, indent=2))
                phase_md.append("```")
                if step.compacted_response is not None:
                    phase_md.append("### Compacted Response")
                    phase_md.append(str(step.compacted_response).strip())
            (out_dir / f"phase_responses_{row.id}.md").write_text("\n".join(phase_md), encoding="utf-8")

            problems_file.write(
                json.dumps(
                    {
                        "id": row.id,
                        "procedural_cot": result.cot,
                        "gold_answer": row.gold_answer,
                    }
                )
                + "\n"
            )
            responses_file.write(
                json.dumps(
                    {
                        "id": row.id,
                        "steps": [asdict(step) for step in result.steps],
                    }
                )
                + "\n"
            )


if __name__ == "__main__":
    main()
