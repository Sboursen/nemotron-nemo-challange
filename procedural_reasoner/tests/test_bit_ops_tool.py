from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from procedural_reasoner.bit_ops_tool import BitOpsToolError, build_command, run_bit_ops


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
            stdout='{"ok": true, "op": "not", "width": 8, "inputs": {"a": "00000000"}, "result": "11111111"}',
            stderr="",
        )

    result = run_bit_ops(
        {"op": "not", "a": "00000000"},
        repo_root=Path("/tmp"),
        script_path=Path("/tmp/bit_ops.py"),
        runner=fake_runner,
    )

    assert result == {
        "ok": True,
        "op": "not",
        "width": 8,
        "inputs": {"a": "00000000"},
        "result": "11111111",
    }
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


def _completed_payload(payload: object) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], 0, stdout=json.dumps(payload), stderr="")


def _runner_for_payload(payload: object):
    def fake_runner(*_args: Any, **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        return _completed_payload(payload)

    return fake_runner


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        (["11111111"], "malformed JSON payload"),
        (
            {"op": "not", "width": 8, "inputs": {}, "result": "11111111"},
            "unsuccessful payload",
        ),
        (
            {"ok": False, "op": "not", "width": 8, "inputs": {}, "result": "11111111"},
            "unsuccessful payload",
        ),
        (
            {"ok": True, "op": "xor", "width": 8, "inputs": {}, "result": "11111111"},
            "mismatched operator payload",
        ),
        (
            {"ok": True, "op": "not", "width": 4, "inputs": {}, "result": "11111111"},
            "invalid width payload",
        ),
        (
            {"ok": True, "op": "not", "width": 8, "result": "11111111"},
            "malformed inputs payload",
        ),
        (
            {"ok": True, "op": "not", "width": 8, "inputs": [], "result": "11111111"},
            "malformed inputs payload",
        ),
        (
            {
                "ok": True,
                "op": "not",
                "width": 8,
                "inputs": {},
                "results": ["11111111"],
            },
            "batch payload for scalar request",
        ),
        (
            {"ok": True, "op": "not", "width": 8, "inputs": {}},
            "no scalar result payload",
        ),
        (
            {
                "ok": True,
                "op": "not",
                "width": 8,
                "inputs": {},
                "result": "11111111",
                "results": ["11111111"],
            },
            "batch payload for scalar request",
        ),
        (
            {"ok": True, "op": "not", "width": 8, "inputs": {}, "result": "not-bits"},
            "invalid scalar result payload",
        ),
    ],
)
def test_run_bit_ops_rejects_invalid_scalar_payload_shapes(
    payload: object, match: str
) -> None:
    with pytest.raises(BitOpsToolError, match=match):
        run_bit_ops({"op": "not", "a": "00000000"}, runner=_runner_for_payload(payload))


def test_run_bit_ops_accepts_valid_batch_payload() -> None:
    payload = {
        "ok": True,
        "op": "xor",
        "width": 8,
        "inputs": {"a": ["10101010", "01010101"], "b": ["01010101", "10101010"]},
        "batch_count": 2,
        "results": ["11111111", "11111111"],
    }

    result = run_bit_ops(
        {"op": "xor", "a": ["10101010", "01010101"], "b": ["01010101", "10101010"]},
        runner=_runner_for_payload(payload),
    )

    assert result == payload


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        (
            {"ok": True, "op": "xor", "width": 8, "inputs": {}, "result": "11111111"},
            "scalar payload for batch request",
        ),
        (
            {
                "ok": True,
                "op": "xor",
                "width": 8,
                "inputs": {},
                "results": ["11111111"],
            },
            "invalid batch_count payload",
        ),
        (
            {
                "ok": True,
                "op": "xor",
                "width": 8,
                "inputs": {},
                "batch_count": "1",
                "results": ["11111111"],
            },
            "invalid batch_count payload",
        ),
        (
            {
                "ok": True,
                "op": "xor",
                "width": 8,
                "inputs": {},
                "batch_count": 2,
                "results": ["11111111"],
            },
            "mismatched batch_count payload",
        ),
        (
            {
                "ok": True,
                "op": "xor",
                "width": 8,
                "inputs": {},
                "batch_count": 1,
                "results": ["11111111", "00000000"],
            },
            "mismatched results payload",
        ),
        (
            {
                "ok": True,
                "op": "xor",
                "width": 8,
                "inputs": {},
                "batch_count": 1,
                "results": [1],
            },
            "invalid batch result payload",
        ),
        (
            {
                "ok": True,
                "op": "xor",
                "width": 8,
                "inputs": {},
                "batch_count": 1,
                "results": ["not-bits"],
            },
            "invalid batch result payload",
        ),
    ],
)
def test_run_bit_ops_rejects_invalid_batch_payload_shapes(
    payload: object, match: str
) -> None:
    with pytest.raises(BitOpsToolError, match=match):
        run_bit_ops(
            {"op": "xor", "a": ["10101010"], "b": ["01010101"]},
            runner=_runner_for_payload(payload),
        )


def test_run_bit_ops_infers_batch_size_from_longest_list_operand() -> None:
    payload = {
        "ok": True,
        "op": "xor",
        "width": 8,
        "inputs": {"a": "10101010", "b": ["01010101", "11110000"]},
        "batch_count": 2,
        "results": ["11111111", "01011010"],
    }

    result = run_bit_ops(
        {"op": "xor", "a": "10101010", "b": ["01010101", "11110000"]},
        runner=_runner_for_payload(payload),
    )

    assert result == payload
