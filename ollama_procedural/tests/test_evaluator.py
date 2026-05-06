from __future__ import annotations

from collections.abc import Callable

import pytest

import ollama_procedural.evaluator as evaluator_module
from ollama_procedural.bit_ops_tool import BitOpsToolError
from ollama_procedural.evaluator import Evaluator, EvaluatorError


def apply_bit_op(kwargs: dict[str, object]) -> dict[str, object]:
    op = str(kwargs["op"])
    a_vals = list(kwargs.get("a", []))
    b_vals = list(kwargs.get("b", []))
    c_vals = list(kwargs.get("c", []))
    k = int(str(kwargs.get("k", "0")))

    inputs = {key: kwargs[key] for key in ("a", "b", "c", "k") if key in kwargs}

    def unary(fn: Callable[[str], str]) -> dict[str, object]:
        return {
            "ok": True,
            "op": op,
            "width": 8,
            "inputs": inputs,
            "batch_count": len(a_vals),
            "results": [fn(value) for value in a_vals],
        }

    def binary(fn: Callable[[str, str], str]) -> dict[str, object]:
        return {
            "ok": True,
            "op": op,
            "width": 8,
            "inputs": inputs,
            "batch_count": len(a_vals),
            "results": [fn(a, b) for a, b in zip(a_vals, b_vals, strict=True)],
        }

    def ternary(fn: Callable[[str, str, str], str]) -> dict[str, object]:
        return {
            "ok": True,
            "op": op,
            "width": 8,
            "inputs": inputs,
            "batch_count": len(a_vals),
            "results": [
                fn(a, b, c) for a, b, c in zip(a_vals, b_vals, c_vals, strict=True)
            ],
        }

    if op == "not":
        return unary(lambda value: "".join("1" if bit == "0" else "0" for bit in value))
    if op == "rev":
        return unary(lambda value: value[::-1])
    if op == "shl":
        return unary(lambda value: value[k:] + ("0" * k))
    if op == "shr":
        return unary(lambda value: ("0" * k) + value[: 8 - k])
    if op == "rotl":
        return unary(lambda value: value[k:] + value[:k])
    if op == "and":
        return binary(
            lambda left, right: "".join(
                "1" if lb == "1" and rb == "1" else "0"
                for lb, rb in zip(left, right, strict=True)
            )
        )
    if op == "or":
        return binary(
            lambda left, right: "".join(
                "1" if lb == "1" or rb == "1" else "0"
                for lb, rb in zip(left, right, strict=True)
            )
        )
    if op == "xor":
        return binary(
            lambda left, right: "".join(
                "1" if lb != rb else "0" for lb, rb in zip(left, right, strict=True)
            )
        )
    if op == "maj":
        return ternary(
            lambda left, mid, right: "".join(
                "1" if [lb, mb, rb].count("1") >= 2 else "0"
                for lb, mb, rb in zip(left, mid, right, strict=True)
            )
        )
    if op == "ch":
        return ternary(
            lambda selector, left, right: "".join(
                lb if sb == "1" else rb
                for sb, lb, rb in zip(selector, left, right, strict=True)
            )
        )

    raise AssertionError(f"Unexpected op: {op}")


@pytest.mark.parametrize(
    ("expr", "expected_call", "expected_result"),
    [
        ("SHL_2(IN)", {"op": "shl", "k": "2", "a": ["10110001"]}, ["11000100"]),
        ("SHR_2(IN)", {"op": "shr", "k": "2", "a": ["10110001"]}, ["00101100"]),
        ("ROTL_3(IN)", {"op": "rotl", "k": "3", "a": ["10110001"]}, ["10001101"]),
        ("ROTR_3(IN)", {"op": "rotl", "k": "5", "a": ["10110001"]}, ["00110110"]),
        (
            "CHOICE(IN,Step A,Step B)",
            {
                "op": "ch",
                "a": ["10110001"],
                "b": ["11110000"],
                "c": ["00001111"],
            },
            ["10111110"],
        ),
        ("NOT(IN)", {"op": "not", "a": ["10110001"]}, ["01001110"]),
        ("REV(IN)", {"op": "rev", "a": ["10110001"]}, ["10001101"]),
        (
            "AND(Step A,Step B)",
            {"op": "and", "a": ["11110000"], "b": ["00001111"]},
            ["00000000"],
        ),
        (
            "OR(Step A,Step B)",
            {"op": "or", "a": ["11110000"], "b": ["00001111"]},
            ["11111111"],
        ),
        (
            "XOR(Step A,Step B)",
            {"op": "xor", "a": ["11110000"], "b": ["00001111"]},
            ["11111111"],
        ),
        (
            "MAJ(IN,Step A,Step B)",
            {
                "op": "maj",
                "a": ["10110001"],
                "b": ["11110000"],
                "c": ["00001111"],
            },
            ["10110001"],
        ),
        (
            "CH(IN,Step A,Step B)",
            {
                "op": "ch",
                "a": ["10110001"],
                "b": ["11110000"],
                "c": ["00001111"],
            },
            ["10111110"],
        ),
    ],
)
def test_evaluator_lowers_and_executes_ops(
    monkeypatch: pytest.MonkeyPatch,
    expr: str,
    expected_call: dict[str, object],
    expected_result: list[str],
) -> None:
    calls: list[dict[str, object]] = []

    def fake_run_bit_ops(kwargs: dict[str, object]) -> dict[str, list[str]]:
        calls.append(kwargs.copy())
        return apply_bit_op(kwargs)

    monkeypatch.setattr(evaluator_module, "run_bit_ops", fake_run_bit_ops)

    evaluator = Evaluator(["10110001"])
    evaluator.state["Step A"] = ["11110000"]
    evaluator.state["Step B"] = ["00001111"]
    result = evaluator.evaluate(expr)

    assert calls == [expected_call]
    assert result == expected_result


def test_step_label_references_resolve_from_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(evaluator_module, "run_bit_ops", apply_bit_op)

    evaluator = Evaluator(["00000000"])
    evaluator.state["Step A"] = ["11110000"]
    evaluator.state["Step B"] = ["00001111"]

    assert evaluator.evaluate("XOR(Step A,Step B)") == ["11111111"]


def test_step_label_stores_results_into_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(evaluator_module, "run_bit_ops", apply_bit_op)

    evaluator = Evaluator(["00000000"])
    result = evaluator.evaluate("NOT(IN)", step_label="Step A")

    assert result == ["11111111"]
    assert evaluator.state["Step A"] == ["11111111"]


def test_rows_with_unknown_values_are_skipped_and_restored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []

    def fake_run_bit_ops(kwargs: dict[str, object]) -> dict[str, list[str]]:
        calls.append(kwargs.copy())
        return apply_bit_op(kwargs)

    monkeypatch.setattr(evaluator_module, "run_bit_ops", fake_run_bit_ops)

    evaluator = Evaluator(["00000000", "?", "11111111"])
    result = evaluator.evaluate("NOT(IN)")

    assert calls == [{"op": "not", "a": ["00000000", "11111111"]}]
    assert result == ["11111111", "?", "00000000"]


def test_all_invalid_rows_return_unknowns_without_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_called(_kwargs: dict[str, object]) -> dict[str, list[str]]:
        raise AssertionError("runner should not be called")

    monkeypatch.setattr(evaluator_module, "run_bit_ops", fail_if_called)

    evaluator = Evaluator(["?", "?"])
    assert evaluator.evaluate("NOT(IN)") == ["?", "?"]


def test_malformed_expressions_raise_value_error() -> None:
    evaluator = Evaluator(["00000000"])

    with pytest.raises(ValueError):
        evaluator.evaluate("NOT IN")


def test_missing_state_keys_raise_key_error() -> None:
    evaluator = Evaluator(["00000000"])

    with pytest.raises(KeyError):
        evaluator.evaluate("XOR(Step A,Step B)")


def test_bit_ops_tool_failures_are_wrapped_with_expression_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        evaluator_module,
        "run_bit_ops",
        lambda _kwargs: (_ for _ in ()).throw(BitOpsToolError("bad payload")),
    )

    evaluator = Evaluator(["00000000"])

    with pytest.raises(
        EvaluatorError, match=r"bit_ops failed for NOT\(IN\): bad payload"
    ):
        evaluator.evaluate("NOT(IN)")
