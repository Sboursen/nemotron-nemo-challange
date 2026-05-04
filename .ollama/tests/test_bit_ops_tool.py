from __future__ import annotations

import subprocess

import pytest
from bit_ops_tool import BitOpsToolError, TOOL_SCHEMA, build_command, run_bit_ops


def test_build_command_matches_canonical_helper_shape() -> None:
    command = build_command({"op": "xor", "a": "11110000", "b": "00001111"})

    assert command[:4] == ["uv", "run", "python", command[3]]
    assert command[4:] == ["--op", "xor", "--a", "11110000", "--b", "00001111"]


def test_build_command_json_encodes_batch_arguments() -> None:
    command = build_command(
        {"op": "xor", "a": ["11110000", "00001111"], "b": "10101010"}
    )

    assert command[4:] == [
        "--op",
        "xor",
        "--a",
        '["11110000", "00001111"]',
        "--b",
        "10101010",
    ]


def test_run_bit_ops_parses_helper_json() -> None:
    def _runner(*_args, **_kwargs) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout='{"ok": true, "result": "00001111"}',
            stderr="",
        )

    result = run_bit_ops({"op": "not", "a": "11110000"}, runner=_runner)

    assert result == {"ok": True, "result": "00001111"}


def test_run_bit_ops_raises_on_helper_error() -> None:
    def _runner(*_args, **_kwargs) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="bad input\n"
        )

    with pytest.raises(BitOpsToolError, match="bad input"):
        run_bit_ops({"op": "not", "a": "oops"}, runner=_runner)


def test_tool_schema_describes_supported_ops_and_parameters() -> None:
    function = TOOL_SCHEMA["function"]
    properties = function["parameters"]["properties"]

    assert "may be a single plain 8-bit binary string" in function["description"]
    assert "array of them for batch evaluation" in function["description"]
    assert "Batch arrays are the default" in function["description"]
    assert "Use a for every operator" in function["description"]
    assert "b for and/or/xor/maj/ch" in function["description"]
    assert "c for maj/ch" in function["description"]
    assert "k for shl/shr/rotl" in function["description"]

    op_description = properties["op"]["description"]
    assert "not=flip each bit of a" in op_description
    assert "rev=reverse the 8-bit order of a" in op_description
    assert "shl=logical left shift of a by k with zero fill" in op_description
    assert "shr=logical right shift of a by k with zero fill" in op_description
    assert "rotl=rotate a left by k" in op_description
    assert "and=bitwise AND of a and b" in op_description
    assert "or=bitwise OR of a and b" in op_description
    assert "xor=bitwise XOR of a and b" in op_description
    assert "maj=bitwise majority of a, b, and c" in op_description
    assert "ch=bitwise choose using a as the selector" in op_description

    assert "batch evaluation" in properties["a"]["description"]
    assert "Batch is the default form" in properties["a"]["description"]
    assert "Required for every operator" in properties["a"]["description"]
    assert (
        "Required only for and, or, xor, maj, and ch" in properties["b"]["description"]
    )
    assert "Required only for maj and ch" in properties["c"]["description"]
    assert "Required only for shl, shr, and rotl" in properties["k"]["description"]
    assert "string integer from 0 to 7" in properties["k"]["description"]
