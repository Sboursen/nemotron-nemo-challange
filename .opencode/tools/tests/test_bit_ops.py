from __future__ import annotations

import subprocess
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "bit_ops.py"
SPEC = spec_from_file_location("tonghuikang_opencode_bit_ops", SCRIPT_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Unable to load module from {SCRIPT_PATH}")
bit_ops = module_from_spec(SPEC)
SPEC.loader.exec_module(bit_ops)


def test_execute_bit_op_supports_core_primitive_ops() -> None:
    assert bit_ops.execute_bit_op(op="not", a="10100101")["result"] == "01011010"
    assert bit_ops.execute_bit_op(op="rev", a="10010000")["result"] == "00001001"
    assert bit_ops.execute_bit_op(op="shl", a="10001101", k="4")["result"] == "11010000"
    assert bit_ops.execute_bit_op(op="shr", a="10001101", k="3")["result"] == "00010001"
    assert (
        bit_ops.execute_bit_op(op="rotl", a="10001101", k="2")["result"] == "00110110"
    )
    assert (
        bit_ops.execute_bit_op(op="and", a="10101010", b="11001100")["result"]
        == "10001000"
    )
    assert (
        bit_ops.execute_bit_op(op="or", a="10101010", b="11001100")["result"]
        == "11101110"
    )
    assert (
        bit_ops.execute_bit_op(op="xor", a="10101010", b="11001100")["result"]
        == "01100110"
    )


def test_execute_bit_op_supports_ternary_ops() -> None:
    assert (
        bit_ops.execute_bit_op(op="maj", a="10101010", b="11110000", c="00111100")[
            "result"
        ]
        == "10111000"
    )
    assert (
        bit_ops.execute_bit_op(op="ch", a="10101010", b="11110000", c="00111100")[
            "result"
        ]
        == "10110100"
    )


def test_execute_bit_op_supports_batch_inputs_and_broadcasting() -> None:
    assert bit_ops.execute_bit_op(
        op="not",
        a=["00000000", "11110000"],
    ) == {
        "ok": True,
        "op": "not",
        "width": 8,
        "inputs": {"a": ["00000000", "11110000"]},
        "batch_count": 2,
        "results": ["11111111", "00001111"],
    }

    assert bit_ops.execute_bit_op(
        op="xor",
        a=["11110000", "10101010"],
        b="00001111",
    ) == {
        "ok": True,
        "op": "xor",
        "width": 8,
        "inputs": {
            "a": ["11110000", "10101010"],
            "b": "00001111",
        },
        "batch_count": 2,
        "results": ["11111111", "10100101"],
    }


def test_execute_bit_op_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="a must be a plain 8-bit binary string"):
        bit_ops.execute_bit_op(op="xor", a="101", b="11110000")

    with pytest.raises(ValueError, match="shl requires integer k in the range 0..7"):
        bit_ops.execute_bit_op(op="shl", a="10101010", k="8")

    with pytest.raises(ValueError, match="op must be one of"):
        bit_ops.execute_bit_op(op="flip", a="10101010")

    with pytest.raises(
        ValueError, match="b batch length 1 does not match expected batch length 2"
    ):
        bit_ops.execute_bit_op(
            op="xor",
            a=["10101010", "01010101"],
            b=["11110000"],
        )


def test_cli_returns_json_for_valid_call() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--op",
            "xor",
            "--a",
            "10001101",
            "--b",
            "11111111",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    assert completed.stderr == ""
    assert completed.stdout.strip() == (
        '{"ok": true, "op": "xor", "width": 8, "inputs": {"a": "10001101", "b": "11111111"}, '
        '"result": "01110010"}'
    )


def test_cli_returns_json_for_valid_batch_call() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--op",
            "xor",
            "--a",
            '["10001101", "11110000"]',
            "--b",
            "11111111",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    assert completed.stderr == ""
    assert completed.stdout.strip() == (
        '{"ok": true, "op": "xor", "width": 8, "inputs": {"a": ["10001101", "11110000"], '
        '"b": "11111111"}, "batch_count": 2, "results": ["01110010", "00001111"]}'
    )


def test_cli_returns_nonzero_for_invalid_call() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--op",
            "shr",
            "--a",
            "10001101",
            "--k",
            "-1",
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 1
    assert completed.stdout == ""
    assert "shr requires integer k in the range 0..7" in completed.stderr
