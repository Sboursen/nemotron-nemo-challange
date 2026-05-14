"""Tests for candidate selection."""

from __future__ import annotations

import procedural_reasoner.candidates as candidates_module
from procedural_reasoner.dag import build_dag
from procedural_reasoner.evaluator import Evaluator, _execute_op

from procedural_reasoner.candidates import (
    Candidate,
    CandidateSet,
    VisibleCandidate,
    VisibleCandidateFeatures,
    analyze_diff_column,
    build_negative_vocabulary,
    build_visible_candidate_ranking,
    build_visible_candidate_features,
    build_visible_candidate_features_from_evidence_bundle,
    build_visible_frontier,
    build_visible_source_values,
    build_visible_score_bounds,
    build_visible_score_vector,
    extract_visible_candidate_features_from_relation_evidence,
    extract_visible_candidate_features,
    generate_negatives,
    pack_visible_score_vector,
    rank_visible_candidates,
    select_winner,
)
from procedural_reasoner.evidence import build_candidate_evidence_bundle
from procedural_reasoner.formula import parse_formula
from procedural_reasoner.residuals import ResidualMask


def _evaluate_dag_state(formula_text: str) -> tuple[list, dict[str, list[str]]]:
    formula = parse_formula(formula_text)
    dag = build_dag(formula)
    in_values = ["10110001", "11110000", "00001111"]
    evaluator = Evaluator(in_values)

    for node in dag:
        if node.operator is None:
            continue

        dep_values = []
        for dep_id in node.dependencies:
            dep_node = dag[dep_id]
            if dep_node.operator is None:
                dep_values.append(
                    evaluator.state.get(dep_node.label, ["?"] * len(in_values))
                )
            else:
                dep_values.append(
                    evaluator.state.get(f"_node_{dep_id}", ["?"] * len(in_values))
                )

        valid_indices = [
            idx
            for idx in range(len(in_values))
            if not any(dep_values[col][idx] == "?" for col in range(len(dep_values)))
        ]
        if valid_indices:
            valid_dep_values = [
                [values[idx] for idx in valid_indices] for values in dep_values
            ]
            valid_results = _execute_op(node.operator, node.amount, valid_dep_values)
            node_result: list[str] = []
            valid_ptr = 0
            for idx in range(len(in_values)):
                if idx in valid_indices:
                    node_result.append(valid_results[valid_ptr])
                    valid_ptr += 1
                else:
                    node_result.append("?")
        else:
            node_result = ["?"] * len(in_values)

        evaluator.state[f"_node_{node.node_id}"] = node_result

    return dag, evaluator.state


def _visible_candidate(
    *,
    label: str,
    expression: str,
    values: list[str],
    consumed_node_ids: tuple[int, ...],
    operator: str = "SHL",
    amount: int | None = 1,
    is_on_formula: bool = True,
) -> VisibleCandidate:
    return VisibleCandidate(
        label=label,
        expression=expression,
        values=values,
        operator=operator,
        amount=amount,
        is_on_formula=is_on_formula,
        consumed_node_ids=consumed_node_ids,
        source_node_ids=consumed_node_ids,
    )


class TestSelectWinner:
    def test_selects_highest_support(self) -> None:
        candidates = [
            Candidate(
                node_id=1,
                operator="SHL",
                amount=1,
                label="SHL_1",
                values=["01100010"],
                support=ResidualMask(("0", "0", "0", "0", "0", "0", "0", "0")),
                is_on_formula=True,
            ),
            Candidate(
                node_id=2,
                operator="NOT",
                amount=None,
                label="NOT",
                values=["01001110"],
                support=ResidualMask(("1", "1", "?", "?", "?", "?", "?", "?")),
                is_on_formula=True,
            ),
        ]
        winner = select_winner(candidates)
        assert winner.node_id == 1  # Higher support score

    def test_stable_tiebreaking_by_node_id(self) -> None:
        mask = ResidualMask(("0", "0", "0", "0", "0", "0", "0", "0"))
        candidates = [
            Candidate(
                node_id=2,
                operator="SHL",
                amount=1,
                label="SHL_1",
                values=["01100010"],
                support=mask,
                is_on_formula=True,
            ),
            Candidate(
                node_id=1,
                operator="NOT",
                amount=None,
                label="NOT",
                values=["01001110"],
                support=mask,
                is_on_formula=True,
            ),
        ]
        winner = select_winner(candidates)
        assert winner.node_id == 1  # Lower ID wins tie

    def test_only_on_formula_candidates(self) -> None:
        mask = ResidualMask(("0", "0", "0", "0", "0", "0", "0", "0"))
        candidates = [
            Candidate(
                node_id=1,
                operator="SHL",
                amount=1,
                label="SHL_1",
                values=["01100010"],
                support=mask,
                is_on_formula=True,
            ),
        ]
        winner = select_winner(candidates)
        assert winner.is_on_formula


class TestGenerateNegatives:
    def test_negative_count_respected(self) -> None:
        negs = generate_negatives(
            ready_values={"IN": ["10110001"]},
            count=1,
        )
        assert len(negs) == 1

        negs = generate_negatives(
            ready_values={"IN": ["10110001"]},
            count=3,
        )
        assert len(negs) == 3

    def test_negatives_are_single_operator(self) -> None:
        negs = generate_negatives(
            ready_values={"IN": ["10110001"]},
            count=5,
        )
        for neg in negs:
            assert neg.is_on_formula is False

    def test_negatives_exclude_preferred(self) -> None:
        negs = generate_negatives(
            ready_values={"IN": ["10110001"]},
            count=5,
            preferred_label="SHL_1",
        )
        for neg in negs:
            assert neg.label != "SHL_1"

    def test_negatives_exclude_exclude_labels(self) -> None:
        negs = generate_negatives(
            ready_values={"IN": ["10110001"]},
            count=5,
            preferred_label="SHL_1",
            exclude_labels={"NOT", "SHR_2"},
        )
        for neg in negs:
            assert neg.label != "SHL_1"
            assert neg.label != "NOT"
            assert neg.label != "SHR_2"


class TestVisibleFrontier:
    def test_ready_raw_unary_nodes_appear_as_direct_candidates(self) -> None:
        dag, state = _evaluate_dag_state("XOR(SHL1(IN),SHR2(IN))")

        frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0},
        )

        assert [candidate.label for candidate in frontier] == ["SHL_1", "SHR_2"]
        assert [candidate.expression for candidate in frontier] == [
            "SHL_1(IN)",
            "SHR_2(IN)",
        ]

    def test_ready_not_child_pattern_produces_fused_visible_candidate(self) -> None:
        dag, state = _evaluate_dag_state("XOR(NOT(SHL1(IN)),ROTL2(IN))")

        frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0},
        )

        assert {candidate.label for candidate in frontier} == {"ROTL_2", "NOT_SHL_1"}
        assert {candidate.expression for candidate in frontier} == {
            "ROTL_2(IN)",
            "NOT_SHL_1(IN)",
        }
        fused = next(
            candidate for candidate in frontier if candidate.label == "NOT_SHL_1"
        )
        assert fused.consumed_node_ids == (1, 2)
        assert fused.is_on_formula is True

    def test_fused_candidate_can_coexist_with_independently_meaningful_direct_child(
        self,
    ) -> None:
        dag, state = _evaluate_dag_state("XOR(NOT(SHL1(IN)),SHL1(IN))")

        frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0},
        )

        assert [candidate.label for candidate in frontier] == ["SHL_1", "NOT_SHL_1"]
        assert [candidate.expression for candidate in frontier] == [
            "SHL_1(IN)",
            "NOT_SHL_1(IN)",
        ]
        assert frontier[0].source_node_ids == (1, 3)

    def test_unsupported_patterns_do_not_fuse(self) -> None:
        dag, state = _evaluate_dag_state("NOT(XOR(IN,IN))")

        frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0},
        )

        assert [candidate.label for candidate in frontier] == ["XOR"]
        assert [candidate.expression for candidate in frontier] == ["XOR(IN,IN)"]

    def test_consumed_fused_child_and_wrapper_do_not_reappear(self) -> None:
        dag, state = _evaluate_dag_state("XOR(NOT(SHL1(IN)),ROTL2(IN))")

        initial_frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0},
        )
        fused = next(
            candidate
            for candidate in initial_frontier
            if candidate.label == "NOT_SHL_1"
        )

        next_frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0, *fused.consumed_node_ids},
            materialized_expressions={fused.expression},
        )

        assert [candidate.label for candidate in next_frontier] == ["ROTL_2"]

    def test_materialized_expression_does_not_reappear_for_duplicate_nodes(
        self,
    ) -> None:
        dag, state = _evaluate_dag_state("XOR(SHL1(IN),SHL1(IN))")

        frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0},
            materialized_expressions={"SHL_1(IN)"},
        )

        assert frontier == []

    def test_materialized_sources_are_retokenized_to_step_tokens(self) -> None:
        dag, state = _evaluate_dag_state("ROTL1(SHL1(IN))")

        frontier = build_visible_frontier(
            dag=dag,
            evaluator_state=state,
            processed_node_ids={0, 1},
            materialized_expressions={"SHL_1(IN)"},
            materialized_expression_tokens={"SHL_1(IN)": "Step_A"},
        )

        assert [candidate.label for candidate in frontier] == ["ROTL_1"]
        assert [candidate.expression for candidate in frontier] == ["ROTL_1(Step_A)"]


class TestVisibleNegativeVocabulary:
    def test_negative_vocabulary_includes_fused_unary_not_forms(self) -> None:
        negatives = build_negative_vocabulary(
            visible_source_values={"IN": ["10110001"]}
        )

        labels = {candidate.label for candidate in negatives}
        expressions = {candidate.expression for candidate in negatives}
        assert "NOT_SHL_1" in labels
        assert "NOT_ROTL_2" in labels
        assert "NOT_SHL_1(IN)" in expressions
        assert "NOT_ROTL_2(IN)" in expressions

    def test_negative_vocabulary_respects_exclusions(self) -> None:
        negatives = build_negative_vocabulary(
            visible_source_values={"IN": ["10110001"]},
            exclude_expressions={"NOT_SHL_1(IN)", "SHR_2(IN)"},
            exclude_labels={"NOT", "ROTL_1"},
        )

        labels = {candidate.label for candidate in negatives}
        expressions = {candidate.expression for candidate in negatives}
        assert "NOT" not in labels
        assert "ROTL_1" not in labels
        assert "NOT_SHL_1(IN)" not in expressions
        assert "SHR_2(IN)" not in expressions

    def test_negative_vocabulary_can_use_materialized_step_sources(self) -> None:
        negatives = build_negative_vocabulary(
            visible_source_values={
                "IN": ["10110001"],
                "Step_A": ["01100010"],
            }
        )

        expressions = {candidate.expression for candidate in negatives}
        assert "NOT_SHR_2(Step_A)" in expressions


class TestVisibleSources:
    def test_build_visible_source_values_only_tracks_visible_trace_columns(self) -> None:
        assert build_visible_source_values(
            in_values=["10110001", "11110000", "?"],
            previous_steps={"Step_A": ["01100010", "11000000", "?"]},
        ) == {
            "IN": ["10110001", "11110000", "?"],
            "Step_A": ["01100010", "11000000", "?"],
        }


class TestVisibleFeatureExtraction:
    def test_stable_diff_one_bits_are_not_reported_as_matches(self) -> None:
        analysis = analyze_diff_column(["11111111", "11111111", "11111111"])

        assert analysis.zero_counts == (0, 0, 0, 0, 0, 0, 0, 0)
        assert analysis.full_bit_labels == ()
        assert analysis.maximal_zero_diff_blocks == ()
        assert analysis.exact_rows == 0
        assert analysis.near_rows_1 == 0
        assert analysis.near_rows_2 == 0

    def test_maximal_zero_diff_blocks_are_extracted_deterministically(self) -> None:
        analysis = analyze_diff_column(
            [
                "00011111",
                "00011111",
                "11100000",
                "11100000",
            ]
        )

        assert analysis.full_bit_labels == ()
        assert analysis.largest_partial_block_area == 10
        assert analysis.largest_partial_block_rows == 2
        assert analysis.largest_partial_block_bits == 5
        assert analysis.sum_partial_block_areas == 16
        assert analysis.maximal_zero_diff_blocks[0].row_indices == (2, 3)
        assert analysis.maximal_zero_diff_blocks[0].bit_labels == (
            "b4",
            "b3",
            "b2",
            "b1",
            "b0",
        )
        assert analysis.maximal_zero_diff_blocks[1].row_indices == (0, 1)
        assert analysis.maximal_zero_diff_blocks[1].bit_labels == ("b7", "b6", "b5")

    def test_exact_and_near_row_counts_are_computed_from_hamming_weights(self) -> None:
        analysis = analyze_diff_column(
            [
                "00000000",
                "00000001",
                "00000011",
                "11111111",
            ]
        )

        assert analysis.row_hamming_weights == (0, 1, 2, 8)
        assert analysis.exact_row_indices == (0,)
        assert analysis.near_row_indices_1 == (1,)
        assert analysis.near_row_indices_2 == (2,)
        assert analysis.exact_rows == 1
        assert analysis.near_rows_1 == 1
        assert analysis.near_rows_2 == 1

    def test_secondary_features_aggregate_deterministically(self) -> None:
        features = extract_visible_candidate_features(
            primary_diffs=["00000000", "00000001", "00000011"],
            secondary_diffs={
                "Step_B": ["00011111", "00011111"],
                "Step_A": ["11100000", "11100000"],
            },
        )

        assert [name for name, _ in features.secondary] == ["Step_A", "Step_B"]
        assert features.primary_full_bits == 6
        assert features.largest_primary_partial_block_area == 18
        assert features.largest_primary_partial_block_rows == 3
        assert features.largest_primary_partial_block_bits == 6
        assert features.sum_primary_partial_block_areas == 32
        assert features.secondary_full_bits_total == 8
        assert features.secondary_partial_block_area_total == 16
        assert features.primary_exact_rows == 1
        assert features.primary_near_rows_1 == 1
        assert features.primary_near_rows_2 == 1

    def test_build_visible_candidate_features_ignores_unknown_target_rows(self) -> None:
        features = build_visible_candidate_features(
            candidate_values=["00000000", "00000000", "00000000", "?"],
            out_values=["00000000", "00000001", "00000011", "?"],
            previous_steps={
                "Step_B": ["00011111", "00011111", "?", "?"],
                "Step_A": ["11100000", "11100000", "?", "?"],
            },
            example_count=3,
        )

        assert features.primary.example_count == 3
        assert features.primary.row_hamming_weights == (0, 1, 2)
        assert features.primary_full_bits == 6
        assert features.secondary_full_bits_total == 8
        assert features.secondary_partial_block_area_total == 16

    def test_scheduler_features_can_be_derived_from_relation_evidence(self) -> None:
        candidate_values = ["00000000", "00000000", "00000000", "?"]
        out_values = ["00000000", "00000001", "00000011", "?"]
        previous_steps = {
            "Step_B": ["00011111", "00011111", "?", "?"],
            "Step_A": ["11100000", "11100000", "?", "?"],
        }

        direct = build_visible_candidate_features(
            candidate_values=candidate_values,
            out_values=out_values,
            previous_steps=previous_steps,
            example_count=3,
        )
        evidence_bundle = build_candidate_evidence_bundle(
            candidate_label="SHL_1",
            candidate_expression="SHL_1(IN)",
            candidate_values=candidate_values,
            in_values=["10110001", "11110000", "10101010", "?"],
            out_values=out_values,
            previous_steps=previous_steps,
            example_count=3,
        )

        primary_relation = next(
            relation
            for relation in evidence_bundle.relation_evidence
            if relation.target_column == "OUT"
        )
        secondary_relations = tuple(
            relation
            for relation in evidence_bundle.relation_evidence
            if relation.target_column != "OUT"
        )

        assert extract_visible_candidate_features_from_relation_evidence(
            primary_relation=primary_relation,
            secondary_relations=secondary_relations,
        ) == direct

    def test_rank_visible_candidates_can_score_from_prebuilt_evidence(
        self, monkeypatch
    ) -> None:
        candidate = _visible_candidate(
            label="SHL_1",
            expression="SHL_1(IN)",
            values=["00000000", "00000000", "?"],
            consumed_node_ids=(1,),
        )
        evidence_bundle = build_candidate_evidence_bundle(
            candidate_label=candidate.label,
            candidate_expression=candidate.expression,
            candidate_values=candidate.values,
            in_values=["10110001", "11110000", "?"],
            out_values=["00000000", "00000000", "?"],
            previous_steps={},
            example_count=2,
        )

        def _fail_direct_recompute(**_: object) -> VisibleCandidateFeatures:
            raise AssertionError("direct value-diff feature extraction should be bypassed")

        monkeypatch.setattr(
            candidates_module,
            "build_visible_candidate_features",
            _fail_direct_recompute,
        )

        ranked = rank_visible_candidates(
            visible_candidates=[candidate],
            out_values=["00000000", "00000000", "?"],
            previous_steps={},
            example_count=2,
            candidate_evidence_bundles={(candidate.label, candidate.expression): evidence_bundle},
        )

        assert ranked[0].features == build_visible_candidate_features_from_evidence_bundle(
            evidence_bundle
        )


class TestVisibleRanking:
    def test_visible_score_bounds_are_computed_from_feature_limits(self) -> None:
        bounds = build_visible_score_bounds(example_count=3, secondary_count=2)
        assert bounds == (8, 24, 3, 8, 72, 16, 144, 3, 3, 3)

    def test_packed_score_preserves_lexicographic_order(self) -> None:
        bounds = build_visible_score_bounds(example_count=3, secondary_count=1)
        higher = (6, 10, 2, 5, 20, 0, 0, 1, 1, 0)
        lower = (6, 10, 2, 5, 19, 8, 72, 3, 3, 3)

        assert higher > lower
        assert pack_visible_score_vector(higher, bounds) > pack_visible_score_vector(
            lower, bounds
        )

    def test_primary_full_bits_dominate_lower_priority_features(self) -> None:
        bounds = build_visible_score_bounds(example_count=3, secondary_count=0)
        stronger_primary = (5, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        weaker_primary = (4, 24, 3, 8, 72, 0, 0, 3, 3, 3)

        assert pack_visible_score_vector(
            stronger_primary, bounds
        ) > pack_visible_score_vector(weaker_primary, bounds)

    def test_rank_visible_candidates_breaks_exact_ties_by_consumed_ids_then_label(
        self,
    ) -> None:
        low_id = _visible_candidate(
            label="B",
            expression="B(IN)",
            values=["00000000", "00000000"],
            consumed_node_ids=(1,),
        )
        high_id = _visible_candidate(
            label="A",
            expression="A(IN)",
            values=["00000000", "00000000"],
            consumed_node_ids=(2,),
        )
        same_id_later_label = _visible_candidate(
            label="C",
            expression="C(IN)",
            values=["00000000", "00000000"],
            consumed_node_ids=(2,),
        )

        ranked = rank_visible_candidates(
            visible_candidates=[same_id_later_label, high_id, low_id],
            out_values=["00000000", "00000000", "?"],
            previous_steps={},
            example_count=2,
        )

        assert [entry.candidate.label for entry in ranked] == ["B", "A", "C"]

    def test_fused_candidate_can_outrank_direct_candidate(self) -> None:
        direct = _visible_candidate(
            label="SHL_1",
            expression="SHL_1(IN)",
            values=["00000001", "00000001"],
            consumed_node_ids=(1,),
        )
        fused = _visible_candidate(
            label="NOT_SHL_1",
            expression="NOT_SHL_1(IN)",
            values=["00000000", "00000000"],
            consumed_node_ids=(1, 2),
            operator="NOT_SHL",
        )

        ranked = rank_visible_candidates(
            visible_candidates=[direct, fused],
            out_values=["00000000", "00000000", "?"],
            previous_steps={},
            example_count=2,
        )

        assert [entry.candidate.label for entry in ranked] == ["NOT_SHL_1", "SHL_1"]
        assert ranked[0].packed_score > ranked[1].packed_score

    def test_build_visible_candidate_ranking_pads_negatives_from_visible_sources(
        self,
    ) -> None:
        only_candidate = _visible_candidate(
            label="SHL_1",
            expression="SHL_1(IN)",
            values=["00000000", "00000000"],
            consumed_node_ids=(1,),
        )

        ranking = build_visible_candidate_ranking(
            visible_candidates=[only_candidate],
            visible_source_values={"IN": ["10110001", "11110000", "?"]},
            out_values=["00000000", "00000000", "?"],
            previous_steps={},
            example_count=2,
        )

        assert ranking.preferred.candidate.label == "SHL_1"
        assert ranking.positives == ()
        assert len(ranking.negatives) == 2
        assert all(
            candidate.expression != "SHL_1(IN)" for candidate in ranking.negatives
        )
        assert all(candidate.expression.endswith("(IN)") for candidate in ranking.negatives)

    def test_score_vector_matches_phase_two_features(self) -> None:
        features = extract_visible_candidate_features(
            primary_diffs=["00000000", "00000001", "00000011"],
            secondary_diffs={"Step_A": ["11100000", "11100000"]},
        )

        assert build_visible_score_vector(features) == (6, 18, 3, 6, 32, 5, 10, 1, 1, 1)


class TestCandidateSet:
    def test_candidate_set_contains_winner_and_negatives(self) -> None:
        mask = ResidualMask(("0", "0", "0", "0", "0", "0", "0", "0"))
        winner = Candidate(
            node_id=1,
            operator="SHL",
            amount=1,
            label="SHL_1",
            values=["01100010"],
            support=mask,
            is_on_formula=True,
        )
        negs = [
            Candidate(
                node_id=-1,
                operator="NOT",
                amount=None,
                label="NOT",
                values=["01001110"],
                support=ResidualMask.unknown(),
                is_on_formula=False,
            )
        ]
        cs = CandidateSet(winner=winner, positives=[], negatives=negs)
        assert cs.winner == winner
        assert len(cs.negatives) == 1
