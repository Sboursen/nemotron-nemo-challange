"""Tests for step-packet rendering."""

from __future__ import annotations

import pytest

from ollama_procedural.candidates import Candidate, VisibleCandidate
from ollama_procedural.renderer import render_step_packet, StepPacket
from ollama_procedural.residuals import ResidualMask


class TestRenderStepPacket:
    @pytest.fixture()
    def sample_packet(self) -> StepPacket:
        mask = ResidualMask(("0", "0", "0", "0", "0", "0", "0", "0"))
        winner = Candidate(
            node_id=1,
            operator="SHL",
            amount=1,
            label="SHL_1",
            values=["10100010", "10100010", "?"],
            support=mask,
            is_on_formula=True,
        )
        negs = [
            Candidate(
                node_id=-1,
                operator="NOT",
                amount=None,
                label="NOT",
                values=["01001110", "00001111", "?"],
                support=ResidualMask.unknown(),
                is_on_formula=False,
            )
        ]
        return render_step_packet(
            step_number=1,
            step_label="Step A",
            preferred=winner,
            positives=[],
            negatives=negs,
            in_values=["10110001", "11110000", "10101010"],
            out_values=["10100010", "00100010", "?"],
            previous_steps={},
            example_count=2,
        )

    def test_packet_has_current_state_table(self, sample_packet: StepPacket) -> None:
        text = sample_packet.rendered
        assert "IN" in text
        assert "OUT" in text

    def test_packet_has_candidate_tables(self, sample_packet: StepPacket) -> None:
        text = sample_packet.rendered
        assert "#### Candidate: SHL_1 (Preferred)" in text
        assert "#### Candidate: NOT" in text

    def test_packet_has_diff_out_and_visible_summaries(
        self, sample_packet: StepPacket
    ) -> None:
        text = sample_packet.rendered
        assert "Diff_OUT" in text
        assert "Matching Bits" in text
        assert "Full-match summaries" in text
        assert "Maximal partial-support block summaries" in text
        assert "Exact/near row summaries" in text
        assert "- **Full-match summaries**: b6, b5, b4, b3, b2, b1, b0" in text
        assert "Partial match bits" not in text

    def test_packet_includes_example_and_target_rows(
        self, sample_packet: StepPacket
    ) -> None:
        text = sample_packet.rendered
        assert "Target" in text

    def test_packet_includes_raw_bitstrings(self, sample_packet: StepPacket) -> None:
        text = sample_packet.rendered
        assert "10110001" in text  # Input bitstring

    def test_step_label_in_packet(self, sample_packet: StepPacket) -> None:
        text = sample_packet.rendered
        assert "Step A" in text

    def test_packet_accepts_visible_candidates_directly(self) -> None:
        packet = render_step_packet(
            step_number=1,
            step_label="Step A: NOT_SHL_7(IN)",
            preferred=VisibleCandidate(
                label="NOT_SHL_7",
                expression="NOT_SHL_7(IN)",
                values=["10101110", "00010010", "?"],
                operator="NOT_SHL",
                amount=7,
                is_on_formula=True,
                consumed_node_ids=(2, 3),
                source_node_ids=(2, 3),
            ),
            positives=[],
            negatives=[],
            in_values=["10110001", "11110000", "10101010"],
            out_values=["10101110", "00010010", "?"],
            previous_steps={},
            example_count=2,
        )

        assert "#### Candidate: NOT_SHL_7 (Preferred)" in packet.rendered
        assert "### Step 1: Step A: NOT_SHL_7(IN)" in packet.rendered
