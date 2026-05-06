from __future__ import annotations

import ollama_procedural.generator as generator
from ollama_procedural.generator import (
    TraceContext,
    apply_step_and_update_trace,
    build_formula_section,
    build_target_calculation_section,
    expand_formula,
    format_table_header,
    is_supported_problem,
    prepare_problem_context,
    record_target_calculation_step,
    render_bit_order_ruler,
    render_initial_cot_table,
    render_step_result_table,
    render_truth_table,
    request_step_analysis,
)


def test_format_table_header_exact_output() -> None:
    assert (
        format_table_header(["IN", "OUT"])
        == "| Example | IN | OUT |\n|---------|----|-----|"
    )


def test_expand_formula_recursively_replaces_labels() -> None:
    mapping = {
        "Step A": "SHL_1(IN)",
        "Step B": "NOT(IN)",
        "Step C": "XOR(Step A,Step B)",
    }

    assert (
        expand_formula("XOR(Step C,Step A)", mapping)
        == "XOR(XOR(SHL_1(IN),NOT(IN)),SHL_1(IN))"
    )


def test_expand_formula_leaves_unknown_labels_unchanged() -> None:
    assert expand_formula("XOR(Step Z,IN)", {"Step A": "NOT(IN)"}) == "XOR(Step Z,IN)"


def test_is_supported_problem_accepts_canonical_dataset_ops() -> None:
    expressions = [
        "NOT(IN)",
        "REV(IN)",
        "SHL_1(IN)",
        "SHR_2(IN)",
        "ROTL_3(IN)",
        "ROTR_4(IN)",
        "AND(IN,Step A)",
        "OR(IN,Step A)",
        "XOR(IN,Step A)",
        "MAJ(IN,Step A,Step B)",
        "CHOICE(IN,Step A,Step B)",
        "CH(IN,Step A,Step B)",
    ]

    assert is_supported_problem(
        {"v7_steps": [{"expression": expression} for expression in expressions]}
    )


def test_is_supported_problem_rejects_malformed_expressions() -> None:
    assert not is_supported_problem({"v7_steps": [{"expression": "NOT IN"}]})


def test_is_supported_problem_rejects_unsupported_operators() -> None:
    assert not is_supported_problem({"v7_steps": [{"expression": "ADD(IN,Step A)"}]})


def test_prepare_problem_context_initializes_examples_and_target_state() -> None:
    problem = {
        "examples": [{"input_value": "00000001", "output_value": "00000010"}],
        "question": "11110000",
    }

    context = prepare_problem_context(problem)

    assert context.example_count == 1
    assert context.question_in == "11110000"
    assert context.columns == ["IN", "OUT"]
    assert context.table_rows == {
        0: ["00000001", "00000010"],
        "target": ["11110000", "?"],
    }
    assert context.evaluator.state["IN"] == ["00000001", "11110000"]
    assert context.evaluator.state["OUT"] == ["00000010", "?"]


def test_render_truth_table_includes_examples_and_target_rows() -> None:
    context = TraceContext(
        example_count=1,
        question_in="11110000",
        evaluator=object(),
        columns=["IN", "OUT", "Step A"],
        table_rows={
            0: ["00000001", "00000010", "00000011"],
            "target": ["11110000", "?", "10101010"],
        },
    )

    truth_table = render_truth_table(context)

    assert truth_table.startswith(
        "\n\n**Truth Table**\n| Example | IN | OUT | Step A |"
    )
    assert "| 0 | 00000001 | 00000010 | 00000011 |" in truth_table
    assert "| **Target** | 11110000 | ? | 10101010 |" in truth_table


def test_render_bit_order_ruler_exact_output() -> None:
    assert render_bit_order_ruler() == "Bit order: `b7 b6 b5 b4 b3 b2 b1 b0`"


def test_render_initial_cot_table_exact_output() -> None:
    context = TraceContext(
        example_count=2,
        question_in="10101010",
        evaluator=object(),
        columns=["IN", "OUT", "Step A", "Diff_A_OUT"],
        table_rows={
            0: ["00000001", "00000010", "00000010", "00000000"],
            1: ["11110000", "00010001", "11100001", "11101110"],
            "target": ["10101010", "?", "01010101", "?"],
        },
    )

    assert render_initial_cot_table(context) == (
        "| Row | IN | OUT |\n"
        "| --- | --- | --- |\n"
        "| 0 | 00000001 | 00000010 |\n"
        "| 1 | 11110000 | 00010001 |\n"
        "| Target | 10101010 | ? |"
    )


def test_render_step_result_table_exact_output() -> None:
    context = TraceContext(
        example_count=2,
        question_in="10101010",
        evaluator=object(),
        columns=["IN", "OUT", "Step A (SHL_1(IN))", "Diff_A_OUT"],
        table_rows={
            0: ["00000001", "00000010", "00000010", "00000000"],
            1: ["11110000", "00010001", "11100001", "11101110"],
            "target": ["10101010", "?", "01010101", "?"],
        },
    )

    assert render_step_result_table(
        context,
        "Step A (SHL_1(IN))",
        "Diff_A_OUT",
    ) == (
        "| Row | Step A (SHL_1(IN)) | Diff_A_OUT |\n"
        "| --- | --- | --- |\n"
        "| 0 | 00000010 | 00000000 |\n"
        "| 1 | 11100001 | 11101110 |\n"
        "| Target | 01010101 | ? |"
    )


def test_build_formula_section_exact_output() -> None:
    assert (
        build_formula_section("XOR(SHL_1(IN),IN)")
        == "### Final Formula\n```text\nout = XOR(SHL_1(IN),IN)\n```"
    )


class StubEvaluator:
    def __init__(self) -> None:
        self.state = {
            "IN": ["00000001", "11110000"],
            "OUT": ["00000010", "?"],
            "Step A": ["00000010", "01010101"],
        }
        self.calls: list[tuple[str, str | None]] = []

    def evaluate(self, expr: str, step_label: str | None = None) -> list[str]:
        self.calls.append((expr, step_label))
        results = {
            "SHL_1(IN)": ["00000010", "11100000"],
            "XOR(Step B,OUT)": ["00000000", "?"],
        }
        result = results[expr]
        if step_label:
            self.state[step_label] = result
        return result


def test_record_target_calculation_step_uses_visible_target_values() -> None:
    context = TraceContext(
        example_count=1,
        question_in="11110000",
        evaluator=StubEvaluator(),
        columns=["IN", "OUT"],
        table_rows={0: ["00000001", "00000010"], "target": ["11110000", "?"]},
    )

    record_target_calculation_step(context, "Step B", "XOR(Step A,IN)", "10100101")

    assert context.target_calculation_steps == [
        "Step B: `XOR(Step A,IN)` applied to target input -> `XOR(01010101, 11110000)` = `10100101`"
    ]


def test_apply_step_and_update_trace_updates_columns_rows_and_mapping() -> None:
    evaluator = StubEvaluator()
    context = TraceContext(
        example_count=1,
        question_in="11110000",
        evaluator=evaluator,
        columns=["IN", "OUT"],
        table_rows={0: ["00000001", "00000010"], "target": ["11110000", "?"]},
    )

    step_header, diff_label = apply_step_and_update_trace(
        context, "Step B", "SHL_1(IN)"
    )

    assert (step_header, diff_label) == ("Step B (SHL_1(IN))", "Diff_B_OUT")
    assert evaluator.calls == [
        ("SHL_1(IN)", "Step B"),
        ("XOR(Step B,OUT)", "Diff_B_OUT"),
    ]
    assert context.columns == ["IN", "OUT", "Step B (SHL_1(IN))", "Diff_B_OUT"]
    assert context.table_rows[0] == ["00000001", "00000010", "00000010", "00000000"]
    assert context.table_rows["target"] == ["11110000", "?", "11100000", "?"]
    assert context.step_mapping == {"Step B": "SHL_1(IN)"}
    assert context.target_calculation_steps == [
        "Step B: `SHL_1(IN)` applied to target input -> `SHL_1(11110000)` = `11100000`"
    ]


class FakeClient:
    def __init__(self, content: str) -> None:
        self.content = content
        self.calls: list[dict[str, object]] = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return {"message": {"content": self.content}}


def test_request_step_analysis_uses_system_prompt_and_rendered_user_prompt() -> None:
    client = FakeClient("step analysis")

    result = request_step_analysis(
        client,
        "test-model",
        "table",
        "Step A",
        "SHL_1(IN)",
    )

    assert result == "step analysis"
    assert client.calls[0]["model"] == "test-model"
    assert client.calls[0]["messages"][0]["content"] == generator.SYSTEM_PROMPT
    assert "label: `Step A`" in client.calls[0]["messages"][1]["content"]
    assert "expression: `SHL_1(IN)`" in client.calls[0]["messages"][1]["content"]


def test_build_target_calculation_section_renders_formula_steps_and_boxed_answer() -> (
    None
):
    context = TraceContext(
        example_count=1,
        question_in="11110000",
        evaluator=object(),
        columns=["IN", "OUT"],
        table_rows={0: ["00000001", "00000010"], "target": ["11110000", "?"]},
        target_calculation_steps=[
            "Step A: `NOT(IN)` applied to target input -> `NOT(11110000)` = `00001111`"
        ],
    )

    section = build_target_calculation_section(
        context,
        "11110000",
        "NOT(IN)",
        "00001111",
    )

    assert "### 3. Target Calculation" in section
    assert "Bit order: `b7 b6 b5 b4 b3 b2 b1 b0`" in section
    assert "out = NOT(IN)" in section
    assert "target = `11110000`" in section
    assert "Step A: `NOT(IN)` applied to target input" in section
    assert "\\boxed{00001111}" in section
