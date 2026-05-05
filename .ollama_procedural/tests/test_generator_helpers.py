from __future__ import annotations

from generator import expand_formula, format_table_header, is_supported_problem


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
