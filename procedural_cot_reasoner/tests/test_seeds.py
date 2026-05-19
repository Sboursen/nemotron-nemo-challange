"""Seed finalization and coverage fallback tests."""

from __future__ import annotations

from ..observation.analysis import ObservationAnalysis, SeedDraft
from ..seeds.coverage import CoverageRequirement
from ..seeds.planner import finalize_observation_output


def _analysis_with_seed_drafts(drafts: list[SeedDraft]) -> ObservationAnalysis:
    return ObservationAnalysis(
        step_id="Step_2",
        step_kind="composition",
        detector_records=[],
        relation_records=[],
        pattern_claims=[],
        operation_hypotheses=[],
        proposed_seeds=drafts,
    )


def _seed_draft(
    expression: str,
    *,
    hypothesis_refs: list[str],
    observation_refs: list[str],
    supported_rows: list[str],
    excluded_rows: list[str],
) -> SeedDraft:
    return SeedDraft(
        seed_kind="hypothesis_derived",
        inclusion_basis="mechanism",
        hypothesis_refs=hypothesis_refs,
        observation_refs=observation_refs,
        operator=expression.split("(", maxsplit=1)[0],
        arity=2,
        source_column_ids=["Col_1", "Col_2"],
        expression=expression,
        supported_rows=supported_rows,
        excluded_rows=excluded_rows,
    )


def test_seed_finalization_canonicalizes_and_deduplicates_equivalent_seeds() -> None:
    observation = finalize_observation_output(
        _analysis_with_seed_drafts(
            [
                _seed_draft(
                    "XOR(Col_2,Col_1)",
                    hypothesis_refs=["H2"],
                    observation_refs=["P2", "C2", "H2"],
                    supported_rows=["Row_1"],
                    excluded_rows=[],
                ),
                _seed_draft(
                    "XOR(Col_1,Col_2)",
                    hypothesis_refs=["H1"],
                    observation_refs=["P1", "C1", "H1"],
                    supported_rows=["Row_0"],
                    excluded_rows=["Row_2"],
                ),
            ]
        )
    )

    assert len(observation.candidate_seeds) == 1
    seed = observation.candidate_seeds[0]
    assert seed.seed_id == "S1"
    assert seed.expression == "XOR(Col_1,Col_2)"
    assert seed.operator == "XOR"
    assert seed.arity == 2
    assert seed.source_column_ids == ["Col_1", "Col_2"]
    assert seed.hypothesis_refs == ["H1", "H2"]
    assert seed.observation_refs == ["C1", "C2", "H1", "H2", "P1", "P2"]
    assert seed.supported_rows == ["Row_0", "Row_1"]
    assert seed.excluded_rows == ["Row_2"]


def test_coverage_fallback_appends_only_missing_canonical_expressions() -> None:
    observation = finalize_observation_output(
        _analysis_with_seed_drafts(
            [
                _seed_draft(
                    "XOR(Col_2,Col_1)",
                    hypothesis_refs=["H1"],
                    observation_refs=["C1", "H1", "P1"],
                    supported_rows=["Row_0"],
                    excluded_rows=[],
                )
            ]
        ),
        requirements=[
            CoverageRequirement(
                expression="XOR(Col_1,Col_2)",
                operator="XOR",
                arity=2,
                source_column_ids=["Col_1", "Col_2"],
            ),
            CoverageRequirement(
                expression="OR(Col_1,Col_3)",
                operator="OR",
                arity=2,
                source_column_ids=["Col_1", "Col_3"],
            ),
        ],
    )

    assert [seed.seed_id for seed in observation.candidate_seeds] == ["S1", "S2"]
    assert [seed.expression for seed in observation.candidate_seeds] == [
        "XOR(Col_1,Col_2)",
        "OR(Col_1,Col_3)",
    ]
    assert observation.candidate_seeds[0].seed_kind == "hypothesis_derived"
    assert observation.candidate_seeds[0].inclusion_basis == "mechanism"
    assert observation.candidate_seeds[0].coverage_required is True
    coverage_seed = observation.candidate_seeds[1]
    assert coverage_seed.seed_kind == "coverage"
    assert coverage_seed.inclusion_basis == "bounded_search_coverage"
    assert coverage_seed.hypothesis_refs == []
    assert coverage_seed.observation_refs == []
    assert coverage_seed.supported_rows == []
    assert coverage_seed.excluded_rows == []
    assert coverage_seed.coverage_required is True


def test_seed_finalization_does_not_discover_patterns_or_evaluate_candidates() -> None:
    analysis = _analysis_with_seed_drafts(
        [
            _seed_draft(
                "AND(Col_1,Col_2)",
                hypothesis_refs=["H1"],
                observation_refs=["C1", "H1", "P1"],
                supported_rows=["Row_0"],
                excluded_rows=["Row_1"],
            )
        ]
    )
    observation = finalize_observation_output(analysis)

    assert observation.detector_records is analysis.detector_records
    assert observation.relation_records is analysis.relation_records
    assert observation.pattern_claims is analysis.pattern_claims
    assert observation.operation_hypotheses is analysis.operation_hypotheses
    assert not hasattr(observation.candidate_seeds[0], "matched_rows")
