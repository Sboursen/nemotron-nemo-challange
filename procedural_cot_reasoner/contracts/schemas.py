"""Frozen public schema dataclasses from companion_spec.md."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

# Shared example shapes


@dataclass(frozen=True)
class ObservationMatchedExample:
    row_id: str
    source_values: dict[str, str]
    target_value: str
    observed_bits: str
    note: str


@dataclass(frozen=True)
class ObservationExcludedExample:
    row_id: str
    source_values: dict[str, str]
    target_value: str
    observed_bits: str
    note: str


@dataclass(frozen=True)
class CandidateMatchedExample:
    row_id: str
    candidate_value: str
    target_value: str
    why_it_matches: str


@dataclass(frozen=True)
class CandidateExcludedExample:
    row_id: str
    candidate_value: str
    target_value: str
    why_it_fails: str


# Frozen enums

ClaimKind = Literal["unary_transform", "interaction_pattern"]
SeedKind = Literal["hypothesis_derived", "coverage"]
InclusionBasis = Literal[
    "mechanism", "ambiguity_preservation", "bounded_search_coverage"
]
Decision = Literal["materialize", "reject"]
DecisionBasis = Literal[
    "strong_fit",
    "distinct_intermediate",
    "useful_ambiguity",
    "row_failures",
    "redundant",
    "weaker_than_alternatives",
]
GroupBasis = Literal[
    "single_best_path",
    "useful_ambiguity_set",
    "shared_mechanism_family",
    "shared_visible_trace_value",
]
PrimaryFamily = Literal[
    "shift_left",
    "shift_right",
    "rotate_left",
    "invert",
    "constant",
    "xor",
    "and",
    "or",
    "choice",
    "maj",
]
Qualifier = Literal[
    "wraparound",
    "negated",
    "controlled_flip",
    "zero_masking",
    "one_masking",
    "selector_controlled",
    "consensus_driven",
]
StepKind = Literal["unary", "composition"]
DetectorPatternType = Literal[
    "conditional_follow_pattern",
    "conditional_invert_pattern",
    "conditional_force_zero_pattern",
    "conditional_force_one_pattern",
    "selector_split_pattern",
    "consensus_pattern",
]

# Parameter hint


@dataclass(frozen=True)
class ParameterHint:
    kind: Literal["exact"]
    value: int


# Observation output schema


@dataclass(frozen=True)
class PatternClaim:
    claim_id: str
    claim_kind: ClaimKind
    evidence_refs: list[str]
    source_column_ids: list[str]
    target_column_id: str
    supported_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[ObservationMatchedExample]
    excluded_examples: list[ObservationExcludedExample]
    claim_summary: str
    search_hint: str


@dataclass(frozen=True)
class OperationHypothesis:
    hypothesis_id: str
    anchor_claim_id: str
    name: str
    primary_family: PrimaryFamily
    qualifiers: list[Qualifier]
    parameter_hint: ParameterHint | None
    evidence_refs: list[str]
    supported_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[ObservationMatchedExample]
    excluded_examples: list[ObservationExcludedExample]
    transformation_note: str
    search_hint: str


@dataclass(frozen=True)
class CandidateSeed:
    seed_id: str
    seed_kind: SeedKind
    inclusion_basis: InclusionBasis
    hypothesis_refs: list[str]
    observation_refs: list[str]
    operator: str
    arity: int
    source_column_ids: list[str]
    expression: str
    supported_rows: list[str]
    excluded_rows: list[str]


@dataclass(frozen=True)
class ObservationOutput:
    step_id: str
    step_kind: StepKind
    pattern_claims: list[PatternClaim]
    operation_hypotheses: list[OperationHypothesis]
    candidate_seeds: list[CandidateSeed]


# Step-2+ detector records


@dataclass(frozen=True)
class DetectorRecord:
    pattern_id: str
    pattern_type: DetectorPatternType
    source_column_ids: list[str]
    target_column_id: str
    supported_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[ObservationMatchedExample]
    excluded_examples: list[ObservationExcludedExample]
    relationship_text: str
    mechanism_hint: str
    condition_column_id: str | None = None
    condition_value: int | None = None
    reference_column_id: str | None = None
    selector_column_id: str | None = None
    true_source_column_id: str | None = None
    false_source_column_id: str | None = None
    consensus_column_ids: list[str] | None = None


# Candidate output schema


@dataclass(frozen=True)
class CandidateRecord:
    candidate_id: str
    label: str
    expression: str
    seed_refs: list[str]
    observation_refs: list[str]
    candidate_refs: list[str]
    matched_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[CandidateMatchedExample]
    excluded_examples: list[CandidateExcludedExample]
    symbolic_relation: str
    fit_explanation: str
    materialization_value: str


@dataclass(frozen=True)
class CandidateOutput:
    step_id: str
    candidates: list[CandidateRecord]


# Deduction output schema


@dataclass(frozen=True)
class CandidateDecision:
    decision_id: str
    candidate_id: str
    decision: Decision
    decision_basis: DecisionBasis
    observation_refs: list[str]
    candidate_refs: list[str]
    supported_rows: list[str]
    excluded_rows: list[str]
    justification: str


@dataclass(frozen=True)
class MaterializationGroup:
    group_id: str
    candidate_ids: list[str]
    group_basis: GroupBasis
    observation_refs: list[str]
    candidate_refs: list[str]
    justification: str


@dataclass(frozen=True)
class SymbolicJustification:
    observation_refs: list[str]
    candidate_refs: list[str]
    statement: str


@dataclass(frozen=True)
class DeductionOutput:
    step_id: str
    materialized_candidate_ids: list[str]
    rejected_candidate_ids: list[str]
    candidate_decisions: list[CandidateDecision]
    materialization_groups: list[MaterializationGroup]
    symbolic_justification: SymbolicJustification


# Grounding output schema


@dataclass(frozen=True)
class GroundedObservation:
    claim_id: str
    claim_summary: str
    hypothesis_summaries: list[str]
    seed_ids: list[str]


@dataclass(frozen=True)
class GroundedCandidateSummary:
    candidate_id: str
    label: str
    expression: str
    fit_summary: str
    decision: Decision
    decision_basis: DecisionBasis


@dataclass(frozen=True)
class GroundedDeductionSummary:
    materialized_ids: list[str]
    rejected_ids: list[str]
    justification: str


@dataclass(frozen=True)
class GroundedStepSummary:
    step_id: str
    observations: list[GroundedObservation]
    candidate_summaries: list[GroundedCandidateSummary]
    deduction_summary: GroundedDeductionSummary
    materialized_columns: list[str]


@dataclass(frozen=True)
class GroundedProblemSummary:
    problem_id: str
    target_input: str
    step_summaries: list[GroundedStepSummary]
    final_formula_summary: str
    target_evaluation_summary: str
    final_answer: str
