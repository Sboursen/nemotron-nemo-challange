from __future__ import annotations

from ollama_procedural.candidates import Candidate, VisibleCandidate
from ollama_procedural.llm_renderer import _get_match_analysis, render_llm_step_packet
from ollama_procedural.residuals import ResidualMask


class TestLLMRenderer:
    def test_get_match_analysis(self) -> None:
        # Stable Diff == 1 is not a match.
        diffs = [
            "11111111",
            "11111111",
            "11111111",
            "11111111",
        ]
        fm, pm = _get_match_analysis(diffs, example_count=4)
        assert fm == "None"
        assert pm == "None"

        diffs_with_blocks = [
            "00011111",
            "00011111",
            "11100000",
            "11100000",
        ]
        fm, pm = _get_match_analysis(diffs_with_blocks, example_count=4)
        assert fm == "None"
        assert "rows [2, 3] x bits [b4, b3, b2, b1, b0] (area 10)" in pm
        assert "rows [0, 1] x bits [b7, b6, b5] (area 6)" in pm

    def test_render_llm_step_packet(self) -> None:
        pref = Candidate(
            node_id=1,
            operator="SHL",
            amount=1,
            label="SHL_1",
            values=["00000000", "00000000"],
            support=ResidualMask.unknown(),
            is_on_formula=True,
        )
        packet = render_llm_step_packet(
            step_number=2,
            step_label="Step B",
            preferred=pref,
            positives=[],
            negatives=[],
            in_values=["01010001", "11000011"],
            out_values=["00000000", "10000000"],
            previous_steps={"Step A": ["00011111", "00011111"]},
            example_count=2,
        )

        assert "Step B" in packet
        assert "Diff_Step A" in packet
        assert "Diff_OUT" in packet
        assert "Step A full-match summaries" in packet
        assert "OUT maximal partial-support block summaries" in packet
        assert "OUT exact/near row summaries" in packet
        assert "- **OUT full-match summaries**: b6, b5, b4, b3, b2, b1, b0" in packet
        assert "OUT Match Bits" not in packet
        assert "Diff_Step A_OUT" in packet

    def test_render_llm_step_packet_accepts_visible_candidates_directly(self) -> None:
        pref = VisibleCandidate(
            label="NOT_SHL_7",
            expression="NOT_SHL_7(IN)",
            values=["00000000", "00000000"],
            operator="NOT_SHL",
            amount=7,
            is_on_formula=True,
            consumed_node_ids=(1, 2),
            source_node_ids=(1, 2),
        )
        packet = render_llm_step_packet(
            step_number=1,
            step_label="Step A: NOT_SHL_7(IN)",
            preferred=pref,
            positives=[],
            negatives=[],
            in_values=["01010001", "11000011"],
            out_values=["00000000", "10000000"],
            previous_steps={},
            example_count=2,
        )

        assert "#### Candidate: NOT_SHL_7 (Preferred)" in packet
        assert "### Step 1: Step A: NOT_SHL_7(IN)" in packet
