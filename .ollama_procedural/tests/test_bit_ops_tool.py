from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from bit_ops_tool import BitOpsToolError, build_command, run_bit_ops


def test_build_command_with_scalar_args() -> None:
    command = build_command(
        {"op": "xor", "a": "10101010", "b": "01010101", "k": "3"},
        script_path=Path("/tmp/bit_ops.py"),
    )

    assert command == [
        "uv",
        "run",
        "python",
        "/tmp/bit_ops.py",
        "--op",
        "xor",
        "--a",
        "10101010",
        "--b",
        "01010101",
        "--k",
        "3",
    ]


def test_build_command_with_batch_args_serializes_json() -> None:
    command = build_command(
        {"op": "not", "a": ["10101010", "01010101"]},
        script_path=Path("/tmp/bit_ops.py"),
    )

    assert command == [
        "uv",
        "run",
        "python",
        "/tmp/bit_ops.py",
        "--op",
        "not",
        "--a",
        json.dumps(["10101010", "01010101"]),
    ]


def test_run_bit_ops_success_parses_json() -> None:
    captured: dict[str, object] = {}

    def fake_runner(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=0,
            stdout='{"results": ["11111111"]}',
            stderr="",
        )

    result = run_bit_ops(
        {"op": "not", "a": "00000000"},
        repo_root=Path("/tmp"),
        script_path=Path("/tmp/bit_ops.py"),
        runner=fake_runner,
    )

    assert result == {"results": ["11111111"]}
    assert captured["kwargs"] == {
        "cwd": Path("/tmp"),
        "capture_output": True,
        "text": True,
        "check": False,
    }


def test_run_bit_ops_raises_on_non_zero_exit() -> None:
    def fake_runner(*_args, **_kwargs):
        return subprocess.CompletedProcess([], 1, stdout="", stderr="boom")

    with pytest.raises(BitOpsToolError, match="boom"):
        run_bit_ops({"op": "not", "a": "00000000"}, runner=fake_runner)


def test_run_bit_ops_raises_on_invalid_json() -> None:
    def fake_runner(*_args, **_kwargs):
        return subprocess.CompletedProcess([], 0, stdout="not-json", stderr="")

    with pytest.raises(BitOpsToolError, match="invalid JSON"):
        run_bit_ops({"op": "not", "a": "00000000"}, runner=fake_runner)
