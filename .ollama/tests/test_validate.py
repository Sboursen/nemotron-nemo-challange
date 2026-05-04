from __future__ import annotations

from validate import analyze_visible_grounding, build_summary, validate_visible_contract


def test_validate_visible_contract_accepts_expected_shape() -> None:
    text = "Step 1.\nTry NOT first.\n\\boxed{11111111}"
    result = validate_visible_contract(text)

    assert result["visible_contract_ok"] is True
    assert result["boxed_answer"] == "11111111"


def test_validate_visible_contract_uses_last_boxed_answer() -> None:
    text = "wrong guess \\boxed{00000000}\nfinal answer \\boxed{11111111}"
    result = validate_visible_contract(text)

    assert result["visible_contract_ok"] is True
    assert result["boxed_answer"] == "11111111"


def test_validate_visible_contract_rejects_text_after_final_boxed() -> None:
    text = "Step 1.\n\\boxed{11111111}\nextra"
    result = validate_visible_contract(text)

    assert result["visible_contract_ok"] is False
    assert result["contract_reasons"] == ["text appears after the final \\boxed{...}"]


def test_analyze_visible_grounding_flags_missing_support() -> None:
    text = "Step 1.\n\\boxed{11111111}"
    result = analyze_visible_grounding(text, {"00000000"})

    assert result["visible_grounding_ok"] is False
    assert result["missing_tool_justifications_count"] >= 1


def test_build_summary_includes_tool_count_and_stop_reason() -> None:
    text = "Step 1.\n\\boxed{11111111}"
    summary = build_summary(
        problem_id="demo",
        variant_name="thinking-default",
        model="nemotron",
        gold_answer="11111111",
        visible_text=text,
        tool_calls=[
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "not"},
                "ok": True,
                "result": {"result": "11111111"},
            }
        ],
        assistant_turn_count=2,
        stop_reason="stop",
        thinking_text="hidden",
        run_exit_ok=True,
    )

    assert summary["answer_correct"] is True
    assert summary["bit_ops_call_count"] == 1
    assert summary["assistant_turn_count"] == 2
    assert summary["stop_reason"] == "stop"
    assert summary["thinking_present"] is True


def test_build_summary_rejects_boxed_answer_without_target_calls() -> None:
    text = "### 4. Target Calculation\nTarget_IN = 00000011\n\\boxed{11111111}"
    summary = build_summary(
        problem_id="demo",
        variant_name="thinking-default",
        model="nemotron",
        gold_answer="11111111",
        visible_text=text,
        tool_calls=[
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "not", "a": ["00000000", "11111111"]},
                "ok": True,
                "result": {"results": ["11111111", "00000000"]},
            }
        ],
        assistant_turn_count=2,
        stop_reason="stop",
        thinking_text="hidden",
        run_exit_ok=True,
        target_input="00000011",
        target_step_count_expected=1,
        target_step_labels_expected=["Step A"],
        target_step_expressions_expected=["NOT(IN)"],
    )

    assert summary["boxed_matches_recorded_output"] is True
    assert summary["target_tool_calls_present"] is False
    assert summary["target_grounding_ok"] is False
    assert summary["visible_grounding_ok"] is False


def test_build_summary_rejects_boxed_answer_that_mismatches_final_target_output() -> (
    None
):
    text = (
        "### 4. Target Calculation\n"
        "Target_IN = 00000011\n"
        "Step A(Target_IN) = 00001100\n"
        "\\boxed{11111111}"
    )
    summary = build_summary(
        problem_id="demo",
        variant_name="thinking-default",
        model="nemotron",
        gold_answer="11111111",
        visible_text=text,
        tool_calls=[
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                "ok": True,
                "result": {"result": "00001100"},
            }
        ],
        assistant_turn_count=2,
        stop_reason="stop",
        thinking_text="hidden",
        run_exit_ok=True,
        target_input="00000011",
        target_step_count_expected=1,
        target_step_labels_expected=["Step A"],
        target_step_expressions_expected=["SHL_2(IN)"],
    )

    assert summary["final_target_output"] == "00001100"
    assert summary["boxed_matches_final_target_output"] is False
    assert summary["target_grounding_ok"] is False


def test_build_summary_rejects_visible_target_values_without_recorded_support() -> None:
    text = (
        "### 4. Target Calculation\n"
        "Target_IN = 00000011\n"
        "Step A(Target_IN) = 11110000\n"
        "\\boxed{00001100}"
    )
    summary = build_summary(
        problem_id="demo",
        variant_name="thinking-default",
        model="nemotron",
        gold_answer="00001100",
        visible_text=text,
        tool_calls=[
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                "ok": True,
                "result": {"result": "00001100"},
            }
        ],
        assistant_turn_count=2,
        stop_reason="stop",
        thinking_text="hidden",
        run_exit_ok=True,
        target_input="00000011",
        target_step_count_expected=1,
        target_step_labels_expected=["Step A"],
        target_step_expressions_expected=["SHL_2(IN)"],
    )

    assert summary["target_grounding_ok"] is True
    assert summary["transcript_consistent"] is False
    assert summary["unbacked_target_values"] == ["11110000"]
    assert summary["visible_grounding_ok"] is False


def test_build_summary_accepts_final_boxed_answer_matching_last_target_output() -> None:
    text = (
        "### 4. Target Calculation\n"
        "Target_IN = 00000011\n"
        "Step A(Target_IN) = 00001100\n"
        "\\boxed{00001100}"
    )
    summary = build_summary(
        problem_id="demo",
        variant_name="thinking-default",
        model="nemotron",
        gold_answer="00001100",
        visible_text=text,
        tool_calls=[
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                "ok": True,
                "result": {"result": "00001100"},
            }
        ],
        assistant_turn_count=2,
        stop_reason="stop",
        thinking_text="hidden",
        run_exit_ok=True,
        target_input="00000011",
        target_step_count_expected=1,
        target_step_labels_expected=["Step A"],
        target_step_expressions_expected=["SHL_2(IN)"],
    )

    assert summary["boxed_matches_final_target_output"] is True
    assert summary["target_grounding_ok"] is True
    assert summary["transcript_consistent"] is True
    assert summary["visible_grounding_ok"] is True


def test_build_summary_infers_target_steps_after_example_batch_calls() -> None:
    text = (
        "### 4. Target Calculation\n"
        "Target_IN = 00000011\n"
        "Step A(Target_IN) = 00001100\n"
        "Step B(Target_IN) = 11110011\n"
        "\\boxed{11110011}"
    )
    summary = build_summary(
        problem_id="demo",
        variant_name="thinking-default",
        model="nemotron",
        gold_answer="11110011",
        visible_text=text,
        tool_calls=[
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "shl", "a": ["00000011", "00000101"], "k": "2"},
                "ok": True,
                "result": {"results": ["00001100", "00010100"]},
            },
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                "ok": True,
                "result": {"result": "00001100"},
            },
            {
                "tool_name": "bit_ops",
                "arguments": {"op": "not", "a": "00001100"},
                "ok": True,
                "result": {"result": "11110011"},
            },
        ],
        assistant_turn_count=4,
        stop_reason="stop",
        thinking_text="hidden",
        run_exit_ok=True,
        target_input="00000011",
        target_step_count_expected=2,
        target_step_labels_expected=["Step A", "Step B"],
        target_step_expressions_expected=["SHL_2(IN)", "NOT(Step A)"],
    )

    assert [call["phase"] for call in summary["ordered_tool_calls"]] == [
        "examples",
        "target",
        "target",
    ]
    assert [call["step_label"] for call in summary["ordered_tool_calls"]] == [
        None,
        "Step A",
        "Step B",
    ]
    assert summary["target_step_count_observed"] == 2
    assert summary["target_grounding_ok"] is True
