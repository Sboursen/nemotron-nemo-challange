"""Rewrite and grounding tests."""

from __future__ import annotations

import json
import pytest

from ..contracts.schemas import (
    GroundedCandidateSummary,
    GroundedDeductionSummary,
    GroundedObservation,
    GroundedProblemSummary,
    GroundedStepSummary,
)
from ..rewrite.adapter import RewriteAdapter, RewriteConfig
from ..rewrite.client import OllamaRewriteClient
from ..rewrite.prompts import build_rewrite_prompt, serialize_grounded_summary


def _grounded_problem() -> GroundedProblemSummary:
    return GroundedProblemSummary(
        problem_id="05d58fb3",
        target_input="11110101",
        original_prompt="sample prompt",
        step_summaries=[
            GroundedStepSummary(
                step_id="Step_1",
                observations=[
                    GroundedObservation(
                        claim_id="C1",
                        claim_summary="OUT behaves like a leftward unary transform of IN",
                        evidence_refs=["P1"],
                        hypothesis_summaries=[
                            "shift-left-like: visible rows match a left shift story"
                        ],
                        seed_ids=["S1"],
                    )
                ],
                candidate_summaries=[
                    GroundedCandidateSummary(
                        candidate_id="Step_1_Cand_1",
                        label="Candidate 1",
                        expression="SHL_2(IN)",
                        observation_refs=["C1", "H1", "P1"],
                        candidate_refs=["CR1"],
                        matched_rows=["Row_0", "Row_1"],
                        excluded_rows=[],
                        fit_summary="matched 2/2 visible rows and excluded 0",
                        symbolic_relation="row comparison",
                        decision="materialize",
                        decision_basis="strong_fit",
                    )
                ],
                deduction_summary=GroundedDeductionSummary(
                    materialized_ids=["Step_1_Cand_1"],
                    rejected_ids=[],
                    group_summaries=["sole strongest candidate"],
                    justification="Materialized 1 candidate and rejected 0.",
                    groups=[
                        {
                            "group_id": "G1",
                            "group_basis": "single_best_path",
                            "candidate_ids": ["Step_1_Cand_1"],
                            "observation_refs": ["C1", "H1", "P1"],
                            "candidate_refs": ["CR1"],
                            "justification": "sole strongest candidate",
                        }
                    ],
                ),
                materialized_columns=["SHL_2(IN)"],
                materialized_column_bindings=[
                    {
                        "step_id": "Step_1",
                        "column_id": "Col_1",
                        "candidate_id": "Step_1_Cand_1",
                        "expression": "SHL_2(IN)",
                    }
                ],
                visible_columns={
                    "IN": ["11110101", "00110010"],
                    "OUT": ["11010100", "?"],
                },
                observation_output={
                    "step_id": "Step_1",
                    "detector_records": [
                        {
                            "pattern_id": "P1",
                            "pattern_type": "shifted_slice_equality",
                            "source_column_ids": ["IN"],
                            "target_column_id": "OUT",
                            "source_range": {
                                "start_index": 2,
                                "width": 4,
                                "end_index_exclusive": 6,
                                "machine_indices": [2, 3, 4, 5],
                                "machine_slice": "value[2:6]",
                                "bit_labels": "b5..b2",
                            },
                            "target_range": {
                                "start_index": 0,
                                "width": 4,
                                "end_index_exclusive": 4,
                                "machine_indices": [0, 1, 2, 3],
                                "machine_slice": "value[0:4]",
                                "bit_labels": "b7..b4",
                            },
                        }
                    ],
                },
                candidate_output={
                    "step_id": "Step_1",
                    "candidate_pattern_records": [],
                    "candidate_relation_records": [],
                    "candidates": [
                        {
                            "candidate_id": "Step_1_Cand_1",
                            "label": "Candidate 1",
                            "expression": "SHL_2(IN)",
                            "seed_refs": ["S1"],
                            "observation_refs": ["C1", "H1", "P1"],
                            "candidate_refs": ["CR1"],
                            "matched_rows": ["Row_0", "Row_1"],
                            "excluded_rows": ["Row_2"],
                            "stable_matching_slices": [
                                {"bit_label": "b7..b4", "support_rows": ["Row_0"]}
                            ],
                            "residual_summary": {"residual_reduction_rows": ["Row_0"]},
                            "redundancy_summary": {"redundant_with": []},
                            "complementarity_summary": {
                                "solved_rows_where_visible_columns_fail": ["Row_1"]
                            },
                            "materialization_value_summary": {
                                "candidate_target_value": "11010100"
                            },
                        }
                    ],
                },
                deduction_output={
                    "step_id": "Step_1",
                    "materialized_candidate_ids": ["Step_1_Cand_1"],
                    "rejected_candidate_ids": [],
                    "candidate_decisions": [
                        {
                            "candidate_id": "Step_1_Cand_1",
                            "decision": "materialize",
                            "decision_basis": "strong_fit",
                            "justification": "sparse bounded coverage lineage preserved without private formula claims",
                        }
                    ],
                },
            )
        ],
        final_formula_summary="SHL_2",
        target_evaluation_summary="Evaluating SHL_2 on 11110101 gives 11010100",
        final_answer="11010100",
        final_answer_path={
            "source": "materialized_public_column",
            "step_id": "Step_1",
            "column_id": "Col_1",
            "candidate_id": "Step_1_Cand_1",
            "expression": "SHL_2(IN)",
            "final_answer": "11010100",
        },
    )


def test_rewrite_prompt_covers_grounded_fields_and_example_problem() -> None:
    grounded = _grounded_problem()
    prompt = build_rewrite_prompt(grounded)
    assert "Top-level fields:" in prompt
    assert "Step-level fields:" in prompt
    assert "05d58fb3" in prompt
    assert "final markdown" in prompt
    assert '"final_answer": "11010100"' in prompt
    assert serialize_grounded_summary(grounded) in prompt


def test_rewrite_disabled_returns_grounded_output() -> None:
    text = RewriteAdapter(RewriteConfig(enabled=False)).rewrite(_grounded_problem())
    assert "# Problem 05d58fb3" in text
    assert "## Original Prompt" in text
    assert "sample prompt" in text
    assert "Hypotheses: shift-left-like: visible rows match a left shift story" in text
    assert "Seed ids: S1" in text
    assert "Observation refs: C1, H1, P1" in text
    assert "Candidate refs: CR1" in text
    assert "Symbolic relation: row comparison" in text
    assert "Decision note: sparse bounded coverage lineage" in text
    assert "Public visible columns: IN, OUT" in text
    assert (
        "Bit ranges for P1: IN b5..b2 (value[2:6]) -> OUT b7..b4 (value[0:4])" in text
    )
    assert "Exceptions: Row_2" in text
    assert "Stable matching slices: b7..b4" in text
    assert "Residual evidence:" in text
    assert "Complementarity:" in text
    assert "Public target-row candidate value: 11010100" in text
    assert "## Public Final Path" in text
    assert "Column: Col_1" in text
    assert "## Grounded Summary JSON" in text
    assert '"original_prompt": "sample prompt"' in text
    assert "Answer: 11010100" in text


def test_rewrite_enabled_without_client_fails_clearly() -> None:
    adapter = RewriteAdapter(RewriteConfig(enabled=True, missing_client_policy="error"))
    with pytest.raises(RuntimeError, match="no compatible Ollama-style rewrite client"):
        adapter.rewrite(_grounded_problem())


def test_rewrite_enabled_calls_compatible_client() -> None:
    class StubClient:
        def __init__(self) -> None:
            self.prompt = ""
            self.summary = None

        def rewrite_markdown(
            self, *, prompt: str, summary: GroundedProblemSummary
        ) -> str:
            self.prompt = prompt
            self.summary = summary
            return "\n".join(
                [
                    "# Problem 05d58fb3",
                    "## Step_1",
                    "C1 evidence is preserved.",
                    "Step_1_Cand_1 decision materialize/strong_fit.",
                    "Group G1 is preserved.",
                    "Public column Col_1 is the final path.",
                    "Answer: 11010100",
                ]
            )

    client = StubClient()
    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=client)
    rewrite_result = adapter.rewrite_with_artifacts(_grounded_problem())
    assert rewrite_result.mode == "client"
    assert "Answer: 11010100" in rewrite_result.output
    assert rewrite_result.prompt is not None
    assert "Top-level fields:" in rewrite_result.prompt
    assert client.summary is not None
    assert '"candidate_refs": [' in rewrite_result.prompt
    assert '"final_answer": "11010100"' in rewrite_result.prompt


def test_rewrite_enabled_rejects_missing_public_final_answer() -> None:
    class StubClient:
        def rewrite_markdown(self, *, prompt, summary: GroundedProblemSummary) -> str:
            return "# rewritten without the answer"

    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=StubClient())
    with pytest.raises(RuntimeError, match="omitted the grounded final answer"):
        adapter.rewrite(_grounded_problem())


def test_rewrite_enabled_rejects_substring_only_final_answer() -> None:
    class StubClient:
        def rewrite_markdown(self, *, prompt, summary: GroundedProblemSummary) -> str:
            return "\n".join(
                [
                    "# Problem 05d58fb3",
                    "Step_1 C1 Step_1_Cand_1 materialize strong_fit G1 Col_1",
                    "The answer-like token 11010100 appears in prose only.",
                ]
            )

    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=StubClient())
    with pytest.raises(RuntimeError, match="omitted the grounded final answer"):
        adapter.rewrite(_grounded_problem())


def test_rewrite_enabled_rejects_conflicting_final_answer() -> None:
    class StubClient:
        def rewrite_markdown(self, *, prompt, summary: GroundedProblemSummary) -> str:
            return "\n".join(
                [
                    "# Problem 05d58fb3",
                    "Step_1 C1 Step_1_Cand_1 materialize strong_fit G1 Col_1",
                    "Answer: 11010100",
                    "Final Answer: 00000000",
                ]
            )

    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=StubClient())
    with pytest.raises(RuntimeError, match="altered the grounded final answer"):
        adapter.rewrite(_grounded_problem())


def test_rewrite_enabled_accepts_exact_boxed_final_answer() -> None:
    class StubClient:
        def rewrite_markdown(self, *, prompt, summary: GroundedProblemSummary) -> str:
            return "\n".join(
                [
                    "# Problem 05d58fb3",
                    "Step_1 C1 Step_1_Cand_1 materialize strong_fit G1 Col_1",
                    r"\boxed{11010100}",
                ]
            )

    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=StubClient())
    assert r"\boxed{11010100}" in adapter.rewrite(_grounded_problem())


def test_rewrite_enabled_rejects_missing_public_ids_or_decisions() -> None:
    class StubClient:
        def rewrite_markdown(self, *, prompt, summary: GroundedProblemSummary) -> str:
            return "# Problem 05d58fb3\nAnswer: 11010100"

    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=StubClient())
    with pytest.raises(RuntimeError, match="omitted required public ids"):
        adapter.rewrite(_grounded_problem())


def test_rewrite_enabled_rejects_json_shaped_client_output() -> None:
    class StubClient:
        def rewrite_markdown(
            self, *, prompt: str, summary: GroundedProblemSummary
        ) -> str:
            return '{"rewritten": true}'

    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=StubClient())
    with pytest.raises(RuntimeError, match="final rewrite output must be markdown"):
        adapter.rewrite(_grounded_problem())


def test_ollama_rewrite_client_posts_chat_completion_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class StubResponse:
        def __enter__(self) -> "StubResponse":
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

        def read(self) -> bytes:
            return json.dumps(
                {"choices": [{"message": {"content": "# rewritten by ollama"}}]}
            ).encode("utf-8")

    def fake_urlopen(http_request, timeout):
        captured["url"] = http_request.full_url
        captured["timeout"] = timeout
        captured["authorization"] = http_request.get_header("Authorization")
        captured["payload"] = json.loads(http_request.data.decode("utf-8"))
        return StubResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    grounded = _grounded_problem()
    prompt = build_rewrite_prompt(grounded)
    client = OllamaRewriteClient(model="nemotron", temperature=0.15, max_tokens=512)
    text = client.rewrite_markdown(prompt=prompt, summary=grounded)
    assert text == "# rewritten by ollama"
    assert captured["url"] == "http://127.0.0.1:11434/v1/chat/completions"
    assert captured["timeout"] == 900.0
    assert captured["authorization"] == "Bearer ollama"
    assert captured["payload"] == {
        "model": "nemotron",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.15,
        "top_p": 0.95,
        "max_tokens": 512,
        "reasoning_effort": "high",
    }
    user_prompt = captured["payload"]["messages"][0]["content"]
    assert '"step_summaries": [' in user_prompt
    assert '"final_answer": "11010100"' in user_prompt
