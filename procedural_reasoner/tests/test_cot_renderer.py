from __future__ import annotations

from procedural_reasoner.cot_renderer import FinalCotStep, render_final_cot
from procedural_reasoner.evidence import build_trace_snapshot
from procedural_reasoner.step_state import CompactionRecord, build_step_identity


def _compaction(step_name: str) -> CompactionRecord:
    return CompactionRecord(
        observations=f"{step_name} observations.",
        candidates=f"- `{step_name}_CAND` -> `{step_name}(IN)` (`strong`): grounded.",
        deduction=f"{step_name} deduction.",
        chosen_expression=f"{step_name}(IN)",
        raw_markdown="",
    )


def _step(
    *,
    step_number: int,
    step_expression: str,
    target_value: str,
    previous_steps: dict[str, list[str]],
    compaction: CompactionRecord | None,
) -> FinalCotStep:
    step = build_step_identity(step_number)
    return FinalCotStep(
        step=step,
        trace_snapshot=build_trace_snapshot(
            step,
            in_values=["01010001", "11000011", "10101010"],
            out_values=["00000000", "10000000", "?"],
            previous_steps=previous_steps,
            example_count=2,
        ),
        step_expression=step_expression,
        target_value=target_value,
        compaction_record=compaction,
    )


def _step_block(cot: str, step_token: str) -> str:
    start = cot.index(f"### {step_token}")
    next_start = cot.find("\n\n### ", start + 1)
    return cot[start:] if next_start == -1 else cot[start:next_start]


def test_render_final_cot_uses_locked_outer_frame() -> None:
    cot = render_final_cot(
        target_input="10101010",
        steps=[
            _step(
                step_number=1,
                step_expression="NOT_SHL_7(IN)",
                target_value="11111111",
                previous_steps={},
                compaction=_compaction("Step_A"),
            ),
            _step(
                step_number=2,
                step_expression="SHL_1(IN)",
                target_value="01010100",
                previous_steps={"Step_A": ["11111110", "01111111", "11111111"]},
                compaction=_compaction("Step_B"),
            ),
        ],
        final_answer="01010101",
    )

    assert cot.startswith("### Target Problem\n\n")
    assert "Determine the target output for input `10101010`" in cot
    assert "### Step_A" in cot
    assert "### Step_B" in cot
    assert "#### Observations" in cot
    assert "#### Candidates" in cot
    assert "#### Deduction" in cot
    assert "#### Candidate Evaluations" not in cot
    assert "Chosen for Step_A: `Step_A(IN)`" in cot
    assert "Chosen for Step_B: `Step_B(IN)`" in cot
    assert "### Target Calculation" in cot
    assert cot.strip().endswith("\\boxed{01010101}")


def test_render_final_cot_uses_locked_table_shapes_and_omits_packet_scaffolding() -> None:
    cot = render_final_cot(
        target_input="10101010",
        steps=[
            _step(
                step_number=1,
                step_expression="NOT_SHL_7(IN)",
                target_value="11111111",
                previous_steps={},
                compaction=_compaction("Step_A"),
            ),
            _step(
                step_number=2,
                step_expression="SHL_1(IN)",
                target_value="01010100",
                previous_steps={"Step_A": ["11111110", "01111111", "11111111"]},
                compaction=_compaction("Step_B"),
            ),
            _step(
                step_number=3,
                step_expression="XOR(Step_B, Step_A)",
                target_value="01010101",
                previous_steps={
                    "Step_A": ["11111110", "01111111", "11111111"],
                    "Step_B": ["10100010", "01010101", "01010100"],
                },
                compaction=_compaction("Step_C"),
            ),
        ],
        final_answer="01010101",
    )

    assert "| Row | IN | OUT |" in _step_block(cot, "Step_A")
    assert "| Row | IN | Step_A | Diff_Step_A_OUT |" in _step_block(cot, "Step_B")
    step_c_block = _step_block(cot, "Step_C")
    assert "| Row | IN | Step_B | Diff_Step_B_OUT |" in step_c_block
    assert "Diff_Step_A_OUT" not in step_c_block
    assert "#### Current Visible Trace" not in cot
    assert "Current-state delta patterns:" not in cot
    assert "#### Candidate Label:" not in cot
    assert "#### Candidate Evaluations" not in cot
    assert "<definition>" not in cot
    assert "#### Step_A" not in cot


def test_render_final_cot_omits_unnarrated_terminal_step_block_but_keeps_calculation() -> None:
    cot = render_final_cot(
        target_input="10101010",
        steps=[
            _step(
                step_number=1,
                step_expression="NOT_SHL_7(IN)",
                target_value="11111111",
                previous_steps={},
                compaction=_compaction("Step_A"),
            ),
            _step(
                step_number=2,
                step_expression="SHL_1(IN)",
                target_value="01010100",
                previous_steps={"Step_A": ["11111110", "01111111", "11111111"]},
                compaction=_compaction("Step_B"),
            ),
            _step(
                step_number=3,
                step_expression="XOR(Step_B, Step_A)",
                target_value="01010101",
                previous_steps={
                    "Step_A": ["11111110", "01111111", "11111111"],
                    "Step_B": ["10100010", "01010101", "01010100"],
                },
                compaction=None,
            ),
        ],
        final_answer="01010101",
    )

    assert "### Step_C" not in cot
    assert "Step_C: `XOR(Step_B, Step_A)` -> `01010101`" in cot
    assert cot.strip().endswith("\\boxed{01010101}")
