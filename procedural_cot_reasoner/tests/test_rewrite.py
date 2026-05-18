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
            )
        ],
        final_formula_summary="SHL_2",
        target_evaluation_summary="Evaluating SHL_2 on 11110101 gives 11010100",
        final_answer="11010100",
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
            return "# rewritten"

    client = StubClient()
    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=client)
    rewrite_result = adapter.rewrite_with_artifacts(_grounded_problem())
    assert rewrite_result.mode == "client"
    assert rewrite_result.output == "# rewritten"
    assert rewrite_result.prompt is not None
    assert "Top-level fields:" in rewrite_result.prompt
    assert client.summary is not None
    assert '"candidate_refs": [' in rewrite_result.prompt
    assert '"final_answer": "11010100"' in rewrite_result.prompt


def test_rewrite_enabled_rejects_json_shaped_client_output() -> None:
    class StubClient:
        def rewrite_markdown(
            self, *, prompt: str, summary: GroundedProblemSummary
        ) -> str:
            return '{"rewritten": true}'

    adapter = RewriteAdapter(RewriteConfig(enabled=True), client=StubClient())
    with pytest.raises(RuntimeError, match="final rewrite output must be markdown"):
        adapter.rewrite(_grounded_problem())


def test_ollama_rewrite_client_posts_real_generate_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class StubResponse:
        def __enter__(self) -> "StubResponse":
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

        def read(self) -> bytes:
            return json.dumps({"response": "# rewritten by ollama"}).encode("utf-8")

    def fake_urlopen(http_request, timeout):
        captured["url"] = http_request.full_url
        captured["timeout"] = timeout
        captured["payload"] = json.loads(http_request.data.decode("utf-8"))
        return StubResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    grounded = _grounded_problem()
    prompt = build_rewrite_prompt(grounded)
    client = OllamaRewriteClient(model="nemotron", temperature=0.15, max_tokens=512)
    text = client.rewrite_markdown(prompt=prompt, summary=grounded)
    assert text == "# rewritten by ollama"
    assert captured["url"] == "http://127.0.0.1:11434/api/generate"
    assert captured["timeout"] == 120.0
    assert captured["payload"] == {
        "model": "nemotron",
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.15, "num_predict": 512},
    }
    assert '"step_summaries": [' in captured["payload"]["prompt"]
    assert '"final_answer": "11010100"' in captured["payload"]["prompt"]
