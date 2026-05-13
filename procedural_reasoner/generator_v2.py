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
from .cot_renderer import FinalCotStep, render_final_cot
from .dag import build_dag
from .evidence import TraceSnapshot, build_trace_snapshot
from .evaluator import Evaluator, _execute_op
from .formula import parse_formula
from .investigation_loader import InvestigationRow, load_investigation_rows
from .llm_client import LLMClient, LLMConfig
from .pattern_engine import extract_patterns, render_pattern_summaries, select_patterns
from .prompts import (
    REASONER_SYSTEM_PROMPT,
    build_candidates_prompt,
    build_compacting_prompt,
    build_deduction_prompt,
    build_observations_prompt,
)
from .validator import (
    ValidationResult,
    validate_candidate_response,
    validate_compacted_response,
    validate_deduction_response,
    validate_observation_response,
)
from .renderer import (
    render_candidate_packet_from_records,
    render_observation_packet_from_record,
)
from .step_state import (
    CandidateEvaluationRecord,
    CandidateRecord,
    CompactionRecord,
    DeductionRecord,
    ObservationRecord,
    StepIdentity,
    build_candidate_record,
    build_step_identity,
    parse_compaction_record,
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
    current_operation_hypothesis: str


class ObservationResponse(_StrictModel):
    observations: ObservationFields


class CandidateEvaluation(_StrictModel):
    label: str
    expression: str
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
    step_display_label: str
    step_expression: str
    step_values: tuple[str, ...]
    preferred_label: str
    preferred_expression: str
    step_identity: StepIdentity
    trace_snapshot: TraceSnapshot
    shown_candidates: list[CandidateRecord] = field(default_factory=list)
    observation_record: ObservationRecord | None = None
    candidate_evaluations: list[CandidateEvaluationRecord] = field(default_factory=list)
    deduction_record: DeductionRecord | None = None
    compaction_record: CompactionRecord | None = None
    observation_prompt: str | None = None
    candidate_prompt: str | None = None
    deduction_prompt: str | None = None
    compaction_prompt: str | None = None
    observation_raw_response: str | None = None
    candidate_raw_response: str | None = None
    deduction_raw_response: str | None = None
    compaction_raw_response: str | None = None
    observation_response: dict | str | None = None
    candidate_response: dict | str | None = None
    deduction_response: dict | str | None = None
    compacted_response: dict | str | None = None
    scheduler_diagnostics: dict[str, object] = field(default_factory=dict)
    selected_pattern_summaries: list[str] = field(default_factory=list)


@dataclass
class GenerationResult:
    problem_id: str
    success: bool
    cot: str | None = None
    error: str | None = None
    failure_context: dict[str, object] | None = None
    steps: list[GenerationStepRecord] = field(default_factory=list)


def _evaluate_dag_nodes(dag: list, evaluator: Evaluator, in_arr: list[str]) -> None:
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
        available_values={
            candidate.expression: candidate.values for candidate in visible_frontier
        },
        exclude_expressions=seen,
    )
    competitor_labels: list[str] = []
    if preferred.label.startswith("SHL_"):
        competitor_labels.extend(
            [preferred.label.replace("SHL_", "ROTL_"), f"NOT_{preferred.label}"]
        )
    if preferred.label.startswith("SHR_"):
        competitor_labels.extend(
            [preferred.label.replace("SHR_", "ROTR_"), f"NOT_{preferred.label}"]
        )
    if preferred.label.startswith("ROTL_"):
        competitor_labels.extend(
            [preferred.label.replace("ROTL_", "SHL_"), f"NOT_{preferred.label}"]
        )
    if preferred.label.startswith("ROTR_"):
        competitor_labels.extend(
            [preferred.label.replace("ROTR_", "SHR_"), f"NOT_{preferred.label}"]
        )

    for label in competitor_labels:
        match = next(
            (candidate for candidate in vocabulary if candidate.label == label), None
        )
        if match is not None:
            add(match)

    for candidate in positive_candidates[LLM_CANDIDATE_LIMIT - 1 :]:
        add(candidate)
    return shown


def _parse_or_keep_raw(
    raw_text: str,
    validation: ValidationResult,
) -> dict | str:
    return (
        validation.parsed_json
        if validation.is_valid and validation.parsed_json is not None
        else raw_text
    )


def _require_valid_response(phase_name: str, validation: ValidationResult) -> None:
    if validation.is_valid:
        return
    raise ValueError(f"{phase_name} validation failed: {validation.error}")


def _build_observation_record(
    *,
    step_identity: StepIdentity,
    trace_snapshot: TraceSnapshot,
    preferred_expression: str,
) -> ObservationRecord:
    patterns = select_patterns(
        extract_patterns(
            {
                column.key: list(column.values)
                for column in [
                    *trace_snapshot.visible_columns,
                    *trace_snapshot.diff_columns,
                ]
            },
            example_count=trace_snapshot.example_count,
        ),
        target_column="OUT",
    )
    return ObservationRecord(
        step=step_identity,
        target_expression=preferred_expression,
        trace_snapshot=trace_snapshot,
        pattern_summaries=tuple(render_pattern_summaries(patterns)),
    )


def _build_candidate_evaluations(
    payload: dict | str | None,
) -> list[CandidateEvaluationRecord]:
    if not isinstance(payload, dict):
        return []
    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        return []
    records: list[CandidateEvaluationRecord] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        label = candidate.get("label")
        expression = candidate.get("expression")
        support = candidate.get("support")
        fit = candidate.get("fit")
        if all(isinstance(value, str) for value in (label, expression, support, fit)):
            records.append(
                CandidateEvaluationRecord(
                    label=label,
                    expression=expression,
                    support=support,
                    fit=fit,
                )
            )
    return records


def _build_deduction_record(payload: dict | str | None) -> DeductionRecord | None:
    if not isinstance(payload, dict):
        return None
    deduction = payload.get("deduction")
    chosen = payload.get("chosen")
    if isinstance(deduction, str) and isinstance(chosen, str):
        return DeductionRecord(deduction=deduction, chosen_expression=chosen)
    return None


def _build_compaction_record(
    payload: dict | str | None,
    *,
    expected_chosen_expression: str,
) -> CompactionRecord | None:
    if not isinstance(payload, str):
        return None
    return parse_compaction_record(
        payload,
        expected_chosen_expression=expected_chosen_expression,
    )


def _build_failure_result(
    *,
    problem_id: str,
    error: str,
    steps: list[GenerationStepRecord],
    step_number: int | None = None,
    phase: str | None = None,
    exc: Exception | None = None,
) -> GenerationResult:
    failure_context: dict[str, object] | None = None
    if step_number is not None and phase is not None and exc is not None:
        failure_context = {
            "step_number": step_number,
            "phase": phase,
            "error_type": type(exc).__name__,
            "message": str(exc),
        }
    return GenerationResult(
        problem_id=problem_id,
        success=False,
        error=error,
        failure_context=failure_context,
        steps=steps,
    )


def _write_text_artifact(path: Path, text: str | None) -> None:
    if text is None:
        return
    path.write_text(text, encoding="utf-8")


def _semantic_step_payload(step: GenerationStepRecord) -> dict[str, object]:
    payload = asdict(step)
    for key in (
        "observation_prompt",
        "candidate_prompt",
        "deduction_prompt",
        "compaction_prompt",
        "observation_raw_response",
        "candidate_raw_response",
        "deduction_raw_response",
        "compaction_raw_response",
    ):
        payload.pop(key, None)
    return payload


def write_problem_artifacts(
    run_dir: Path,
    row: InvestigationRow,
    result: GenerationResult,
) -> Path:
    problem_dir = run_dir / row.id
    problem_dir.mkdir(parents=True, exist_ok=True)

    result_payload = {
        "problem_id": result.problem_id,
        "success": result.success,
        "error": result.error,
        "failure_context": result.failure_context,
        "step_count": len(result.steps),
        "target": row.target,
        "gold_answer": row.gold_answer,
        "chosen_formula": row.chosen_formula,
    }
    (problem_dir / "result.json").write_text(
        json.dumps(result_payload, indent=2), encoding="utf-8"
    )

    if result.cot is not None:
        (problem_dir / "cot.md").write_text(result.cot, encoding="utf-8")

    if not result.success:
        (problem_dir / "error.json").write_text(
            json.dumps(
                {
                    "problem_id": row.id,
                    "error": result.error,
                    "failure_context": result.failure_context,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    for step in result.steps:
        step_dir = problem_dir / f"step_{step.step_number:02d}_{step.step_label}"
        step_dir.mkdir(parents=True, exist_ok=True)
        (step_dir / "semantic_state.json").write_text(
            json.dumps(_semantic_step_payload(step), indent=2), encoding="utf-8"
        )
        if step.compaction_record is not None:
            (step_dir / "compaction_record.json").write_text(
                json.dumps(asdict(step.compaction_record), indent=2), encoding="utf-8"
            )

        _write_text_artifact(step_dir / "observation_prompt.md", step.observation_prompt)
        _write_text_artifact(
            step_dir / "observation_response.txt", step.observation_raw_response
        )
        _write_text_artifact(step_dir / "candidate_prompt.md", step.candidate_prompt)
        _write_text_artifact(
            step_dir / "candidate_response.txt", step.candidate_raw_response
        )
        _write_text_artifact(step_dir / "deduction_prompt.md", step.deduction_prompt)
        _write_text_artifact(
            step_dir / "deduction_response.txt", step.deduction_raw_response
        )
        _write_text_artifact(step_dir / "compaction_prompt.md", step.compaction_prompt)
        _write_text_artifact(
            step_dir / "compaction_response.md", step.compaction_raw_response
        )

    return problem_dir


def generate_cot_v2(
    row: InvestigationRow,
    config: GeneratorConfig,
    *,
    client: LLMClient | None = None,
) -> GenerationResult:
    try:
        formula = parse_formula(row.chosen_formula)
    except ValueError as exc:
        return _build_failure_result(
            problem_id=row.id,
            error=f"Formula parse error: {exc}",
            steps=[],
        )

    in_arr = [example["input_value"] for example in row.examples] + [row.target]
    out_arr = [example["output_value"] for example in row.examples] + ["?"]
    evaluator = Evaluator(in_arr)
    evaluator.state["OUT"] = out_arr

    try:
        result = evaluator.evaluate_formula(formula)
    except Exception as exc:
        return _build_failure_result(
            problem_id=row.id,
            error=f"Evaluation error: {exc}",
            steps=[],
        )

    dag = build_dag(formula)
    _evaluate_dag_nodes(dag, evaluator, in_arr)

    example_count = len(row.examples)
    processed_node_ids = {node.node_id for node in dag if node.operator is None}
    materialized_expressions: set[str] = set()
    materialized_expression_tokens: dict[str, str] = {}
    previous_steps: dict[str, list[str]] = {}
    step_records: list[GenerationStepRecord] = []
    step_num = 0

    while True:
        visible_frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=evaluator.state,
            processed_node_ids=processed_node_ids,
            materialized_expressions=materialized_expressions,
            materialized_expression_tokens=materialized_expression_tokens,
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
        step_num += 1
        step_identity = build_step_identity(step_num)
        next_processed_node_ids = processed_node_ids | set(
            preferred_visible.consumed_node_ids
        )
        next_materialized_expressions = materialized_expressions | {
            preferred_visible.raw_expression
        }
        is_final_step = not build_visible_frontier(
            dag=dag,
            evaluator_state=evaluator.state,
            processed_node_ids=next_processed_node_ids,
            materialized_expressions=next_materialized_expressions,
            materialized_expression_tokens={
                **materialized_expression_tokens,
                preferred_visible.raw_expression: step_identity.token,
            },
        )

        preferred_candidate_record = build_candidate_record(preferred_visible)
        shown_candidates = _build_competitor_set(
            preferred=preferred_visible,
            positive_candidates=positives,
            visible_frontier=visible_frontier,
        )
        shown_candidate_records = [
            build_candidate_record(candidate) for candidate in shown_candidates
        ]
        trace_snapshot = build_trace_snapshot(
            step_identity,
            in_values=in_arr,
            out_values=out_arr,
            previous_steps=previous_steps,
            example_count=example_count,
        )
        observation_record = _build_observation_record(
            step_identity=step_identity,
            trace_snapshot=trace_snapshot,
            preferred_expression=preferred_visible.expression,
        )

        observation_packet = render_observation_packet_from_record(
            observation_record,
        )
        candidate_packet = render_candidate_packet_from_records(
            step_token=step_identity.token,
            target_expression=preferred_visible.expression,
            shown_candidates=shown_candidate_records,
            in_values=in_arr,
            out_values=out_arr,
            previous_steps=previous_steps,
            example_count=example_count,
        )
        shown_candidate_pairs = [
            (candidate.label, candidate.expression) for candidate in shown_candidates
        ]
        shown_candidate_expressions = {
            expression for _, expression in shown_candidate_pairs
        }

        observation_payload: dict | str | None = None
        candidate_payload: dict | str | None = None
        deduction_payload: dict | str | None = None
        compacted_payload: dict | str | None = None

        step_record = GenerationStepRecord(
            step_number=step_num,
            step_label=step_identity.token,
            step_display_label=step_identity.display_label,
            step_expression=preferred_visible.expression,
            step_values=preferred_candidate_record.values,
            preferred_label=preferred_visible.label,
            preferred_expression=preferred_visible.expression,
            step_identity=step_identity,
            trace_snapshot=trace_snapshot,
            shown_candidates=shown_candidate_records,
            observation_record=observation_record,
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
        step_records.append(step_record)

        should_run_llm = client is not None and (not is_final_step or step_num == 1)
        if should_run_llm:
            active_phase = "observation"
            try:
                observation_prompt = build_observations_prompt(
                    observation_packet,
                    step_identity.token,
                    preferred_visible.expression,
                )
                step_record.observation_prompt = observation_prompt
                observation_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=observation_prompt,
                    format=ObservationResponse.model_json_schema(),
                )
                step_record.observation_raw_response = observation_response.content
                observation_validation = validate_observation_response(
                    observation_response.content
                )
                observation_payload = _parse_or_keep_raw(
                    observation_response.content,
                    observation_validation,
                )
                step_record.observation_response = observation_payload
                _require_valid_response("Observation response", observation_validation)

                active_phase = "candidate"
                candidate_prompt = build_candidates_prompt(
                    json.dumps(observation_payload, indent=2)
                    if isinstance(observation_payload, dict)
                    else str(observation_payload),
                    candidate_packet,
                    step_identity.token,
                    preferred_visible.expression,
                )
                step_record.candidate_prompt = candidate_prompt
                candidate_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=candidate_prompt,
                    format=CandidateResponse.model_json_schema(),
                )
                step_record.candidate_raw_response = candidate_response.content
                candidate_validation = validate_candidate_response(
                    candidate_response.content,
                    shown_candidates=shown_candidate_pairs,
                )
                candidate_payload = _parse_or_keep_raw(
                    candidate_response.content,
                    candidate_validation,
                )
                step_record.candidate_response = candidate_payload
                _require_valid_response("Candidate response", candidate_validation)

                active_phase = "deduction"
                deduction_prompt = build_deduction_prompt(
                    json.dumps(observation_payload, indent=2)
                    if isinstance(observation_payload, dict)
                    else str(observation_payload),
                    json.dumps(candidate_payload, indent=2)
                    if isinstance(candidate_payload, dict)
                    else str(candidate_payload),
                    candidate_packet,
                    preferred_candidate_record.label,
                    preferred_candidate_record.expression,
                    preferred_candidate_record.definition_keys,
                )
                step_record.deduction_prompt = deduction_prompt
                deduction_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=deduction_prompt,
                    format=DeductionResponse.model_json_schema(),
                )
                step_record.deduction_raw_response = deduction_response.content
                deduction_validation = validate_deduction_response(
                    deduction_response.content,
                    preferred_expression=preferred_visible.expression,
                    candidate_expressions=shown_candidate_expressions,
                )
                deduction_payload = _parse_or_keep_raw(
                    deduction_response.content,
                    deduction_validation,
                )
                step_record.deduction_response = deduction_payload
                _require_valid_response("Deduction response", deduction_validation)

                active_phase = "compaction"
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
                step_record.compaction_prompt = compacting_prompt
                compacted_response = client.chat(
                    user_prompt=compacting_prompt,
                )
                step_record.compaction_raw_response = compacted_response.content
                compacted_validation = validate_compacted_response(
                    compacted_response.content,
                    expected_chosen_expression=preferred_visible.expression,
                    candidate_expressions=shown_candidate_expressions,
                )
                compacted_payload = _parse_or_keep_raw(
                    compacted_response.content,
                    compacted_validation,
                )
                step_record.compacted_response = compacted_payload
                _require_valid_response("Compacted response", compacted_validation)
            except Exception as exc:
                return _build_failure_result(
                    problem_id=row.id,
                    error=f"Step {step_num} LLM error: {exc}",
                    steps=step_records,
                    step_number=step_num,
                    phase=active_phase,
                    exc=exc,
                )

        compaction_record = _build_compaction_record(
            compacted_payload,
            expected_chosen_expression=preferred_visible.expression,
        )
        step_record.candidate_evaluations = _build_candidate_evaluations(candidate_payload)
        step_record.deduction_record = _build_deduction_record(deduction_payload)
        step_record.compaction_record = compaction_record
        step_record.observation_response = observation_payload
        step_record.candidate_response = candidate_payload
        step_record.deduction_response = deduction_payload
        step_record.compacted_response = compacted_payload

        previous_steps[step_identity.token] = preferred_visible.values
        materialized_expression_tokens[preferred_visible.raw_expression] = (
            step_identity.token
        )
        processed_node_ids.update(preferred_visible.consumed_node_ids)
        materialized_expressions.add(preferred_visible.raw_expression)

    target_result = result[-1] if result else "?"
    cot = render_final_cot(
        target_input=row.target,
        steps=[
            FinalCotStep(
                step=step.step_identity,
                trace_snapshot=step.trace_snapshot,
                step_expression=step.step_expression,
                target_value=step.step_values[-1],
                compaction_record=step.compaction_record,
            )
            for step in step_records
        ],
        final_answer=target_result,
    )
    return GenerationResult(
        problem_id=row.id,
        success=True,
        cot=cot,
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
        / "procedural_reasoner"
        / ".tmp"
        / "procedural-reasoner-v2"
        / timestamp
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    problems_with_cot_file = out_dir / "problems_with_cot.jsonl"
    run_summary_file = out_dir / "run_summary.jsonl"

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
    with (
        problems_with_cot_file.open("w", encoding="utf-8") as problems_file,
        run_summary_file.open("w", encoding="utf-8") as summary_file,
    ):
        for row in rows:
            print(f"  {row.id}...", end=" ")
            result = generate_cot_v2(row, config, client=client)
            problem_dir = write_problem_artifacts(out_dir, row, result)
            summary_file.write(
                json.dumps(
                    {
                        "id": row.id,
                        "success": result.success,
                        "artifact_dir": str(problem_dir.relative_to(out_dir)),
                        "step_count": len(result.steps),
                        "error": result.error,
                        "failure_context": result.failure_context,
                    }
                )
                + "\n"
            )
            if not result.success:
                print(f"FAILED: {result.error}")
                problems_file.write(
                    json.dumps({"id": row.id, "error": result.error}) + "\n"
                )
                continue

            print("OK")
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


if __name__ == "__main__":
    main()
