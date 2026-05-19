"""Frozen public schema dataclasses from companion_spec.md."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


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
    "same_slice_equality",
    "shifted_slice_equality",
    "inverted_shifted_slice_equality",
    "constant_region",
    "conditional_follow_pattern",
    "conditional_invert_pattern",
    "conditional_force_zero_pattern",
    "conditional_force_one_pattern",
    "selector_split_pattern",
    "consensus_pattern",
]
RelationType = Literal["mechanism_sharpening", "branch_complement", "consensus"]


@dataclass(frozen=True)
class ObservationInputPublic:
    step_id: str
    columns: dict[str, list[str]]
    example_count: int
    row_ids: list[str] = field(default_factory=list)
    public_probe_tasks: list[dict[str, object]] = field(default_factory=list)
    pattern_records: list[dict[str, object]] = field(default_factory=list)


@dataclass(frozen=True)
class ParameterHint:
    kind: Literal["exact"]
    value: int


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
    coverage_required: bool = False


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
    source_range: dict[str, object] | None = None
    target_range: dict[str, object] | None = None


@dataclass(frozen=True)
class RelationRecord:
    relation_id: str
    relation_type: RelationType
    source_column_ids: list[str]
    target_column_id: str
    supported_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[ObservationMatchedExample]
    excluded_examples: list[ObservationExcludedExample]
    relation_text: str
    anchor_pattern_ids: list[str]
    sharpening_note: str


@dataclass(frozen=True)
class ObservationOutput:
    step_id: str
    step_kind: StepKind
    detector_records: list[DetectorRecord]
    relation_records: list[RelationRecord]
    pattern_claims: list[PatternClaim]
    operation_hypotheses: list[OperationHypothesis]
    candidate_seeds: list[CandidateSeed]


@dataclass(frozen=True)
class CandidateInputPublic:
    step_id: str
    columns: dict[str, list[str]]
    example_count: int
    observation: ObservationOutput


@dataclass(frozen=True)
class CandidatePatternRecord:
    pattern_id: str
    candidate_id: str
    supported_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[CandidateMatchedExample]
    excluded_examples: list[CandidateExcludedExample]
    pattern_text: str


@dataclass(frozen=True)
class CandidateRelationRecord:
    relation_id: str
    candidate_id: str
    supported_rows: list[str]
    excluded_rows: list[str]
    matched_examples: list[CandidateMatchedExample]
    excluded_examples: list[CandidateExcludedExample]
    relation_text: str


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
    near_rows_hamming_le_1: list[str] = field(default_factory=list)
    near_rows_hamming_le_2: list[str] = field(default_factory=list)
    total_matching_bits: int = 0
    total_comparable_bits: int = 0
    best_contiguous_equal_bit_block: int = 0
    summed_contiguous_equal_bit_blocks: int = 0
    stable_matching_slices: list[dict[str, object]] = field(default_factory=list)
    candidate_xor_diff_rows: list[dict[str, str]] = field(default_factory=list)
    residual_summary: dict[str, object] = field(default_factory=dict)
    redundancy_summary: dict[str, object] = field(default_factory=dict)
    complementarity_summary: dict[str, object] = field(default_factory=dict)
    materialization_value_summary: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class CandidateOutput:
    step_id: str
    candidate_pattern_records: list[CandidatePatternRecord]
    candidate_relation_records: list[CandidateRelationRecord]
    candidates: list[CandidateRecord]


@dataclass(frozen=True)
class DeductionInputPublic:
    step_id: str
    columns: dict[str, list[str]]
    observation: ObservationOutput
    candidate_output: CandidateOutput
    seed_lineage: dict[str, list[dict[str, object]]] = field(default_factory=dict)
    materialization_policy: dict[str, object] = field(default_factory=dict)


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


@dataclass(frozen=True)
class GroundedObservation:
    claim_id: str
    claim_summary: str
    evidence_refs: list[str]
    hypothesis_summaries: list[str]
    seed_ids: list[str]


@dataclass(frozen=True)
class GroundedCandidateSummary:
    candidate_id: str
    label: str
    expression: str
    observation_refs: list[str]
    candidate_refs: list[str]
    matched_rows: list[str]
    excluded_rows: list[str]
    fit_summary: str
    symbolic_relation: str
    decision: Decision
    decision_basis: DecisionBasis


@dataclass(frozen=True)
class GroundedDeductionSummary:
    materialized_ids: list[str]
    rejected_ids: list[str]
    group_summaries: list[str]
    justification: str
    groups: list[dict[str, object]] = field(default_factory=list)


@dataclass(frozen=True)
class GroundedStepSummary:
    step_id: str
    observations: list[GroundedObservation]
    candidate_summaries: list[GroundedCandidateSummary]
    deduction_summary: GroundedDeductionSummary
    materialized_columns: list[str]
    materialized_column_bindings: list[dict[str, object]] = field(default_factory=list)
    visible_columns: dict[str, list[str]] = field(default_factory=dict)
    observation_output: dict[str, object] = field(default_factory=dict)
    candidate_output: dict[str, object] = field(default_factory=dict)
    deduction_output: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class GroundedProblemSummary:
    problem_id: str
    target_input: str
    original_prompt: str | None
    step_summaries: list[GroundedStepSummary]
    final_formula_summary: str
    target_evaluation_summary: str
    final_answer: str
    final_answer_path: dict[str, object] = field(default_factory=dict)
