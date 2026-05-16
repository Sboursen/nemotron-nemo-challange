"""Tests for the multi-phase generator."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

import procedural_reasoner.generator_v2 as generator_module
from procedural_reasoner.candidates import (
    Phase06ShownCandidates,
    RankedVisibleCandidate,
    VisibleCandidate,
)
from procedural_reasoner.generator_v2 import (
    CandidatePhaseInput,
    GeneratorConfig,
    ObservationPhaseInput,
    _build_grounded_step_summary,
    _assert_candidate_phase_refs,
    _validate_phase_input,
    generate_cot_v2,
    write_problem_artifacts,
)
from procedural_reasoner.investigation_loader import InvestigationRow
from procedural_reasoner.llm_client import LLMConfig, LLMResponse
from procedural_reasoner.residuals import ResidualMask
from procedural_reasoner.step_state import CandidateRecord, VisibleColumnRecord

VALID_OBSERVATION = {
    "observations": {
        "pattern_claims": [
            {
                "claim_id": "C1",
                "evidence_refs": ["P1"],
                "matched_examples": [
                    {
                        "row_id": "Row_0",
                        "source_value": "01010001",
                        "target_value": "11011101",
                        "observed_bits": "01 -> 11",
                    }
                ],
                "excluded_examples": [
                    {
                        "row_id": "Row_1",
                        "source_value": "00001001",
                        "target_value": "01101101",
                        "observed_bits": "00 -> 01",
                    }
                ],
                "summary": "Upper bits are remapped into altered output positions.",
                "exception_analysis": "Exception at Row_1.",
                "implication_for_search": "Consider shifts.",
            }
        ],
        "operation_hypotheses": [
            {
                "hypothesis_id": "H1",
                "name": "shift-like movement with inversion",
                "family_tags": [
                    "shift_left",
                    "bitwise_not",
                    "partial_preservation",
                ],
                "parameter_guess": [7],
                "summary": "Row_0 keeps the shifted upper slice visible, while Row_1 shows that a plain shift family still needs extra repair.",
                "evidence_refs": ["P1", "C1"],
                "supported_rows": ["Row_0"],
                "excluded_rows": ["Row_1"],
                "matched_examples": [
                    {
                        "row_id": "Row_0",
                        "input": "01010001",
                        "output": "11011101",
                        "claim": "The top region looks moved and flipped.",
                    }
                ],
                "excluded_examples": [
                    {
                        "row_id": "Row_1",
                        "input": "00001001",
                        "output": "01101101",
                        "claim": "This row breaks a plain logical shift explanation.",
                    }
                ],
                "transformation_description": "A shift-family move explains part of the trace but inversion or mixing is also visible.",
                "exception_analysis": "Exception at Row_1.",
                "implication_for_search": "Focus on shifts.",
            }
        ],
    }
}


def _candidate_payload(candidates: list[dict[str, object]]) -> str:
    return json.dumps({"candidates": candidates})


def _candidate_eval(
    *,
    candidate_id: str,
    label: str,
    expression: str,
    matched: bool,
) -> dict[str, object]:
    return {
        "candidate_id": candidate_id,
        "label": label,
        "expression": expression,
        "summary": "fit",
        "observation_refs": ["C1", "P1"] if matched else ["C1"],
        "candidate_refs": ["CR1"],
        "matched_examples": [
            {
                "row_id": "Row_0",
                "candidate_value": "10101110",
                "target_value": "11011101",
                "why_it_matches": "fit",
            }
        ]
        if matched
        else [],
        "excluded_examples": []
        if matched
        else [
            {
                "row_id": "Row_1",
                "candidate_value": "00010010",
                "target_value": "01101101",
                "why_it_fails": "fit",
            }
        ],
        "exception_analysis": "fit",
        "implication_for_search": "fit",
    }


STEP_1_CANDIDATES = _candidate_payload(
    [
        _candidate_eval(
            candidate_id="Step_1_Cand_1",
            label="NOT_SHL_7",
            expression="NOT_SHL_7(IN)",
            matched=True,
        ),
        _candidate_eval(
            candidate_id="Step_1_Cand_2",
            label="SHL_1",
            expression="SHL_1(IN)",
            matched=True,
        ),
        _candidate_eval(
            candidate_id="Step_1_Cand_3",
            label="ROTL_1",
            expression="ROTL_1(IN)",
            matched=False,
        ),
    ]
)
STEP_1_DEDUCTION = json.dumps(
    {
        "summary": "Both eligible candidates must be materialized together.",
        "matched_examples": [
            {
                "row_id": "Row_0",
                "candidate_value": "1",
                "target_value": "1",
                "why_it_matches": "ok",
            }
        ],
        "excluded_examples": [],
        "exception_analysis": "none",
        "implication_for_search": "ok",
        "materialized_candidate_ids": ["Step_1_Cand_1", "Step_1_Cand_2"],
    }
)
STEP_2_CANDIDATES = _candidate_payload(
    [
        _candidate_eval(
            candidate_id="Step_2_Cand_1",
            label="XOR",
            expression="XOR(Col_2,Col_1)",
            matched=True,
        )
    ]
)
STEP_2_DEDUCTION = json.dumps(
    {
        "summary": "The visible columns combine to the final output.",
        "matched_examples": [
            {
                "row_id": "Row_0",
                "candidate_value": "1",
                "target_value": "1",
                "why_it_matches": "ok",
            }
        ],
        "excluded_examples": [],
        "exception_analysis": "none",
        "implication_for_search": "ok",
        "materialized_candidate_ids": ["Step_2_Cand_1"],
    }
)
FINAL_REWRITE = json.dumps(
    {
        "target_problem": "Use Step_1 and Step_2 to derive the target output for `00110100`.",
        "steps": [
            {
                "step_id": "Step_1",
                "observations": "Step_1 keeps the visible upper-slice mismatch grounded across Row_0 and Row_1.",
                "candidate_evaluation": "Step_1_Cand_1 -> NOT_SHL_7(IN) and Step_1_Cand_2 -> SHL_1(IN) preserve the grounded expressions while Step_1_Cand_3 -> ROTL_1(IN) remains the explicit contrast on Row_1.",
                "materialization_decision": "Materialize Step_1_Cand_1 as Col_1 and Step_1_Cand_2 as Col_2.",
            },
            {
                "step_id": "Step_2",
                "observations": "Step_2 compares Col_1 and Col_2 against OUT and preserves the grounded XOR relationship.",
                "candidate_evaluation": "Step_2_Cand_1 -> XOR(Col_2,Col_1) keeps the exact XOR expression over Col_2 and Col_1.",
                "materialization_decision": "Materialize Step_2_Cand_1 as Col_3 to complete the grounded formula.",
            },
        ],
        "formula_assembly": "The grounded formula applies Col_1, Col_2, and Col_3 in order without changing the solver-owned structure.",
        "final_answer": "\\boxed{10010111}",
    }
)


def _response_raw(
    content: str,
    *,
    response_id: str,
    model: str = "test-model",
    message_extras: dict[str, object] | None = None,
) -> dict[str, object]:
    message = {"role": "assistant", "content": content}
    if message_extras is not None:
        message.update(message_extras)
    return {
        "id": response_id,
        "object": "chat.completion",
        "created": 123,
        "model": model,
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        "choices": [
            {
                "index": 0,
                "message": message,
                "finish_reason": "stop",
            }
        ],
    }


SAMPLE_ROW = InvestigationRow(
    id="00066667",
    examples=[
        {"input_value": "01010001", "output_value": "11011101"},
        {"input_value": "00001001", "output_value": "01101101"},
    ],
    target="00110100",
    gold_answer="10010111",
    phase_label="phase2_binary",
    chosen_formula="XOR(SHL1(IN),NOT(SHL7(IN)))",
)


def _ranked(candidate: VisibleCandidate, score: int = 100) -> RankedVisibleCandidate:
    return RankedVisibleCandidate(
        candidate=candidate,
        packed_score=score,
        support=ResidualMask.unknown(),
        example_mask=0,
        out_mask=0,
    )


def _mock_shown_candidates(*args, **kwargs) -> Phase06ShownCandidates:
    candidates = kwargs["visible_candidates"]
    by_label = {candidate.label: candidate for candidate in candidates}
    if {"NOT_SHL_7", "SHL_1"} <= set(by_label):
        contrast = VisibleCandidate(
            label="ROTL_1",
            expression="ROTL_1(IN)",
            rows=["10100010", "00010010", "01101000"],
            operator="ROTL",
            amount=1,
            is_on_formula=False,
            consumed_node_ids=(),
            source_node_ids=(),
            raw_expression="ROTL_1(IN)",
        )
        return Phase06ShownCandidates(
            eligible=(
                _ranked(by_label["NOT_SHL_7"], 100),
                _ranked(by_label["SHL_1"], 99),
            ),
            contrast=_ranked(contrast, 98),
        )
    xor_candidate = next(
        candidate for candidate in candidates if candidate.label == "XOR"
    )
    return Phase06ShownCandidates(
        eligible=(_ranked(xor_candidate, 100),), contrast=None
    )


def _mock_client() -> MagicMock:
    mock_client = MagicMock()
    mock_client.chat.side_effect = [
        LLMResponse(
            content=json.dumps(VALID_OBSERVATION),
            raw=_response_raw(
                json.dumps(VALID_OBSERVATION),
                response_id="resp-observation-1",
                message_extras={"reasoning": "trace-backed observation summary"},
            ),
        ),
        LLMResponse(
            content=STEP_1_CANDIDATES,
            raw=_response_raw(STEP_1_CANDIDATES, response_id="resp-candidate-1"),
        ),
        LLMResponse(
            content=STEP_1_DEDUCTION,
            raw=_response_raw(STEP_1_DEDUCTION, response_id="resp-deduction-1"),
        ),
        LLMResponse(
            content=json.dumps(VALID_OBSERVATION),
            raw=_response_raw(
                json.dumps(VALID_OBSERVATION),
                response_id="resp-observation-2",
            ),
        ),
        LLMResponse(
            content=STEP_2_CANDIDATES,
            raw=_response_raw(STEP_2_CANDIDATES, response_id="resp-candidate-2"),
        ),
        LLMResponse(
            content=STEP_2_DEDUCTION,
            raw=_response_raw(STEP_2_DEDUCTION, response_id="resp-deduction-2"),
        ),
        LLMResponse(
            content=FINAL_REWRITE,
            raw=_response_raw(FINAL_REWRITE, response_id="resp-rewrite"),
        ),
    ]
    return mock_client


class TestGenerateCotV2:
    def test_phase_input_validation_rejects_unknown_cells_before_prompt_send(
        self,
    ) -> None:
        with pytest.raises(ValueError):
            _validate_phase_input(
                ObservationPhaseInput,
                {
                    "step_id": "Step_1",
                    "visible_columns": [
                        {"column_id": "IN", "kind": "input"},
                        {"column_id": "OUT", "kind": "output"},
                    ],
                    "rows": [
                        {
                            "row_id": "Row_0",
                            "kind": "example",
                            "cells": {"IN": "?", "OUT": "01010101"},
                        }
                    ],
                    "pattern_definitions": [],
                    "relation_evidence": [],
                },
            )

    def test_candidate_phase_ref_assertion_rejects_dangling_refs(self) -> None:
        with pytest.raises(ValueError):
            _assert_candidate_phase_refs(
                {
                    "step_id": "Step_1",
                    "observation_output": {
                        "observations": {
                            "pattern_claims": [
                                {"claim_id": "C1", "evidence_refs": ["P1"]}
                            ],
                            "operation_hypotheses": [],
                        }
                    },
                    "candidates": [
                        {
                            "candidate_id": "Step_1_Cand_1",
                            "label": "SHL_1",
                            "expression": "SHL_1(IN)",
                            "source_column_ids": ["IN"],
                            "rows": [
                                {
                                    "row_id": "Row_0",
                                    "kind": "example",
                                    "cells": {
                                        "IN": "01010101",
                                        "OUT": "10101010",
                                        "SHL_1(IN)": "10101010",
                                    },
                                },
                                {
                                    "row_id": "Row_target",
                                    "kind": "target",
                                    "cells": {
                                        "IN": "00110100",
                                        "OUT": "?",
                                        "SHL_1(IN)": "01101000",
                                    },
                                },
                            ],
                            "observation_refs": ["H9"],
                            "pattern_definitions": [{"pattern_id": "CP1"}],
                            "relation_evidence": [{"relation_id": "CR1"}],
                        }
                    ],
                }
            )

    def test_candidate_phase_target_expression_cell_rejects_unknown(self) -> None:
        with pytest.raises(ValueError):
            _validate_phase_input(
                CandidatePhaseInput,
                {
                    "step_id": "Step_1",
                    "observation_output": {"observations": {}},
                    "candidates": [
                        {
                            "candidate_id": "Step_1_Cand_1",
                            "label": "SHL_1",
                            "expression": "SHL_1(IN)",
                            "source_column_ids": ["IN"],
                            "rows": [
                                {
                                    "row_id": "Row_0",
                                    "kind": "example",
                                    "cells": {
                                        "IN": "01010101",
                                        "OUT": "10101010",
                                        "SHL_1(IN)": "10101010",
                                    },
                                },
                                {
                                    "row_id": "Row_target",
                                    "kind": "target",
                                    "cells": {
                                        "IN": "00110100",
                                        "OUT": "?",
                                        "SHL_1(IN)": "?",
                                    },
                                },
                            ],
                            "observation_refs": ["C1", "H1"],
                            "pattern_definitions": [{"pattern_id": "CP1"}],
                            "relation_evidence": [{"relation_id": "CR1"}],
                        }
                    ],
                },
            )

    def test_grounded_step_summary_keeps_only_materialized_and_explicit_contrast_candidates(
        self,
    ) -> None:
        candidate_payload = {
            "candidates": [
                _candidate_eval(
                    candidate_id="Step_1_Cand_1",
                    label="NOT_SHL_7",
                    expression="NOT_SHL_7(IN)",
                    matched=True,
                ),
                _candidate_eval(
                    candidate_id="Step_1_Cand_2",
                    label="SHL_1",
                    expression="SHL_1(IN)",
                    matched=True,
                ),
                _candidate_eval(
                    candidate_id="Step_1_Cand_3",
                    label="ROTL_1",
                    expression="ROTL_1(IN)",
                    matched=False,
                ),
                _candidate_eval(
                    candidate_id="Step_1_Cand_4",
                    label="SHR_1",
                    expression="SHR_1(IN)",
                    matched=False,
                ),
            ]
        }
        deduction_payload = json.loads(STEP_1_DEDUCTION)
        materialized_columns = (
            VisibleColumnRecord(
                column_id="Col_1",
                expression="NOT_SHL_7(IN)",
                raw_expression="NOT_SHL_7(IN)",
                rows=("10101110", "11110110", "11111111"),
                produced_by_step_id="Step_1",
                consumed_node_ids=(1,),
                source_column_ids=("IN",),
                creation_index=1,
                diff_column_id="Diff_Col_1_X_OUT",
            ),
            VisibleColumnRecord(
                column_id="Col_2",
                expression="SHL_1(IN)",
                raw_expression="SHL_1(IN)",
                rows=("10100010", "00010010", "01101000"),
                produced_by_step_id="Step_1",
                consumed_node_ids=(2,),
                source_column_ids=("IN",),
                creation_index=2,
                diff_column_id="Diff_Col_2_X_OUT",
            ),
        )
        selected_candidates = [
            CandidateRecord(
                candidate_id="Step_1_Cand_1",
                label="NOT_SHL_7",
                expression="NOT_SHL_7(IN)",
                raw_expression="NOT_SHL_7(IN)",
                rows=("10101110", "11110110", "11111111"),
                operator="SHL",
                base_operator="SHL",
                amount=7,
                is_negated=True,
                definition_key="NOT_SHL_7",
                definition_keys=("NOT_SHL_7",),
                source_labels=("IN",),
                source_expressions=("IN",),
                is_on_formula=True,
                consumed_node_ids=(1,),
                source_node_ids=(0,),
            ),
            CandidateRecord(
                candidate_id="Step_1_Cand_2",
                label="SHL_1",
                expression="SHL_1(IN)",
                raw_expression="SHL_1(IN)",
                rows=("10100010", "00010010", "01101000"),
                operator="SHL",
                base_operator="SHL",
                amount=1,
                is_negated=False,
                definition_key="SHL_1",
                definition_keys=("SHL_1",),
                source_labels=("IN",),
                source_expressions=("IN",),
                is_on_formula=True,
                consumed_node_ids=(2,),
                source_node_ids=(0,),
            ),
        ]

        grounded = _build_grounded_step_summary(
            step_id="Step_1",
            observation_payload=VALID_OBSERVATION,
            candidate_payload=candidate_payload,
            deduction_payload=deduction_payload,
            materialized_columns=materialized_columns,
            selected_candidates=selected_candidates,
            non_eligible_contrast_candidate_id="Step_1_Cand_3",
        )

        assert [
            candidate.candidate_id for candidate in grounded.candidate_summaries
        ] == ["Step_1_Cand_1", "Step_1_Cand_2", "Step_1_Cand_3"]
        assert all(
            candidate.candidate_id != "Step_1_Cand_4"
            for candidate in grounded.candidate_summaries
        )

    def test_success_path_materializes_full_eligible_set_and_records_step_state(
        self,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        assert mock_client.chat.call_count == 7
        assert len(result.steps) == 2
        assert result.steps[0].eligible_candidate_ids == (
            "Step_1_Cand_1",
            "Step_1_Cand_2",
        )
        assert result.steps[0].non_eligible_contrast_candidate_id == "Step_1_Cand_3"
        assert [
            column.column_id for column in result.steps[0].materialized_columns
        ] == [
            "Col_1",
            "Col_2",
        ]
        assert [
            column.expression for column in result.steps[0].materialized_columns
        ] == [
            "NOT_SHL_7(IN)",
            "SHL_1(IN)",
        ]
        assert result.steps[0].materialized_columns[0].source_column_ids == ("IN",)
        assert result.steps[0].reasoning_step is not None
        assert result.steps[0].reasoning_step.materialized_column_ids == (
            "Col_1",
            "Col_2",
        )
        assert result.steps[0].candidate_input is not None
        assert (
            result.steps[0].candidate_input["candidates"][0]["candidate_id"]
            == "Step_1_Cand_1"
        )
        assert (
            "H1" in result.steps[0].candidate_input["candidates"][0]["observation_refs"]
        )
        assert result.steps[0].candidate_evaluations[0].candidate_id == "Step_1_Cand_1"
        assert result.steps[0].candidate_input["candidates"][0][
            "source_column_ids"
        ] == ["IN"]
        assert result.steps[0].deduction_input is not None
        assert result.steps[0].deduction_input["candidates"] == [
            {
                "candidate_id": "Step_1_Cand_1",
                "expression": "NOT_SHL_7(IN)",
                "role": "eligible",
            },
            {
                "candidate_id": "Step_1_Cand_2",
                "expression": "SHL_1(IN)",
                "role": "eligible",
            },
            {
                "candidate_id": "Step_1_Cand_3",
                "expression": "ROTL_1(IN)",
                "role": "non_eligible_contrast",
            },
        ]
        assert result.steps[0].deduction_input["eligible_candidate_ids"] == [
            "Step_1_Cand_1",
            "Step_1_Cand_2",
        ]
        assert (
            result.steps[0].deduction_input["non_eligible_contrast_candidate_id"]
            == "Step_1_Cand_3"
        )
        assert result.steps[1].non_eligible_contrast_candidate_id is None
        assert result.steps[0].scheduler_diagnostics["shown_candidate_order"] == [
            "Step_1_Cand_1",
            "Step_1_Cand_2",
            "Step_1_Cand_3",
        ]
        assert result.steps[0].scheduler_diagnostics[
            "returned_materialized_candidate_ids"
        ] == [
            "Step_1_Cand_1",
            "Step_1_Cand_2",
        ]
        assert (
            result.steps[0].scheduler_diagnostics["post_step_finality"]["status"]
            == "not_final"
        )
        assert result.grounded_problem_summary is not None
        assert result.rewrite_record is not None
        assert result.rewrite_diagnostics["status"] == "validated"
        assert result.cot is not None
        assert "### Target_Problem" in result.cot
        assert "### Formula_Assembly" in result.cot
        assert "### Target_Calculation" in result.cot
        assert "### Final_Answer" in result.cot
        assert "Step_1 / Col_1: `NOT_SHL_7(IN)` -> `11111111`" in result.cot
        assert result.cot.strip().endswith("### Final_Answer\n\n\\boxed{10010111}")

    def test_out_of_order_deduction_materialization_rejects_generation(
        self,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=json.dumps(VALID_OBSERVATION), raw={}),
            LLMResponse(content=STEP_1_CANDIDATES, raw={}),
            LLMResponse(
                content=json.dumps(
                    {
                        **json.loads(STEP_1_DEDUCTION),
                        "materialized_candidate_ids": [
                            "Step_1_Cand_2",
                            "Step_1_Cand_1",
                        ],
                    }
                ),
                raw={},
            ),
        ]

        result = generate_cot_v2(
            SAMPLE_ROW,
            GeneratorConfig(llm_config=LLMConfig(model="test-model")),
            client=mock_client,
        )

        assert not result.success
        assert result.error is not None
        assert "Deduction response validation failed" in result.error
        assert "preserve the exact eligible_candidate_ids order" in result.error

    def test_deterministic_fallback_materializes_all_eligible_candidates(
        self,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        config = GeneratorConfig()
        result = generate_cot_v2(SAMPLE_ROW, config, client=None)

        assert result.success
        assert len(result.steps) == 2
        assert [
            column.expression for column in result.steps[0].materialized_columns
        ] == [
            "NOT_SHL_7(IN)",
            "SHL_1(IN)",
        ]
        assert result.steps[0].grounded_step_summary is not None
        assert result.rewrite_record is None
        assert result.rewrite_diagnostics["status"] == "not_requested"
        assert result.steps[1].materialized_columns[0].expression == "XOR(Col_2,Col_1)"
        assert "No validated observation narrative was recorded" in result.cot
        assert "No validated candidate-evaluation narrative was recorded" in result.cot

    def test_post_step_multiple_final_candidates_raise_invariant_failure(
        self,
        monkeypatch: MagicMock,
    ) -> None:
        def ambiguous_shown_candidates(*args, **kwargs) -> Phase06ShownCandidates:
            candidates = kwargs["visible_candidates"]
            eligible = tuple(
                _ranked(
                    VisibleCandidate(
                        label=f"ALT_{index}",
                        expression=f"ALT_{index}(IN)",
                        rows=["11011101", "01101101", "10010111"],
                        operator="SHL",
                        amount=index,
                        is_on_formula=True,
                        consumed_node_ids=(index,),
                        source_node_ids=(index,),
                        raw_expression=f"ALT_RAW_{index}(IN)",
                    ),
                    100 - index,
                )
                for index, _ in enumerate(candidates[:2], start=1)
            )
            return Phase06ShownCandidates(eligible=eligible, contrast=None)

        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            ambiguous_shown_candidates,
        )

        result = generate_cot_v2(SAMPLE_ROW, GeneratorConfig(), client=None)

        assert not result.success
        assert result.error is not None
        assert "multiple_distinct_final_candidates_after_step" in result.error

    def test_write_problem_artifacts_persists_structured_phase_state(
        self,
        tmp_path: Path,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        problem_dir = write_problem_artifacts(tmp_path, SAMPLE_ROW, result)

        first_step_dir = problem_dir / "step_01_Step_1"
        semantic_payload = json.loads(
            (first_step_dir / "semantic_state.json").read_text()
        )
        assert semantic_payload["step_label"] == "Step_1"
        assert semantic_payload["reasoning_step"]["step_id"] == "Step_1"
        assert semantic_payload["reasoning_step"]["materialized_column_ids"] == [
            "Col_1",
            "Col_2",
        ]
        assert semantic_payload["observation_input"]["step_id"] == "Step_1"
        assert (
            semantic_payload["candidate_input"]["candidates"][0]["candidate_id"]
            == "Step_1_Cand_1"
        )
        assert (
            semantic_payload["candidate_evaluations"][0]["candidate_id"]
            == "Step_1_Cand_1"
        )
        assert semantic_payload["deduction_input"]["eligible_candidate_ids"] == [
            "Step_1_Cand_1",
            "Step_1_Cand_2",
        ]
        assert "preferred_expression" not in semantic_payload
        assert "chosen_expression" not in semantic_payload
        assert semantic_payload["scheduler_diagnostics"]["shown_candidate_order"] == [
            "Step_1_Cand_1",
            "Step_1_Cand_2",
            "Step_1_Cand_3",
        ]
        grounded_step_payload = json.loads(
            (first_step_dir / "grounded_step_summary.json").read_text()
        )
        assert grounded_step_payload["materialized_columns"] == [
            {
                "column_id": "Col_1",
                "candidate_id": "Step_1_Cand_1",
                "expression": "NOT_SHL_7(IN)",
                "source_column_ids": ["IN"],
                "diff_column_id": "Diff_Col_1_X_OUT",
                "target_value": "11111111",
            },
            {
                "column_id": "Col_2",
                "candidate_id": "Step_1_Cand_2",
                "expression": "SHL_1(IN)",
                "source_column_ids": ["IN"],
                "diff_column_id": "Diff_Col_2_X_OUT",
                "target_value": "01101000",
            },
        ]
        grounded_problem_payload = json.loads(
            (problem_dir / "grounded_problem_summary.json").read_text()
        )
        assert grounded_problem_payload["problem_id"] == SAMPLE_ROW.id
        rewrite_payload = json.loads((problem_dir / "rewrite_record.json").read_text())
        assert rewrite_payload["steps"][0]["step_id"] == "Step_1"
        observation_response_payload = json.loads(
            (first_step_dir / "observation_response.json").read_text()
        )
        assert (
            observation_response_payload["observations"]["pattern_claims"][0][
                "claim_id"
            ]
            == "C1"
        )
        observation_meta_payload = json.loads(
            (first_step_dir / "observation_response_meta.json").read_text()
        )
        assert observation_meta_payload["id"] == "resp-observation-1"
        assert observation_meta_payload["message_extras"] == {
            "reasoning": "trace-backed observation summary"
        }
        assert not (first_step_dir / "observation_response_raw.txt").exists()
        assert (
            json.loads((first_step_dir / "candidate_response.json").read_text())[
                "candidates"
            ][0]["candidate_id"]
            == "Step_1_Cand_1"
        )
        assert json.loads((first_step_dir / "deduction_response.json").read_text())[
            "materialized_candidate_ids"
        ] == ["Step_1_Cand_1", "Step_1_Cand_2"]
        assert (
            json.loads((problem_dir / "rewrite_response.json").read_text())["steps"][0][
                "step_id"
            ]
            == "Step_1"
        )
        assert json.loads((problem_dir / "rewrite_response_meta.json").read_text())[
            "id"
        ] == ("resp-rewrite")
        assert not (first_step_dir / "compaction_record.json").exists()
        assert not (first_step_dir / "compaction_prompt.md").exists()
        assert not (first_step_dir / "compaction_response.md").exists()

    def test_write_problem_artifacts_uses_raw_text_fallback_only_when_unparsed(
        self,
        tmp_path: Path,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        mock_client = _mock_client()
        config = GeneratorConfig(llm_config=LLMConfig(model="test-model"))
        result = generate_cot_v2(SAMPLE_ROW, config, client=mock_client)

        assert result.success
        result.steps[0].candidate_response = "not valid json"
        result.steps[0].candidate_raw_response = "not valid json"

        problem_dir = write_problem_artifacts(tmp_path, SAMPLE_ROW, result)

        first_step_dir = problem_dir / "step_01_Step_1"
        assert not (first_step_dir / "candidate_response.json").exists()
        assert (first_step_dir / "candidate_response_raw.txt").read_text() == (
            "not valid json"
        )
        assert json.loads(
            (first_step_dir / "candidate_response_meta.json").read_text()
        )["id"] == ("resp-candidate-1")

    def test_invalid_rewrite_uses_fallback_and_persists_diagnostics(
        self,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=json.dumps(VALID_OBSERVATION), raw={}),
            LLMResponse(content=STEP_1_CANDIDATES, raw={}),
            LLMResponse(content=STEP_1_DEDUCTION, raw={}),
            LLMResponse(content=json.dumps(VALID_OBSERVATION), raw={}),
            LLMResponse(content=STEP_2_CANDIDATES, raw={}),
            LLMResponse(content=STEP_2_DEDUCTION, raw={}),
            LLMResponse(
                content=json.dumps(
                    {
                        **json.loads(FINAL_REWRITE),
                        "steps": [
                            {
                                **json.loads(FINAL_REWRITE)["steps"][0],
                                "observations": "Step_1 introduces unknown Row_9.",
                            },
                            json.loads(FINAL_REWRITE)["steps"][1],
                        ],
                    }
                ),
                raw={},
            ),
        ]

        result = generate_cot_v2(
            SAMPLE_ROW,
            GeneratorConfig(llm_config=LLMConfig(model="test-model")),
            client=mock_client,
        )

        assert result.success
        assert result.rewrite_record is None
        assert result.rewrite_diagnostics["status"] == "fallback"
        assert (
            "validated rewrite rejected"
            in result.rewrite_diagnostics["fallback_reason"]
        )
        assert "### Step_1" in result.cot

    def test_rewrite_missing_grounded_contrast_details_falls_back(
        self,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=json.dumps(VALID_OBSERVATION), raw={}),
            LLMResponse(content=STEP_1_CANDIDATES, raw={}),
            LLMResponse(content=STEP_1_DEDUCTION, raw={}),
            LLMResponse(content=json.dumps(VALID_OBSERVATION), raw={}),
            LLMResponse(content=STEP_2_CANDIDATES, raw={}),
            LLMResponse(content=STEP_2_DEDUCTION, raw={}),
            LLMResponse(
                content=json.dumps(
                    {
                        **json.loads(FINAL_REWRITE),
                        "steps": [
                            {
                                **json.loads(FINAL_REWRITE)["steps"][0],
                                "candidate_evaluation": "Step_1_Cand_1 -> NOT_SHL_7(IN) and Step_1_Cand_2 -> SHL_1(IN) preserve the grounded expressions.",
                            },
                            json.loads(FINAL_REWRITE)["steps"][1],
                        ],
                    }
                ),
                raw={},
            ),
        ]

        result = generate_cot_v2(
            SAMPLE_ROW,
            GeneratorConfig(llm_config=LLMConfig(model="test-model")),
            client=mock_client,
        )

        assert result.success
        assert result.rewrite_record is None
        assert result.rewrite_diagnostics["status"] == "fallback"
        assert "grounded candidate id" in result.rewrite_diagnostics["fallback_reason"]

    def test_rewrite_allows_row_ids_grounded_only_in_candidate_summaries(
        self,
        monkeypatch: MagicMock,
    ) -> None:
        monkeypatch.setattr(
            generator_module,
            "build_phase06_shown_candidates",
            _mock_shown_candidates,
        )

        observation_without_row_1 = json.dumps(
            {
                "observations": {
                    "pattern_claims": [
                        {
                            "claim_id": "C1",
                            "evidence_refs": ["P1"],
                            "matched_examples": [
                                {
                                    "row_id": "Row_0",
                                    "source_value": "01010001",
                                    "target_value": "11011101",
                                    "observed_bits": "01 -> 11",
                                }
                            ],
                            "excluded_examples": [],
                            "summary": "Upper bits are remapped into altered output positions.",
                            "exception_analysis": "No grounded exception is needed here.",
                            "implication_for_search": "Consider shifts.",
                        }
                    ],
                    "operation_hypotheses": [
                        {
                            "hypothesis_id": "H1",
                            "name": "shift-like movement with inversion",
                            "family_tags": [
                                "shift_left",
                                "bitwise_not",
                                "partial_preservation",
                            ],
                            "parameter_guess": [1],
                            "summary": "Row_0 keeps the shifted upper slice visible.",
                            "evidence_refs": ["P1", "C1"],
                            "supported_rows": ["Row_0"],
                            "excluded_rows": [],
                            "matched_examples": [
                                {
                                    "row_id": "Row_0",
                                    "input": "01010001",
                                    "output": "11011101",
                                    "claim": "The top region looks moved and flipped.",
                                }
                            ],
                            "excluded_examples": [],
                            "transformation_description": "A shift-family move explains part of the trace.",
                            "exception_analysis": "No grounded exception is needed here.",
                            "implication_for_search": "Focus on shifts.",
                        }
                    ],
                }
            }
        )
        rewrite_with_candidate_only_row = json.dumps(
            {
                **json.loads(FINAL_REWRITE),
                "steps": [
                    {
                        **json.loads(FINAL_REWRITE)["steps"][0],
                        "observations": "Step_1 keeps the visible upper-slice mismatch grounded.",
                        "candidate_evaluation": "Step_1_Cand_1 -> NOT_SHL_7(IN) and Step_1_Cand_2 -> SHL_1(IN) preserve the grounded expressions while Step_1_Cand_3 -> ROTL_1(IN) remains the explicit contrast on Row_1.",
                    },
                    json.loads(FINAL_REWRITE)["steps"][1],
                ],
            }
        )

        mock_client = MagicMock()
        mock_client.chat.side_effect = [
            LLMResponse(content=observation_without_row_1, raw={}),
            LLMResponse(content=STEP_1_CANDIDATES, raw={}),
            LLMResponse(content=STEP_1_DEDUCTION, raw={}),
            LLMResponse(content=observation_without_row_1, raw={}),
            LLMResponse(content=STEP_2_CANDIDATES, raw={}),
            LLMResponse(content=STEP_2_DEDUCTION, raw={}),
            LLMResponse(content=rewrite_with_candidate_only_row, raw={}),
        ]

        result = generate_cot_v2(
            SAMPLE_ROW,
            GeneratorConfig(llm_config=LLMConfig(model="test-model")),
            client=mock_client,
        )

        assert result.success
        assert result.rewrite_record is not None
        assert result.rewrite_diagnostics["status"] == "validated"
