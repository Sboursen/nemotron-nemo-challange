"""Multi-phase generator for procedural CoT traces."""

from __future__ import annotations

import argparse
import json
import logging
import re
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .candidates import (
    VisibleCandidate,
    build_phase06_shown_candidates,
    build_visible_frontier,
    build_visible_source_values,
)
from .cot_renderer import FinalCotStep, render_final_cot
from .dag import build_dag
from .evidence import (
    CandidateEvidenceBundle,
    ObservationEvidenceBundle,
    TraceSnapshot,
    build_candidate_evidence_bundle,
    build_observation_evidence_bundle,
    build_trace_snapshot,
)
from .evaluator import Evaluator, _execute_op
from .formula import parse_formula
from .investigation_loader import InvestigationRow, load_investigation_rows
from .llm_client import LLMClient, LLMConfig
from .prompts import (
    REASONER_SYSTEM_PROMPT,
    build_candidates_prompt,
    build_deduction_prompt,
    build_grounded_rewrite_prompt,
    build_observations_prompt,
)
from .validator import (
    OPERATOR_FAMILY_TAGS,
    ValidationResult,
    validate_candidate_response,
    validate_deduction_response,
    validate_observation_response,
    validate_rewrite_response,
)
from .renderer import (
    build_candidate_phase_input,
    build_deduction_phase_input,
    build_observation_phase_input,
    render_candidate_packet_from_input,
    render_deduction_packet_from_input,
    render_observation_packet_from_input,
)
from .step_state import (
    CandidateEvaluationRecord,
    CandidateRecord,
    DeductionRecord,
    GroundedCandidateSummaryRecord,
    GroundedDeductionSummaryRecord,
    GroundedMaterializedColumnRecord,
    GroundedObservationRecord,
    GroundedProblemSummaryRecord,
    GroundedStepSummaryRecord,
    ObservationRecord,
    ReasoningStepRecord,
    RewriteRecord,
    RewriteStepRecord,
    StepIdentity,
    VisibleColumnRecord,
    build_candidate_record,
    build_step_identity,
)

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[3]
STEP_ID_PATTERN = re.compile(r"^Step_\d+$")
CANDIDATE_ID_PATTERN = re.compile(r"^Step_\d+_Cand_\d+$")
ROW_ID_PATTERN = re.compile(r"^Row_(\d+|target)$")
VISIBLE_COLUMN_ID_PATTERN = re.compile(r"^(?:IN|OUT|Col_\d+)$")
SOURCE_COLUMN_ID_PATTERN = re.compile(r"^(?:IN|Col_\d+)$")
DIFF_COLUMN_ID_PATTERN = re.compile(r"^Diff_Col_\d+_X_OUT$")
KNOWN_BINARY_PATTERN = re.compile(r"^[01]{8}$")
STEP_ID_IN_TEXT_PATTERN = re.compile(r"\bStep_\d+\b")
CANDIDATE_ID_IN_TEXT_PATTERN = re.compile(r"\bStep_\d+_Cand_\d+\b")
CLAIM_ID_IN_TEXT_PATTERN = re.compile(r"\bC\d+\b")
HYPOTHESIS_ID_IN_TEXT_PATTERN = re.compile(r"\bH\d+\b")
PATTERN_REF_IN_TEXT_PATTERN = re.compile(r"\bP\d+\b")
RELATION_REF_IN_TEXT_PATTERN = re.compile(r"\bR\d+\b")
CANDIDATE_PATTERN_REF_IN_TEXT_PATTERN = re.compile(r"\bCP\d+\b")
CANDIDATE_RELATION_REF_IN_TEXT_PATTERN = re.compile(r"\bCR\d+\b")
VISIBLE_COLUMN_ID_IN_TEXT_PATTERN = re.compile(r"\bCol_\d+\b")
DIFF_COLUMN_ID_IN_TEXT_PATTERN = re.compile(r"\bDiff_Col_\d+_X_OUT\b")
ROW_ID_IN_TEXT_PATTERN = re.compile(r"\bRow_(?:\d+|target)\b")


def _matches(pattern: re.Pattern[str], value: str) -> bool:
    return bool(pattern.match(value))


def _validate_known_binary(value: str, *, field_name: str) -> str:
    if not _matches(KNOWN_BINARY_PATTERN, value):
        raise ValueError(f"{field_name} must be an 8-bit binary string")
    return value


def _validate_known_or_unknown_binary(
    value: str,
    *,
    field_name: str,
    allow_unknown: bool,
) -> str:
    if value == "?":
        if allow_unknown:
            return value
        raise ValueError(f"{field_name} must not be '?' here")
    return _validate_known_binary(value, field_name=field_name)


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PatternClaimExample(_StrictModel):
    row_id: str
    source_value: str
    target_value: str
    observed_bits: str


class ObservationPatternClaim(_StrictModel):
    claim_id: str
    evidence_refs: list[str] = Field(min_length=1)
    matched_examples: list[PatternClaimExample]
    excluded_examples: list[PatternClaimExample]
    summary: str
    exception_analysis: str
    implication_for_search: str


class HypothesisExample(_StrictModel):
    row_id: str
    input: str
    output: str
    claim: str


class OperationHypothesis(_StrictModel):
    hypothesis_id: str
    name: str
    family_tags: list[str] = Field(min_length=1)
    parameter_guess: list[int | str]
    summary: str
    evidence_refs: list[str] = Field(min_length=1)
    supported_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[HypothesisExample]
    excluded_examples: list[HypothesisExample]
    transformation_description: str
    exception_analysis: str
    implication_for_search: str


class ObservationFields(_StrictModel):
    pattern_claims: list[ObservationPatternClaim] = Field(min_length=1)
    operation_hypotheses: list[OperationHypothesis] = Field(min_length=1)


class ObservationResponse(_StrictModel):
    observations: ObservationFields


class CandidateMatchedExample(_StrictModel):
    row_id: str
    candidate_value: str
    target_value: str
    why_it_matches: str


class CandidateExcludedExample(_StrictModel):
    row_id: str
    candidate_value: str
    target_value: str
    why_it_fails: str


class CandidateEvaluation(_StrictModel):
    candidate_id: str
    label: str
    expression: str
    summary: str
    observation_refs: list[str]
    candidate_refs: list[str] = Field(min_length=1)
    matched_examples: list[CandidateMatchedExample]
    excluded_examples: list[CandidateExcludedExample]
    exception_analysis: str
    implication_for_search: str


class CandidateResponse(_StrictModel):
    candidates: list[CandidateEvaluation] = Field(min_length=1)


class DeductionResponse(_StrictModel):
    summary: str
    matched_examples: list[CandidateMatchedExample]
    excluded_examples: list[CandidateExcludedExample]
    exception_analysis: str
    implication_for_search: str
    materialized_candidate_ids: list[str]

    @field_validator("materialized_candidate_ids")
    @classmethod
    def _validate_materialized_candidate_ids(cls, value: list[str]) -> list[str]:
        for candidate_id in value:
            if not _matches(CANDIDATE_ID_PATTERN, candidate_id):
                raise ValueError(
                    "materialized_candidate_ids must use 'Step_<number>_Cand_<number>' ids"
                )
        return value


class PhaseInputVisibleColumn(_StrictModel):
    column_id: str
    kind: str

    @field_validator("column_id")
    @classmethod
    def _validate_column_id(cls, value: str) -> str:
        if not (
            _matches(VISIBLE_COLUMN_ID_PATTERN, value)
            or _matches(DIFF_COLUMN_ID_PATTERN, value)
        ):
            raise ValueError(
                "column_id must be IN, OUT, Col_<number>, or Diff_Col_<number>_X_OUT"
            )
        return value

    @model_validator(mode="after")
    def _validate_kind(self) -> "PhaseInputVisibleColumn":
        expected_kind = {
            "IN": "input",
            "OUT": "output",
        }.get(
            self.column_id,
            "diff" if _matches(DIFF_COLUMN_ID_PATTERN, self.column_id) else "derived",
        )
        if self.kind != expected_kind:
            raise ValueError(
                f"visible column {self.column_id} must use kind '{expected_kind}'"
            )
        return self


class PhaseInputRow(_StrictModel):
    row_id: str
    kind: str
    cells: dict[str, str]

    @field_validator("row_id")
    @classmethod
    def _validate_row_id(cls, value: str) -> str:
        if not _matches(ROW_ID_PATTERN, value):
            raise ValueError("row_id must be Row_<number> or Row_target")
        return value

    @model_validator(mode="after")
    def _validate_shape(self) -> "PhaseInputRow":
        is_target = self.row_id == "Row_target"
        expected_kind = "target" if is_target else "example"
        if self.kind != expected_kind:
            raise ValueError(f"row {self.row_id} must use kind '{expected_kind}'")
        if not self.cells:
            raise ValueError("row cells must be a non-empty object")
        for key, value in self.cells.items():
            if not isinstance(key, str) or not key:
                raise ValueError("row cell keys must be non-empty strings")
            allow_unknown = is_target and (
                key == "OUT" or _matches(DIFF_COLUMN_ID_PATTERN, key)
            )
            _validate_known_or_unknown_binary(
                value,
                field_name=f"cells[{key}]",
                allow_unknown=allow_unknown,
            )
        return self


class ObservationPhaseInput(_StrictModel):
    step_id: str
    visible_columns: list[PhaseInputVisibleColumn]
    rows: list[PhaseInputRow]
    pattern_definitions: list[dict[str, object]]
    relation_evidence: list[dict[str, object]]

    @field_validator("step_id")
    @classmethod
    def _validate_step_id(cls, value: str) -> str:
        if not _matches(STEP_ID_PATTERN, value):
            raise ValueError("step_id must match Step_<number>")
        return value

    @model_validator(mode="after")
    def _validate_rows(self) -> "ObservationPhaseInput":
        visible_column_ids = [column.column_id for column in self.visible_columns]
        if self.step_id == "Step_1" and any(
            column_id.startswith("Col_") or column_id.startswith("Diff_")
            for column_id in visible_column_ids
        ):
            raise ValueError(
                "Step_1 observation input must not include Col_N or diff columns"
            )
        expected_keys = set(visible_column_ids)
        for row in self.rows:
            row_keys = set(row.cells.keys())
            if row_keys != expected_keys:
                raise ValueError(
                    "observation row cells must exactly match visible_columns"
                )
        return self


class CandidatePhaseCandidate(_StrictModel):
    candidate_id: str
    label: str
    expression: str
    source_column_ids: list[str]
    rows: list[PhaseInputRow]
    observation_refs: list[str]
    pattern_definitions: list[dict[str, object]]
    relation_evidence: list[dict[str, object]]

    @field_validator("candidate_id")
    @classmethod
    def _validate_candidate_id(cls, value: str) -> str:
        if not _matches(CANDIDATE_ID_PATTERN, value):
            raise ValueError("candidate_id must match Step_<number>_Cand_<number>")
        return value

    @field_validator("source_column_ids")
    @classmethod
    def _validate_source_column_ids(cls, value: list[str]) -> list[str]:
        for column_id in value:
            if not _matches(SOURCE_COLUMN_ID_PATTERN, column_id):
                raise ValueError("source_column_ids must use IN or Col_<number>")
        return value

    @field_validator("observation_refs")
    @classmethod
    def _validate_observation_refs(cls, value: list[str]) -> list[str]:
        for ref in value:
            if not re.match(r"^(?:P|R|C|H)\d+$", ref):
                raise ValueError(
                    "observation_refs must use P<number>, R<number>, C<number>, or H<number>"
                )
        return value

    @model_validator(mode="after")
    def _validate_rows(self) -> "CandidatePhaseCandidate":
        expected_keys = {self.expression, "OUT", *self.source_column_ids}
        for row in self.rows:
            row_keys = set(row.cells.keys())
            if row_keys != expected_keys:
                raise ValueError(
                    "candidate row cells must match source_column_ids plus OUT and expression"
                )
        return self


class CandidatePhaseInput(_StrictModel):
    step_id: str
    observation_output: dict[str, object] | None = None
    candidates: list[CandidatePhaseCandidate]

    @field_validator("step_id")
    @classmethod
    def _validate_step_id(cls, value: str) -> str:
        if not _matches(STEP_ID_PATTERN, value):
            raise ValueError("step_id must match Step_<number>")
        return value


class DeductionPhaseCandidate(_StrictModel):
    candidate_id: str
    expression: str
    role: str

    @field_validator("candidate_id")
    @classmethod
    def _validate_candidate_id(cls, value: str) -> str:
        if not _matches(CANDIDATE_ID_PATTERN, value):
            raise ValueError("candidate_id must match Step_<number>_Cand_<number>")
        return value

    @field_validator("expression")
    @classmethod
    def _validate_expression(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("expression must be a non-empty string")
        return value

    @field_validator("role")
    @classmethod
    def _validate_role(cls, value: str) -> str:
        if value not in {"eligible", "non_eligible_contrast"}:
            raise ValueError("role must be 'eligible' or 'non_eligible_contrast'")
        return value


class DeductionPhaseInput(_StrictModel):
    step_id: str
    is_final_step: bool
    observation_output: dict[str, object] | None = None
    candidate_output: dict[str, object] | None = None
    candidates: list[DeductionPhaseCandidate]
    eligible_candidate_ids: list[str]
    non_eligible_contrast_candidate_id: str | None = None

    @field_validator("step_id")
    @classmethod
    def _validate_step_id(cls, value: str) -> str:
        if not _matches(STEP_ID_PATTERN, value):
            raise ValueError("step_id must match Step_<number>")
        return value

    @field_validator("eligible_candidate_ids")
    @classmethod
    def _validate_eligible_candidate_ids(cls, value: list[str]) -> list[str]:
        for candidate_id in value:
            if not _matches(CANDIDATE_ID_PATTERN, candidate_id):
                raise ValueError(
                    "eligible_candidate_ids must use Step_<number>_Cand_<number> ids"
                )
        return value

    @field_validator("non_eligible_contrast_candidate_id")
    @classmethod
    def _validate_contrast_candidate_id(cls, value: str | None) -> str | None:
        if value is not None and not _matches(CANDIDATE_ID_PATTERN, value):
            raise ValueError(
                "non_eligible_contrast_candidate_id must use Step_<number>_Cand_<number>"
            )
        return value

    @model_validator(mode="after")
    def _validate_candidate_roles(self) -> "DeductionPhaseInput":
        candidate_ids = [candidate.candidate_id for candidate in self.candidates]
        if len(candidate_ids) != len(set(candidate_ids)):
            raise ValueError("deduction candidates must not repeat candidate_id values")

        eligible_ids = [
            candidate.candidate_id
            for candidate in self.candidates
            if candidate.role == "eligible"
        ]
        if eligible_ids != self.eligible_candidate_ids:
            raise ValueError(
                "deduction candidates with role 'eligible' must preserve the exact eligible_candidate_ids sequence"
            )

        contrast_ids = [
            candidate.candidate_id
            for candidate in self.candidates
            if candidate.role == "non_eligible_contrast"
        ]
        if self.is_final_step:
            if self.non_eligible_contrast_candidate_id is not None or contrast_ids:
                raise ValueError(
                    "final deduction steps must not include a non_eligible_contrast candidate"
                )
            return self

        if len(contrast_ids) > 1:
            raise ValueError(
                "deduction candidates must include at most one non_eligible_contrast candidate"
            )
        expected_contrast = self.non_eligible_contrast_candidate_id
        actual_contrast = contrast_ids[0] if contrast_ids else None
        if actual_contrast != expected_contrast:
            raise ValueError(
                "deduction candidate roles must preserve non_eligible_contrast_candidate_id"
            )
        return self


@dataclass
class GeneratorConfig:
    llm_config: LLMConfig | None = None


@dataclass
class GenerationStepRecord:
    step_number: int
    step_label: str
    step_display_label: str
    step_identity: StepIdentity
    trace_snapshot: TraceSnapshot
    reasoning_step: ReasoningStepRecord | None = None
    shown_candidates: list[CandidateRecord] = field(default_factory=list)
    eligible_candidate_ids: tuple[str, ...] = ()
    non_eligible_contrast_candidate_id: str | None = None
    materialized_columns: tuple[VisibleColumnRecord, ...] = ()
    observation_record: ObservationRecord | None = None
    candidate_evaluations: list[CandidateEvaluationRecord] = field(default_factory=list)
    deduction_record: DeductionRecord | None = None
    grounded_step_summary: GroundedStepSummaryRecord | None = None
    observation_prompt: str | None = None
    candidate_prompt: str | None = None
    deduction_prompt: str | None = None
    observation_raw_response: str | None = None
    candidate_raw_response: str | None = None
    deduction_raw_response: str | None = None
    observation_provider_response: dict[str, object] | None = None
    candidate_provider_response: dict[str, object] | None = None
    deduction_provider_response: dict[str, object] | None = None
    observation_input: dict[str, object] | None = None
    observation_response: dict | str | None = None
    candidate_input: dict[str, object] | None = None
    candidate_response: dict | str | None = None
    deduction_input: dict[str, object] | None = None
    deduction_response: dict | str | None = None
    scheduler_diagnostics: dict[str, object] = field(default_factory=dict)


@dataclass
class GenerationResult:
    problem_id: str
    success: bool
    cot: str | None = None
    error: str | None = None
    failure_context: dict[str, object] | None = None
    steps: list[GenerationStepRecord] = field(default_factory=list)
    grounded_problem_summary: GroundedProblemSummaryRecord | None = None
    rewrite_prompt: str | None = None
    rewrite_raw_response: str | None = None
    rewrite_provider_response: dict[str, object] | None = None
    rewrite_response: dict[str, object] | None = None
    rewrite_record: RewriteRecord | None = None
    rewrite_diagnostics: dict[str, object] = field(default_factory=dict)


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


def _parse_or_keep_raw(
    raw_text: str,
    validation: ValidationResult,
) -> dict | str:
    return validation.parsed_json if validation.parsed_json is not None else raw_text


def _require_valid_response(phase_name: str, validation: ValidationResult) -> None:
    if validation.is_valid:
        return
    raise ValueError(f"{phase_name} validation failed: {validation.error}")


def _build_observation_record(
    *,
    step_identity: StepIdentity,
    evidence_bundle: ObservationEvidenceBundle,
) -> ObservationRecord:
    return ObservationRecord(
        step=step_identity,
        evidence_bundle=evidence_bundle,
    )


def _available_observation_evidence_refs(
    bundle: ObservationEvidenceBundle,
) -> set[str]:
    return {
        *(pattern.pattern_id for pattern in bundle.pattern_definitions),
        *(relation.relation_id for relation in bundle.relation_evidence),
    }


def _sort_ref_key(ref: str) -> tuple[str, int | str]:
    prefix = ref[:1]
    suffix = ref[1:]
    return prefix, int(suffix) if suffix.isdigit() else suffix


def _candidate_local_refs(bundle: CandidateEvidenceBundle) -> set[str]:
    return {
        *(pattern.pattern_id for pattern in bundle.pattern_definitions),
        *(relation.relation_id for relation in bundle.relation_evidence),
    }


def _candidate_row_support(
    bundle: CandidateEvidenceBundle,
    example_count: int,
) -> tuple[set[str], set[str]]:
    def to_row_id(idx: int) -> str:
        return f"Row_{idx}" if idx < example_count else "Row_target"

    matched_rows = {
        *(
            to_row_id(row)
            for pattern in bundle.pattern_definitions
            for row in pattern.supported_rows
        ),
        *(
            example.row_id
            for relation in bundle.relation_evidence
            for example in relation.matched_examples
        ),
    }
    excluded_rows = {
        *(
            to_row_id(row)
            for pattern in bundle.pattern_definitions
            for row in pattern.excluded_rows
        ),
        *(
            example.row_id
            for relation in bundle.relation_evidence
            for example in relation.excluded_examples
        ),
    }
    return matched_rows, excluded_rows


def _candidate_family_tags(candidate: CandidateRecord) -> set[str]:
    operator_tags = {
        "SHL": "shift_left",
        "SHR": "shift_right",
        "ROTL": "rotate_left",
        "ROTR": "rotate_right",
        "NOT": "bitwise_not",
        "XOR": "xor",
        "AND": "and",
        "OR": "or",
        "MAJ": "majority",
    }
    tags: set[str] = set()
    normalized = operator_tags.get(candidate.base_operator)
    if normalized is not None:
        tags.add(normalized)
    if candidate.is_negated:
        tags.add("bitwise_not")
    return tags


def _attach_observation_refs_to_candidate(
    candidate: CandidateRecord,
    observation_payload: dict | str | None,
) -> CandidateRecord:
    bundle = candidate.evidence_bundle
    if not isinstance(bundle, CandidateEvidenceBundle) or not isinstance(
        observation_payload, dict
    ):
        return candidate

    observations = observation_payload.get("observations")
    if not isinstance(observations, dict):
        return candidate

    candidate_observation_refs = set(bundle.observation_refs)
    refs: set[str] = set()
    # We need example_count to convert ints to row_ids
    # Actually bundle.relation_evidence[0].analysis has example_count
    example_count = (
        bundle.relation_evidence[0].analysis.example_count
        if bundle.relation_evidence
        else 0
    )

    matched_rows, excluded_rows = _candidate_row_support(bundle, example_count)
    family_tags = _candidate_family_tags(candidate)

    for claim in observations.get("pattern_claims", []):
        if not isinstance(claim, dict):
            continue
        claim_id = claim.get("claim_id")
        evidence_refs = set(claim.get("evidence_refs", []))
        claim_matched_rows = {
            example.get("row_id")
            for example in claim.get("matched_examples", [])
            if isinstance(example, dict) and isinstance(example.get("row_id"), str)
        }
        claim_excluded_rows = {
            example.get("row_id")
            for example in claim.get("excluded_examples", [])
            if isinstance(example, dict) and isinstance(example.get("row_id"), str)
        }
        if (
            isinstance(claim_id, str)
            and evidence_refs & candidate_observation_refs
            and (
                matched_rows & claim_matched_rows
                or excluded_rows & claim_excluded_rows
                or matched_rows & claim_excluded_rows
                or excluded_rows & claim_matched_rows
            )
        ):
            refs.add(claim_id)
            refs.update(evidence_refs & candidate_observation_refs)

    for hypothesis in observations.get("operation_hypotheses", []):
        if not isinstance(hypothesis, dict):
            continue
        hypothesis_id = hypothesis.get("hypothesis_id")
        hypothesis_tags = {
            tag.strip()
            for tag in hypothesis.get("family_tags", [])
            if isinstance(tag, str) and tag.strip()
        }
        hypothesis_operator_tags = hypothesis_tags & OPERATOR_FAMILY_TAGS
        parameter_guess = hypothesis.get("parameter_guess")
        evidence_refs = set(hypothesis.get("evidence_refs", []))
        amount_match = True
        if candidate.amount is not None and isinstance(parameter_guess, list):
            amount_match = (
                candidate.amount in parameter_guess
                or str(candidate.amount) in parameter_guess
            )
        if (
            isinstance(hypothesis_id, str)
            and (
                not hypothesis_operator_tags or hypothesis_operator_tags <= family_tags
            )
            and amount_match
            and evidence_refs & (candidate_observation_refs | refs)
        ):
            refs.add(hypothesis_id)
            refs.update(
                ref
                for ref in evidence_refs
                if ref in candidate_observation_refs or ref.startswith(("C", "H"))
            )

    return replace(
        candidate,
        evidence_bundle=replace(
            bundle, observation_refs=tuple(sorted(refs, key=_sort_ref_key))
        ),
    )


def _allowed_observation_refs(
    candidates: list[CandidateRecord],
) -> dict[tuple[str, str], set[str]]:
    allowed: dict[tuple[str, str], set[str]] = {}
    for candidate in candidates:
        bundle = candidate.evidence_bundle
        if isinstance(bundle, CandidateEvidenceBundle):
            allowed[(candidate.label, candidate.expression)] = set(
                bundle.observation_refs
            )
    return allowed


def _allowed_candidate_refs(
    candidates: list[CandidateRecord],
) -> dict[tuple[str, str], set[str]]:
    allowed: dict[tuple[str, str], set[str]] = {}
    for candidate in candidates:
        bundle = candidate.evidence_bundle
        if isinstance(bundle, CandidateEvidenceBundle):
            allowed[(candidate.label, candidate.expression)] = _candidate_local_refs(
                bundle
            )
    return allowed


def _build_candidate_evaluations(
    payload: dict | str | None,
) -> list[CandidateEvaluationRecord]:
    if not isinstance(payload, dict):
        return []
    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        return []
    records: list[CandidateEvaluationRecord] = []
    for candidate_json in candidates:
        if not isinstance(candidate_json, dict):
            continue
        candidate_id = candidate_json.get("candidate_id")
        label = candidate_json.get("label")
        expression = candidate_json.get("expression")
        summary = candidate_json.get("summary")
        observation_refs = candidate_json.get("observation_refs")
        candidate_refs = candidate_json.get("candidate_refs")
        matched_examples = candidate_json.get("matched_examples")
        excluded_examples = candidate_json.get("excluded_examples")
        exception_analysis = candidate_json.get("exception_analysis")
        implication_for_search = candidate_json.get("implication_for_search")
        if (
            all(
                isinstance(value, str)
                for value in (
                    candidate_id,
                    label,
                    expression,
                    summary,
                    exception_analysis,
                    implication_for_search,
                )
            )
            and isinstance(observation_refs, list)
            and isinstance(candidate_refs, list)
            and isinstance(matched_examples, list)
            and isinstance(excluded_examples, list)
        ):
            records.append(
                CandidateEvaluationRecord(
                    candidate_id=candidate_id,
                    label=label,
                    expression=expression,
                    summary=summary,
                    observation_refs=tuple(
                        ref for ref in observation_refs if isinstance(ref, str)
                    ),
                    candidate_refs=tuple(
                        ref for ref in candidate_refs if isinstance(ref, str)
                    ),
                    matched_examples=tuple(
                        ex for ex in matched_examples if isinstance(ex, dict)
                    ),
                    excluded_examples=tuple(
                        ex for ex in excluded_examples if isinstance(ex, dict)
                    ),
                    exception_analysis=exception_analysis,
                    implication_for_search=implication_for_search,
                )
            )
    return records


def _build_deduction_record(payload: dict | str | None) -> DeductionRecord | None:
    if not isinstance(payload, dict):
        return None
    summary = payload.get("summary")
    matched_examples = payload.get("matched_examples")
    excluded_examples = payload.get("excluded_examples")
    exception_analysis = payload.get("exception_analysis")
    implication_for_search = payload.get("implication_for_search")
    materialized_candidate_ids = payload.get("materialized_candidate_ids")

    if (
        all(
            isinstance(v, str)
            for v in (summary, exception_analysis, implication_for_search)
        )
        and isinstance(matched_examples, list)
        and isinstance(excluded_examples, list)
        and isinstance(materialized_candidate_ids, list)
    ):
        return DeductionRecord(
            summary=summary,
            matched_examples=tuple(
                ex for ex in matched_examples if isinstance(ex, dict)
            ),
            excluded_examples=tuple(
                ex for ex in excluded_examples if isinstance(ex, dict)
            ),
            exception_analysis=exception_analysis,
            implication_for_search=implication_for_search,
            materialized_candidate_ids=tuple(
                cid for cid in materialized_candidate_ids if isinstance(cid, str)
            ),
        )
    return None


def _string_list(values: object) -> tuple[str, ...]:
    if not isinstance(values, list):
        return ()
    return tuple(value for value in values if isinstance(value, str) and value)


def _collect_grounded_ids_from_text(text: str) -> set[str]:
    ids: set[str] = set()
    for pattern in (
        STEP_ID_IN_TEXT_PATTERN,
        CANDIDATE_ID_IN_TEXT_PATTERN,
        CLAIM_ID_IN_TEXT_PATTERN,
        HYPOTHESIS_ID_IN_TEXT_PATTERN,
        PATTERN_REF_IN_TEXT_PATTERN,
        RELATION_REF_IN_TEXT_PATTERN,
        CANDIDATE_PATTERN_REF_IN_TEXT_PATTERN,
        CANDIDATE_RELATION_REF_IN_TEXT_PATTERN,
        VISIBLE_COLUMN_ID_IN_TEXT_PATTERN,
        DIFF_COLUMN_ID_IN_TEXT_PATTERN,
        ROW_ID_IN_TEXT_PATTERN,
    ):
        ids.update(pattern.findall(text))
    return ids


def _format_pattern_examples(examples: object) -> tuple[str, ...]:
    if not isinstance(examples, list):
        return ()
    rendered: list[str] = []
    for example in examples:
        if not isinstance(example, dict):
            continue
        row_id = example.get("row_id")
        source_value = example.get("source_value")
        target_value = example.get("target_value")
        observed_bits = example.get("observed_bits")
        if all(
            isinstance(value, str) and value
            for value in (row_id, source_value, target_value, observed_bits)
        ):
            rendered.append(
                f"{row_id}: source `{source_value}` vs target `{target_value}` observed `{observed_bits}`"
            )
    return tuple(rendered)


def _format_hypothesis_examples(examples: object) -> tuple[str, ...]:
    if not isinstance(examples, list):
        return ()
    rendered: list[str] = []
    for example in examples:
        if not isinstance(example, dict):
            continue
        row_id = example.get("row_id")
        input_value = example.get("input")
        output_value = example.get("output")
        claim = example.get("claim")
        if all(
            isinstance(value, str) and value
            for value in (row_id, input_value, output_value, claim)
        ):
            rendered.append(
                f"{row_id}: input `{input_value}` -> output `{output_value}` because {claim}"
            )
    return tuple(rendered)


def _format_candidate_examples(
    examples: object, *, reason_field: str
) -> tuple[str, ...]:
    if not isinstance(examples, list):
        return ()
    rendered: list[str] = []
    for example in examples:
        if not isinstance(example, dict):
            continue
        row_id = example.get("row_id")
        candidate_value = example.get("candidate_value")
        target_value = example.get("target_value")
        reason = example.get(reason_field)
        if all(
            isinstance(value, str) and value
            for value in (row_id, candidate_value, target_value, reason)
        ):
            rendered.append(
                f"{row_id}: candidate `{candidate_value}` vs target `{target_value}` because {reason}"
            )
    return tuple(rendered)


def _build_grounded_observations(
    observation_payload: dict | str | None,
) -> tuple[GroundedObservationRecord, ...]:
    if not isinstance(observation_payload, dict):
        return ()
    observations = observation_payload.get("observations")
    if not isinstance(observations, dict):
        return ()

    grounded: list[GroundedObservationRecord] = []
    for claim in observations.get("pattern_claims", []):
        if not isinstance(claim, dict):
            continue
        grounded.append(
            GroundedObservationRecord(
                entry_id=str(claim.get("claim_id", "")),
                kind="pattern_claim",
                name="",
                evidence_refs=_string_list(claim.get("evidence_refs")),
                summary=str(claim.get("summary", "")),
                matched_examples=_format_pattern_examples(
                    claim.get("matched_examples")
                ),
                excluded_examples=_format_pattern_examples(
                    claim.get("excluded_examples")
                ),
                exception_analysis=str(claim.get("exception_analysis", "")),
                implication_for_search=str(claim.get("implication_for_search", "")),
            )
        )
    for hypothesis in observations.get("operation_hypotheses", []):
        if not isinstance(hypothesis, dict):
            continue
        grounded.append(
            GroundedObservationRecord(
                entry_id=str(hypothesis.get("hypothesis_id", "")),
                kind="operation_hypothesis",
                name=str(hypothesis.get("name", "")),
                evidence_refs=_string_list(hypothesis.get("evidence_refs")),
                summary=str(hypothesis.get("summary", "")),
                matched_examples=_format_hypothesis_examples(
                    hypothesis.get("matched_examples")
                ),
                excluded_examples=_format_hypothesis_examples(
                    hypothesis.get("excluded_examples")
                ),
                exception_analysis=str(hypothesis.get("exception_analysis", "")),
                implication_for_search=str(
                    hypothesis.get("implication_for_search", "")
                ),
            )
        )
    return tuple(grounded)


def _build_grounded_candidate_summaries(
    candidate_payload: dict | str | None,
    *,
    retained_candidate_ids: tuple[str, ...] | None = None,
) -> tuple[GroundedCandidateSummaryRecord, ...]:
    if not isinstance(candidate_payload, dict):
        return ()
    candidates = candidate_payload.get("candidates")
    if not isinstance(candidates, list):
        return ()
    retained_candidate_id_set = (
        set(retained_candidate_ids) if retained_candidate_ids is not None else None
    )
    grounded: list[GroundedCandidateSummaryRecord] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        candidate_id = candidate.get("candidate_id")
        if (
            retained_candidate_id_set is not None
            and isinstance(candidate_id, str)
            and candidate_id not in retained_candidate_id_set
        ):
            continue
        grounded.append(
            GroundedCandidateSummaryRecord(
                candidate_id=str(candidate_id or ""),
                label=str(candidate.get("label", "")),
                expression=str(candidate.get("expression", "")),
                observation_refs=_string_list(candidate.get("observation_refs")),
                candidate_refs=_string_list(candidate.get("candidate_refs")),
                summary=str(candidate.get("summary", "")),
                matched_examples=_format_candidate_examples(
                    candidate.get("matched_examples"), reason_field="why_it_matches"
                ),
                excluded_examples=_format_candidate_examples(
                    candidate.get("excluded_examples"), reason_field="why_it_fails"
                ),
                exception_analysis=str(candidate.get("exception_analysis", "")),
                implication_for_search=str(candidate.get("implication_for_search", "")),
            )
        )
    return tuple(grounded)


def _build_grounded_deduction_summary(
    deduction_payload: dict | str | None,
) -> GroundedDeductionSummaryRecord:
    if not isinstance(deduction_payload, dict):
        return GroundedDeductionSummaryRecord(
            summary="Validated deduction output was unavailable.",
            matched_examples=(),
            excluded_examples=(),
            exception_analysis="No validated deduction response was recorded.",
            implication_for_search="Use the deterministic eligible set fallback.",
            materialized_candidate_ids=(),
        )
    return GroundedDeductionSummaryRecord(
        summary=str(deduction_payload.get("summary", "")),
        matched_examples=_format_candidate_examples(
            deduction_payload.get("matched_examples"), reason_field="why_it_matches"
        ),
        excluded_examples=_format_candidate_examples(
            deduction_payload.get("excluded_examples"), reason_field="why_it_fails"
        ),
        exception_analysis=str(deduction_payload.get("exception_analysis", "")),
        implication_for_search=str(deduction_payload.get("implication_for_search", "")),
        materialized_candidate_ids=_string_list(
            deduction_payload.get("materialized_candidate_ids")
        ),
    )


def _build_grounded_step_summary(
    *,
    step_id: str,
    observation_payload: dict | str | None,
    candidate_payload: dict | str | None,
    deduction_payload: dict | str | None,
    materialized_columns: tuple[VisibleColumnRecord, ...],
    selected_candidates: list[CandidateRecord],
    non_eligible_contrast_candidate_id: str | None = None,
) -> GroundedStepSummaryRecord:
    candidate_by_id = {
        candidate.candidate_id: candidate for candidate in selected_candidates
    }
    retained_candidate_ids = tuple(
        dict.fromkeys(
            [
                *(
                    _string_list(deduction_payload.get("materialized_candidate_ids"))
                    if isinstance(deduction_payload, dict)
                    else [candidate.candidate_id for candidate in selected_candidates]
                ),
                *(
                    [non_eligible_contrast_candidate_id]
                    if non_eligible_contrast_candidate_id is not None
                    else []
                ),
            ]
        )
    )
    grounded_columns = tuple(
        GroundedMaterializedColumnRecord(
            column_id=column.column_id,
            candidate_id=next(
                (
                    candidate_id
                    for candidate_id, candidate in candidate_by_id.items()
                    if candidate.expression == column.expression
                ),
                "",
            ),
            expression=column.expression,
            source_column_ids=column.source_column_ids,
            diff_column_id=column.diff_column_id,
            target_value=column.rows[-1],
        )
        for column in materialized_columns
    )
    return GroundedStepSummaryRecord(
        step_id=step_id,
        observations=_build_grounded_observations(observation_payload),
        candidate_summaries=_build_grounded_candidate_summaries(
            candidate_payload,
            retained_candidate_ids=retained_candidate_ids,
        ),
        deduction_summary=_build_grounded_deduction_summary(deduction_payload),
        materialized_columns=grounded_columns,
    )


def _build_grounded_problem_summary(
    *,
    row: InvestigationRow,
    steps: list[GenerationStepRecord],
    final_answer: str,
) -> GroundedProblemSummaryRecord:
    target_calculation_lines = []
    for step in steps:
        for column in step.materialized_columns:
            target_calculation_lines.append(
                f"{step.step_identity.token} / {column.column_id}: `{column.expression}` -> `{column.rows[-1]}`"
            )
    return GroundedProblemSummaryRecord(
        problem_id=row.id,
        target_input=row.target,
        step_summaries=tuple(
            step.grounded_step_summary
            for step in steps
            if step.grounded_step_summary is not None
        ),
        final_formula_summary=(
            f"Preserve the solver-owned final formula `{row.chosen_formula}` using the grounded step-order materializations only."
        ),
        target_evaluation_summary="\n".join(target_calculation_lines),
        final_answer=f"\\boxed{{{final_answer}}}",
    )


def _allowed_rewrite_ids(
    problem_summary: GroundedProblemSummaryRecord,
) -> set[str]:
    allowed = {
        problem_summary.final_answer,
        *[step.step_id for step in problem_summary.step_summaries],
    }
    allowed.add("Row_target")
    allowed.update(
        _collect_grounded_ids_from_text(problem_summary.final_formula_summary)
    )
    allowed.update(
        _collect_grounded_ids_from_text(problem_summary.target_evaluation_summary)
    )
    for step in problem_summary.step_summaries:
        for observation in step.observations:
            allowed.add(observation.entry_id)
            allowed.update(observation.evidence_refs)
            for text in (
                observation.name,
                observation.summary,
                observation.exception_analysis,
                observation.implication_for_search,
                *observation.matched_examples,
                *observation.excluded_examples,
            ):
                allowed.update(_collect_grounded_ids_from_text(text))
        for candidate in step.candidate_summaries:
            allowed.add(candidate.candidate_id)
            allowed.update(candidate.observation_refs)
            allowed.update(candidate.candidate_refs)
            for text in (
                candidate.label,
                candidate.expression,
                candidate.summary,
                candidate.exception_analysis,
                candidate.implication_for_search,
                *candidate.matched_examples,
                *candidate.excluded_examples,
            ):
                allowed.update(_collect_grounded_ids_from_text(text))
        allowed.update(step.deduction_summary.materialized_candidate_ids)
        for text in (
            step.deduction_summary.summary,
            step.deduction_summary.exception_analysis,
            step.deduction_summary.implication_for_search,
            *step.deduction_summary.matched_examples,
            *step.deduction_summary.excluded_examples,
        ):
            allowed.update(_collect_grounded_ids_from_text(text))
        for column in step.materialized_columns:
            allowed.add(column.column_id)
            allowed.add(column.candidate_id)
            allowed.add(column.diff_column_id)
            allowed.update(column.source_column_ids)
            allowed.update(_collect_grounded_ids_from_text(column.expression))
    return allowed


def _build_rewrite_validation_contract(
    problem_summary: GroundedProblemSummaryRecord,
) -> dict[str, object]:
    step_requirements: list[dict[str, object]] = []
    formula_assembly_column_ids: list[str] = []
    for step in problem_summary.step_summaries:
        materialized_candidate_ids = list(
            step.deduction_summary.materialized_candidate_ids
        )
        materialized_candidate_id_set = set(materialized_candidate_ids)
        materialized_column_ids = [
            column.column_id for column in step.materialized_columns
        ]
        formula_assembly_column_ids.extend(materialized_column_ids)
        negative_row_ids = sorted(
            {
                grounded_id
                for candidate in step.candidate_summaries
                if candidate.candidate_id not in materialized_candidate_id_set
                for example_text in candidate.excluded_examples
                for grounded_id in _collect_grounded_ids_from_text(example_text)
                if grounded_id.startswith("Row_")
            }
        )
        step_requirements.append(
            {
                "step_id": step.step_id,
                "candidate_ids": [
                    candidate.candidate_id for candidate in step.candidate_summaries
                ],
                "candidate_expressions": [
                    candidate.expression for candidate in step.candidate_summaries
                ],
                "materialized_candidate_ids": materialized_candidate_ids,
                "materialized_column_ids": materialized_column_ids,
                "negative_row_ids": negative_row_ids,
            }
        )
    return {
        "step_requirements": step_requirements,
        "formula_assembly_column_ids": formula_assembly_column_ids,
    }


def _build_rewrite_record(payload: dict[str, object], raw_json: str) -> RewriteRecord:
    steps_payload = payload.get("steps", [])
    rewrite_steps = tuple(
        RewriteStepRecord(
            step_id=str(step["step_id"]),
            observations=str(step["observations"]),
            candidate_evaluation=str(step["candidate_evaluation"]),
            materialization_decision=str(step["materialization_decision"]),
        )
        for step in steps_payload
        if isinstance(step, dict)
    )
    return RewriteRecord(
        target_problem=str(payload.get("target_problem", "")),
        steps=rewrite_steps,
        formula_assembly=str(payload.get("formula_assembly", "")),
        final_answer=str(payload.get("final_answer", "")),
        raw_json=raw_json,
    )


def _validate_phase_input(
    model_cls: type[_StrictModel], payload: dict[str, object]
) -> dict[str, object]:
    return model_cls.model_validate(payload).model_dump()


def _assert_candidate_phase_refs(candidate_input: dict[str, object]) -> None:
    observation_output = candidate_input.get("observation_output")
    candidates = candidate_input.get("candidates")
    if not isinstance(observation_output, dict) or not isinstance(candidates, list):
        return

    observations = observation_output.get("observations")
    if not isinstance(observations, dict):
        return

    observation_refs = {
        claim.get("claim_id")
        for claim in observations.get("pattern_claims", [])
        if isinstance(claim, dict) and isinstance(claim.get("claim_id"), str)
    }
    observation_refs.update(
        hypothesis.get("hypothesis_id")
        for hypothesis in observations.get("operation_hypotheses", [])
        if isinstance(hypothesis, dict)
        and isinstance(hypothesis.get("hypothesis_id"), str)
    )
    for claim in observations.get("pattern_claims", []):
        if isinstance(claim, dict):
            observation_refs.update(
                ref for ref in claim.get("evidence_refs", []) if isinstance(ref, str)
            )
    for hypothesis in observations.get("operation_hypotheses", []):
        if isinstance(hypothesis, dict):
            observation_refs.update(
                ref
                for ref in hypothesis.get("evidence_refs", [])
                if isinstance(ref, str)
            )

    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        evidence_refs = {
            pattern.get("pattern_id")
            for pattern in candidate.get("pattern_definitions", [])
            if isinstance(pattern, dict) and isinstance(pattern.get("pattern_id"), str)
        }
        evidence_refs.update(
            relation.get("relation_id")
            for relation in candidate.get("relation_evidence", [])
            if isinstance(relation, dict)
            and isinstance(relation.get("relation_id"), str)
        )
        missing_observation_refs = (
            set(candidate.get("observation_refs", [])) - observation_refs
        )
        if missing_observation_refs:
            raise ValueError(
                "candidate input contains dangling observation refs: "
                f"{sorted(missing_observation_refs)}"
            )
        if not evidence_refs:
            raise ValueError(
                "candidate input must include dereferenceable local evidence"
            )


def _assert_deduction_phase_refs(
    deduction_input: dict[str, object],
    *,
    candidate_input: dict[str, object] | None = None,
) -> None:
    candidate_output = deduction_input.get("candidate_output")
    candidates = deduction_input.get("candidates")
    if not isinstance(candidate_output, dict) or not isinstance(candidates, list):
        return

    candidate_outputs = candidate_output.get("candidates")
    if not isinstance(candidate_outputs, list):
        return

    observation_refs: set[str] = set()
    candidate_refs_by_id: dict[str, set[str]] = {}
    candidate_ids: set[str] = set()
    candidate_identity_by_id: dict[str, str] = {}
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        candidate_id = candidate.get("candidate_id")
        expression = candidate.get("expression")
        if isinstance(candidate_id, str) and isinstance(expression, str):
            candidate_ids.add(candidate_id)
            candidate_identity_by_id[candidate_id] = expression

    observation_output = deduction_input.get("observation_output")
    if isinstance(observation_output, dict):
        observations = observation_output.get("observations")
        if isinstance(observations, dict):
            for claim in observations.get("pattern_claims", []):
                if not isinstance(claim, dict):
                    continue
                claim_id = claim.get("claim_id")
                if isinstance(claim_id, str):
                    observation_refs.add(claim_id)
                observation_refs.update(
                    ref
                    for ref in claim.get("evidence_refs", [])
                    if isinstance(ref, str)
                )
            for hypothesis in observations.get("operation_hypotheses", []):
                if not isinstance(hypothesis, dict):
                    continue
                hypothesis_id = hypothesis.get("hypothesis_id")
                if isinstance(hypothesis_id, str):
                    observation_refs.add(hypothesis_id)
                observation_refs.update(
                    ref
                    for ref in hypothesis.get("evidence_refs", [])
                    if isinstance(ref, str)
                )

    if isinstance(candidate_input, dict):
        for candidate in candidate_input.get("candidates", []):
            if not isinstance(candidate, dict):
                continue
            candidate_id = candidate.get("candidate_id")
            if not isinstance(candidate_id, str):
                continue
            candidate_refs_by_id[candidate_id] = {
                *(
                    pattern.get("pattern_id")
                    for pattern in candidate.get("pattern_definitions", [])
                    if isinstance(pattern, dict)
                    and isinstance(pattern.get("pattern_id"), str)
                ),
                *(
                    relation.get("relation_id")
                    for relation in candidate.get("relation_evidence", [])
                    if isinstance(relation, dict)
                    and isinstance(relation.get("relation_id"), str)
                ),
            }

    for index, candidate in enumerate(candidate_outputs):
        if not isinstance(candidate, dict):
            continue
        candidate_id = candidate.get("candidate_id")
        expression = candidate.get("expression")
        if (
            not isinstance(candidate_id, str)
            or candidate_id not in candidate_identity_by_id
        ):
            raise ValueError(
                "deduction input contains candidate evaluation with unknown candidate_id: "
                f"candidates[{index}] -> {candidate_id!r}"
            )
        if candidate_identity_by_id[candidate_id] != expression:
            raise ValueError(
                "deduction input contains candidate evaluation with mismatched candidate identity: "
                f"candidates[{index}] -> {candidate_id!r}"
            )
        missing_observation_refs = (
            set(candidate.get("observation_refs", [])) - observation_refs
        )
        if missing_observation_refs:
            raise ValueError(
                "deduction input contains candidate evaluation with dangling observation refs: "
                f"candidates[{index}] -> {sorted(missing_observation_refs)}"
            )
        missing_candidate_refs = set(
            candidate.get("candidate_refs", [])
        ) - candidate_refs_by_id.get(candidate_id, set())
        if missing_candidate_refs:
            raise ValueError(
                "deduction input contains candidate evaluation with dangling candidate refs: "
                f"candidates[{index}] -> {sorted(missing_candidate_refs)}"
            )

    eligible_ids = set(deduction_input.get("eligible_candidate_ids", []))
    if not eligible_ids <= candidate_ids:
        raise ValueError("deduction input contains unknown eligible candidate ids")

    contrast_candidate_id = deduction_input.get("non_eligible_contrast_candidate_id")
    if contrast_candidate_id is not None and contrast_candidate_id not in candidate_ids:
        raise ValueError("deduction input contains unknown contrast candidate id")


def _example_rows_match_out(
    rows: tuple[str, ...], out_values: list[str], example_count: int
) -> bool:
    return tuple(rows[:example_count]) == tuple(out_values[:example_count])


def _final_visible_columns(
    *,
    materialized_columns: list[VisibleColumnRecord],
    out_values: list[str],
    example_count: int,
) -> list[VisibleColumnRecord]:
    final_by_raw_expression: dict[str, VisibleColumnRecord] = {}
    for column in materialized_columns:
        if not _example_rows_match_out(column.rows, out_values, example_count):
            continue
        final_by_raw_expression.setdefault(column.raw_expression, column)
    return list(final_by_raw_expression.values())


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


def _write_json_artifact(path: Path, payload: object | None) -> None:
    if payload is None:
        return
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _build_response_meta(
    provider_response: dict[str, object] | None,
) -> dict[str, object] | None:
    if not provider_response:
        return None

    meta: dict[str, object] = {
        key: provider_response[key]
        for key in ("id", "object", "created", "model", "system_fingerprint", "usage")
        if key in provider_response
    }

    choices = provider_response.get("choices")
    if isinstance(choices, list) and choices:
        first_choice = choices[0]
        if isinstance(first_choice, dict):
            if "finish_reason" in first_choice:
                meta["finish_reason"] = first_choice["finish_reason"]

            choice_extras = {
                key: value
                for key, value in first_choice.items()
                if key not in {"index", "message", "finish_reason"}
            }
            if choice_extras:
                meta["choice_extras"] = choice_extras

            message = first_choice.get("message")
            if isinstance(message, dict):
                if "role" in message:
                    meta["message_role"] = message["role"]
                message_extras = {
                    key: value
                    for key, value in message.items()
                    if key not in {"role", "content"}
                }
                if message_extras:
                    meta["message_extras"] = message_extras

    return meta or None


def _write_response_artifacts(
    directory: Path,
    stem: str,
    *,
    parsed_response: dict | str | None,
    raw_text: str | None,
    provider_response: dict[str, object] | None,
) -> None:
    if isinstance(parsed_response, dict):
        _write_json_artifact(directory / f"{stem}.json", parsed_response)
    else:
        _write_text_artifact(directory / f"{stem}_raw.txt", raw_text)

    _write_json_artifact(
        directory / f"{stem}_meta.json",
        _build_response_meta(provider_response),
    )


def _semantic_step_payload(step: GenerationStepRecord) -> dict[str, object]:
    payload = asdict(step)
    for key in (
        "observation_prompt",
        "candidate_prompt",
        "deduction_prompt",
        "observation_raw_response",
        "candidate_raw_response",
        "deduction_raw_response",
        "observation_provider_response",
        "candidate_provider_response",
        "deduction_provider_response",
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
        "rewrite_diagnostics": result.rewrite_diagnostics,
    }
    (problem_dir / "result.json").write_text(
        json.dumps(result_payload, indent=2), encoding="utf-8"
    )

    if result.cot is not None:
        (problem_dir / "cot.md").write_text(result.cot, encoding="utf-8")
    if result.grounded_problem_summary is not None:
        (problem_dir / "grounded_problem_summary.json").write_text(
            json.dumps(asdict(result.grounded_problem_summary), indent=2),
            encoding="utf-8",
        )
    _write_text_artifact(problem_dir / "rewrite_prompt.md", result.rewrite_prompt)
    _write_response_artifacts(
        problem_dir,
        "rewrite_response",
        parsed_response=result.rewrite_response,
        raw_text=result.rewrite_raw_response,
        provider_response=result.rewrite_provider_response,
    )
    if result.rewrite_record is not None:
        (problem_dir / "rewrite_record.json").write_text(
            json.dumps(asdict(result.rewrite_record), indent=2),
            encoding="utf-8",
        )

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
        if step.grounded_step_summary is not None:
            (step_dir / "grounded_step_summary.json").write_text(
                json.dumps(asdict(step.grounded_step_summary), indent=2),
                encoding="utf-8",
            )

        _write_text_artifact(
            step_dir / "observation_prompt.md", step.observation_prompt
        )
        _write_response_artifacts(
            step_dir,
            "observation_response",
            parsed_response=step.observation_response,
            raw_text=step.observation_raw_response,
            provider_response=step.observation_provider_response,
        )
        _write_text_artifact(step_dir / "candidate_prompt.md", step.candidate_prompt)
        _write_response_artifacts(
            step_dir,
            "candidate_response",
            parsed_response=step.candidate_response,
            raw_text=step.candidate_raw_response,
            provider_response=step.candidate_provider_response,
        )
        _write_text_artifact(step_dir / "deduction_prompt.md", step.deduction_prompt)
        _write_response_artifacts(
            step_dir,
            "deduction_response",
            parsed_response=step.deduction_response,
            raw_text=step.deduction_raw_response,
            provider_response=step.deduction_provider_response,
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
    materialized_columns: list[VisibleColumnRecord] = []
    step_records: list[GenerationStepRecord] = []
    step_num = 0
    col_counter = 0

    while True:
        pre_step_final_columns = _final_visible_columns(
            materialized_columns=materialized_columns,
            out_values=out_arr,
            example_count=example_count,
        )
        if pre_step_final_columns:
            if len(pre_step_final_columns) == 1:
                return _build_failure_result(
                    problem_id=row.id,
                    error=(
                        "trace_already_final_before_step: "
                        f"{pre_step_final_columns[0].raw_expression}"
                    ),
                    steps=step_records,
                )
            return _build_failure_result(
                problem_id=row.id,
                error=(
                    "multiple_distinct_final_candidates_before_step: "
                    f"{sorted(column.raw_expression for column in pre_step_final_columns)}"
                ),
                steps=step_records,
            )

        visible_frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=evaluator.state,
            processed_node_ids=processed_node_ids,
            materialized_expressions=materialized_expressions,
            materialized_expression_tokens=materialized_expression_tokens,
        )
        if not visible_frontier:
            break

        visible_source_values = build_visible_source_values(
            in_values=in_arr,
            materialized_columns=materialized_columns,
        )
        step_num += 1
        step_identity = build_step_identity(step_num)
        trace_snapshot = build_trace_snapshot(
            step_identity,
            in_values=in_arr,
            out_values=out_arr,
            materialized_columns=materialized_columns,
            example_count=example_count,
        )
        observation_evidence_bundle = build_observation_evidence_bundle(trace_snapshot)

        shown_candidates_bundle = build_phase06_shown_candidates(
            visible_candidates=visible_frontier,
            visible_source_values=visible_source_values,
            out_values=out_arr,
            materialized_columns=materialized_columns,
            example_count=example_count,
        )

        eligible_list = [entry.candidate for entry in shown_candidates_bundle.eligible]
        contrast_candidate = (
            shown_candidates_bundle.contrast.candidate
            if shown_candidates_bundle.contrast
            else None
        )

        shown_candidates: list[VisibleCandidate] = list(eligible_list)
        if contrast_candidate:
            shown_candidates.append(contrast_candidate)

        observation_record = _build_observation_record(
            step_identity=step_identity,
            evidence_bundle=observation_evidence_bundle,
        )
        shown_candidate_records: list[CandidateRecord] = []
        for i, candidate in enumerate(shown_candidates):
            candidate_id = f"Step_{step_num}_Cand_{i + 1}"
            record = build_candidate_record(
                candidate,
                candidate_id=candidate_id,
                evidence_bundle=build_candidate_evidence_bundle(
                    candidate_label=candidate.label,
                    candidate_expression=candidate.expression,
                    candidate_values=candidate.rows,
                    in_values=in_arr,
                    out_values=out_arr,
                    materialized_columns=materialized_columns,
                    example_count=example_count,
                    observation_bundle=observation_evidence_bundle,
                ),
            )
            shown_candidate_records.append(record)

        shown_candidate_ids = [c.candidate_id for c in shown_candidate_records]
        ranked_candidates = [*shown_candidates_bundle.eligible]
        if shown_candidates_bundle.contrast is not None:
            ranked_candidates.append(shown_candidates_bundle.contrast)
        eligible_candidate_ids = tuple(
            c.candidate_id for c in shown_candidate_records if c.is_on_formula
        )
        contrast_candidate_id = next(
            (c.candidate_id for c in shown_candidate_records if not c.is_on_formula),
            None,
        )

        observation_input = _validate_phase_input(
            ObservationPhaseInput,
            build_observation_phase_input(observation_record),
        )
        observation_packet = render_observation_packet_from_input(observation_input)

        observation_payload: dict | str | None = None
        candidate_payload: dict | str | None = None
        deduction_payload: dict | str | None = None
        candidate_packet: str | None = None

        step_record = GenerationStepRecord(
            step_number=step_num,
            step_label=step_identity.token,
            step_display_label=step_identity.display_label,
            step_identity=step_identity,
            trace_snapshot=trace_snapshot,
            reasoning_step=ReasoningStepRecord(
                step_id=step_identity.token,
                trace_snapshot=trace_snapshot,
                observation_input=observation_input,
            ),
            shown_candidates=shown_candidate_records,
            eligible_candidate_ids=eligible_candidate_ids,
            non_eligible_contrast_candidate_id=contrast_candidate_id,
            observation_record=observation_record,
            observation_input=observation_input,
            scheduler_diagnostics={
                "shown_candidate_order": shown_candidate_ids,
                "shown_ranked_candidates": [
                    {
                        "candidate_id": record.candidate_id,
                        "label": record.label,
                        "expression": record.expression,
                        "is_eligible": record.is_on_formula,
                        "packed_score": ranked.packed_score,
                    }
                    for record, ranked in zip(
                        shown_candidate_records, ranked_candidates, strict=False
                    )
                ],
                "eligible_candidate_ids": list(eligible_candidate_ids),
                "non_eligible_contrast_candidate_id": contrast_candidate_id,
            },
        )
        step_records.append(step_record)

        should_run_llm = client is not None
        if should_run_llm:
            active_phase = "observation"
            try:
                observation_prompt = build_observations_prompt(
                    observation_input,
                    observation_packet,
                )
                step_record.observation_prompt = observation_prompt
                observation_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=observation_prompt,
                    format=ObservationResponse.model_json_schema(),
                )
                step_record.observation_raw_response = observation_response.content
                step_record.observation_provider_response = observation_response.raw
                observation_validation = validate_observation_response(
                    observation_response.content,
                    available_evidence_refs=_available_observation_evidence_refs(
                        observation_evidence_bundle
                    ),
                )
                observation_payload = _parse_or_keep_raw(
                    observation_response.content,
                    observation_validation,
                )
                step_record.observation_response = observation_payload
                if isinstance(observation_payload, dict):
                    step_record.reasoning_step = replace(
                        step_record.reasoning_step,
                        observation_output=observation_payload,
                    )
                _require_valid_response("Observation response", observation_validation)

                shown_candidate_records = [
                    _attach_observation_refs_to_candidate(
                        candidate, observation_payload
                    )
                    for candidate in shown_candidate_records
                ]
                step_record.shown_candidates = shown_candidate_records

                candidate_input = _validate_phase_input(
                    CandidatePhaseInput,
                    build_candidate_phase_input(
                        step_id=step_identity.token,
                        observation_output=observation_payload,
                        shown_candidates=shown_candidate_records,
                        in_values=in_arr,
                        out_values=out_arr,
                        materialized_columns=materialized_columns,
                        example_count=example_count,
                    ),
                )
                _assert_candidate_phase_refs(candidate_input)
                step_record.candidate_input = candidate_input
                step_record.reasoning_step = replace(
                    step_record.reasoning_step,
                    candidate_input=candidate_input,
                )

                candidate_packet = render_candidate_packet_from_input(
                    candidate_input,
                    observation_input=observation_input,
                )

                active_phase = "candidate"
                candidate_prompt = build_candidates_prompt(
                    candidate_input,
                    candidate_packet,
                )
                step_record.candidate_prompt = candidate_prompt
                candidate_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=candidate_prompt,
                    format=CandidateResponse.model_json_schema(),
                )
                step_record.candidate_raw_response = candidate_response.content
                step_record.candidate_provider_response = candidate_response.raw
                candidate_validation = validate_candidate_response(
                    candidate_response.content,
                    shown_candidates=[
                        (c.candidate_id, c.label, c.expression)
                        for c in shown_candidate_records
                    ],
                    allowed_observation_refs=_allowed_observation_refs(
                        shown_candidate_records
                    ),
                    allowed_candidate_refs=_allowed_candidate_refs(
                        shown_candidate_records
                    ),
                )
                candidate_payload = _parse_or_keep_raw(
                    candidate_response.content,
                    candidate_validation,
                )
                step_record.candidate_response = candidate_payload
                if isinstance(candidate_payload, dict):
                    step_record.reasoning_step = replace(
                        step_record.reasoning_step,
                        candidate_output=candidate_payload,
                    )
                _require_valid_response("Candidate response", candidate_validation)

                active_phase = "deduction"
                deduction_input = _validate_phase_input(
                    DeductionPhaseInput,
                    build_deduction_phase_input(
                        step_id=step_identity.token,
                        is_final_step=contrast_candidate_id is None,
                        observation_output=observation_payload,
                        candidate_output=candidate_payload,
                        candidates=candidate_input["candidates"],
                        eligible_candidate_ids=list(eligible_candidate_ids),
                        non_eligible_contrast_candidate_id=contrast_candidate_id,
                    ),
                )
                _assert_deduction_phase_refs(
                    deduction_input,
                    candidate_input=candidate_input,
                )
                step_record.deduction_input = deduction_input
                step_record.reasoning_step = replace(
                    step_record.reasoning_step,
                    deduction_input=deduction_input,
                )

                deduction_prompt = build_deduction_prompt(
                    deduction_input=deduction_input,
                    deduction_packet=render_deduction_packet_from_input(
                        deduction_input,
                        candidate_input=candidate_input,
                        observation_input=observation_input,
                    ),
                )
                step_record.deduction_prompt = deduction_prompt
                deduction_response = client.chat(
                    system_prompt=REASONER_SYSTEM_PROMPT,
                    user_prompt=deduction_prompt,
                    format=DeductionResponse.model_json_schema(),
                )
                step_record.deduction_raw_response = deduction_response.content
                step_record.deduction_provider_response = deduction_response.raw
                deduction_validation = validate_deduction_response(
                    deduction_response.content,
                    eligible_candidate_ids=list(eligible_candidate_ids),
                    shown_candidate_ids=shown_candidate_ids,
                )
                deduction_payload = _parse_or_keep_raw(
                    deduction_response.content,
                    deduction_validation,
                )
                step_record.deduction_response = deduction_payload
                if isinstance(deduction_payload, dict):
                    step_record.reasoning_step = replace(
                        step_record.reasoning_step,
                        deduction_output=deduction_payload,
                    )
                _require_valid_response("Deduction response", deduction_validation)

            except Exception as exc:
                return _build_failure_result(
                    problem_id=row.id,
                    error=f"Step {step_num} LLM error: {exc}",
                    steps=step_records,
                    step_number=step_num,
                    phase=active_phase,
                    exc=exc,
                )

        if step_record.candidate_input is None:
            candidate_input = _validate_phase_input(
                CandidatePhaseInput,
                build_candidate_phase_input(
                    step_id=step_identity.token,
                    observation_output=observation_payload
                    if isinstance(observation_payload, dict)
                    else None,
                    shown_candidates=shown_candidate_records,
                    in_values=in_arr,
                    out_values=out_arr,
                    materialized_columns=materialized_columns,
                    example_count=example_count,
                ),
            )
            _assert_candidate_phase_refs(candidate_input)
            step_record.candidate_input = candidate_input
            step_record.reasoning_step = replace(
                step_record.reasoning_step,
                candidate_input=candidate_input,
            )
        else:
            candidate_input = step_record.candidate_input

        if step_record.deduction_input is None:
            deduction_input = _validate_phase_input(
                DeductionPhaseInput,
                build_deduction_phase_input(
                    step_id=step_identity.token,
                    is_final_step=contrast_candidate_id is None,
                    observation_output=observation_payload
                    if isinstance(observation_payload, dict)
                    else None,
                    candidate_output=candidate_payload
                    if isinstance(candidate_payload, dict)
                    else None,
                    candidates=candidate_input["candidates"],
                    eligible_candidate_ids=list(eligible_candidate_ids),
                    non_eligible_contrast_candidate_id=contrast_candidate_id,
                ),
            )
            _assert_deduction_phase_refs(
                deduction_input,
                candidate_input=candidate_input,
            )
            step_record.deduction_input = deduction_input
            step_record.reasoning_step = replace(
                step_record.reasoning_step,
                deduction_input=deduction_input,
            )

        # Batch materialize all selected candidates
        if isinstance(deduction_payload, dict):
            m_ids = deduction_payload.get("materialized_candidate_ids", [])
            candidate_by_id = {
                candidate.candidate_id: candidate
                for candidate in shown_candidate_records
            }
            selected_candidates = [
                candidate_by_id[candidate_id]
                for candidate_id in m_ids
                if candidate_id in candidate_by_id
            ]
        else:
            candidate_by_id = {
                candidate.candidate_id: candidate
                for candidate in shown_candidate_records
            }
            selected_candidates = [
                candidate_by_id[candidate_id]
                for candidate_id in eligible_candidate_ids
                if candidate_id in candidate_by_id
            ]

        step_record.candidate_evaluations = _build_candidate_evaluations(
            candidate_payload
        )
        step_record.deduction_record = _build_deduction_record(deduction_payload)
        step_record.scheduler_diagnostics.setdefault(
            "returned_materialized_candidate_ids",
            list(deduction_payload.get("materialized_candidate_ids", []))
            if isinstance(deduction_payload, dict)
            else list(eligible_candidate_ids),
        )
        step_record.observation_response = observation_payload
        step_record.candidate_response = candidate_payload
        step_record.deduction_response = deduction_payload

        # Update trace state with newly materialized columns
        new_materialized_columns: list[VisibleColumnRecord] = []
        for c in selected_candidates:
            col_counter += 1
            col_id = f"Col_{col_counter}"
            materialized_column = VisibleColumnRecord(
                column_id=col_id,
                expression=c.expression,
                raw_expression=c.raw_expression,
                rows=tuple(c.rows),
                produced_by_step_id=step_identity.token,
                consumed_node_ids=c.consumed_node_ids,
                source_column_ids=tuple(c.source_labels),
                creation_index=col_counter,
                diff_column_id=f"Diff_{col_id}_X_OUT",
            )
            new_materialized_columns.append(materialized_column)
            materialized_columns.append(materialized_column)
            materialized_expression_tokens[c.expression] = col_id
            processed_node_ids.update(c.consumed_node_ids)
            materialized_expressions.add(c.raw_expression)

        step_record.materialized_columns = tuple(new_materialized_columns)
        step_record.reasoning_step = replace(
            step_record.reasoning_step,
            materialized_column_ids=tuple(
                column.column_id for column in new_materialized_columns
            ),
        )
        step_record.grounded_step_summary = _build_grounded_step_summary(
            step_id=step_identity.token,
            observation_payload=observation_payload,
            candidate_payload=candidate_payload,
            deduction_payload=deduction_payload,
            materialized_columns=step_record.materialized_columns,
            selected_candidates=selected_candidates,
            non_eligible_contrast_candidate_id=contrast_candidate_id,
        )

        post_step_final_columns = _final_visible_columns(
            materialized_columns=materialized_columns,
            out_values=out_arr,
            example_count=example_count,
        )
        step_record.scheduler_diagnostics["post_step_finality"] = {
            "distinct_final_candidate_expressions": [
                column.raw_expression for column in post_step_final_columns
            ],
            "status": (
                "multiple_final_candidates"
                if len(post_step_final_columns) > 1
                else "finalized"
                if len(post_step_final_columns) == 1
                else "not_final"
            ),
        }
        if len(post_step_final_columns) > 1:
            return _build_failure_result(
                problem_id=row.id,
                error=(
                    "multiple_distinct_final_candidates_after_step: "
                    f"{sorted(column.raw_expression for column in post_step_final_columns)}"
                ),
                steps=step_records,
            )
        if len(post_step_final_columns) == 1:
            break

    target_result = result[-1] if result else "?"
    grounded_problem_summary = _build_grounded_problem_summary(
        row=row,
        steps=step_records,
        final_answer=target_result,
    )
    rewrite_record: RewriteRecord | None = None
    rewrite_prompt: str | None = None
    rewrite_raw_response: str | None = None
    rewrite_provider_response: dict[str, object] | None = None
    rewrite_response_payload: dict[str, object] | None = None
    rewrite_diagnostics: dict[str, object] = {"status": "not_requested"}
    if client is not None:
        rewrite_prompt = build_grounded_rewrite_prompt(
            json.dumps(asdict(grounded_problem_summary), indent=2)
        )
        try:
            rewrite_response = client.chat(user_prompt=rewrite_prompt)
            rewrite_raw_response = rewrite_response.content
            rewrite_provider_response = rewrite_response.raw
            rewrite_validation = validate_rewrite_response(
                rewrite_response.content,
                expected_step_ids=[
                    step.step_id for step in grounded_problem_summary.step_summaries
                ],
                allowed_text_ids=_allowed_rewrite_ids(grounded_problem_summary),
                expected_final_answer=grounded_problem_summary.final_answer,
                expected_rewrite_contract=_build_rewrite_validation_contract(
                    grounded_problem_summary
                ),
            )
            if isinstance(rewrite_validation.parsed_json, dict):
                rewrite_response_payload = rewrite_validation.parsed_json
            if (
                rewrite_validation.is_valid
                and rewrite_validation.parsed_json is not None
            ):
                rewrite_record = _build_rewrite_record(
                    rewrite_validation.parsed_json,
                    rewrite_response.content,
                )
                rewrite_diagnostics = {"status": "validated"}
            else:
                rewrite_diagnostics = {
                    "status": "fallback",
                    "fallback_reason": (
                        "validated rewrite rejected: " + rewrite_validation.error
                    ),
                }
        except Exception as rewrite_exc:
            rewrite_diagnostics = {
                "status": "fallback",
                "fallback_reason": "rewrite unavailable: " + str(rewrite_exc),
                "error_type": type(rewrite_exc).__name__,
            }

    cot = render_final_cot(
        target_input=row.target,
        steps=[
            FinalCotStep(
                step_id=step.step_identity.token,
                trace_snapshot=step.trace_snapshot,
                materialized_columns=step.materialized_columns,
                grounded_step_summary=step.grounded_step_summary,
                rewrite_step=(
                    next(
                        (
                            rewrite_step
                            for rewrite_step in rewrite_record.steps
                            if rewrite_step.step_id == step.step_identity.token
                        ),
                        None,
                    )
                    if rewrite_record is not None
                    else None
                ),
            )
            for step in step_records
        ],
        formula_assembly=(
            rewrite_record.formula_assembly
            if rewrite_record is not None
            else grounded_problem_summary.final_formula_summary
        ),
        final_answer=grounded_problem_summary.final_answer,
        rewritten_target_problem=(
            rewrite_record.target_problem if rewrite_record is not None else None
        ),
    )
    return GenerationResult(
        problem_id=row.id,
        success=True,
        cot=cot,
        steps=step_records,
        grounded_problem_summary=grounded_problem_summary,
        rewrite_prompt=rewrite_prompt,
        rewrite_raw_response=rewrite_raw_response,
        rewrite_provider_response=rewrite_provider_response,
        rewrite_response=rewrite_response_payload,
        rewrite_record=rewrite_record,
        rewrite_diagnostics=rewrite_diagnostics,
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
