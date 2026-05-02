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
    result = analyze_visible_grounding(text, {"0b00000000"})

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
                "result": {"result": "0b11111111"},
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
