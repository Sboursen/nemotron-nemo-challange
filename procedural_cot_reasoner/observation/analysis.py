"""Private DTOs for the observation-analysis boundary."""

from __future__ import annotations

from dataclasses import dataclass

from ..contracts.schemas import (
    DetectorRecord,
    InclusionBasis,
    OperationHypothesis,
    PatternClaim,
    RelationRecord,
    SeedKind,
    StepKind,
)


@dataclass(frozen=True)
class SeedDraft:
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
class ObservationAnalysis:
    step_id: str
    step_kind: StepKind
    detector_records: list[DetectorRecord]
    relation_records: list[RelationRecord]
    pattern_claims: list[PatternClaim]
    operation_hypotheses: list[OperationHypothesis]
    proposed_seeds: list[SeedDraft]
