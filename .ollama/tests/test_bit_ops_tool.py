from __future__ import annotations

import subprocess

import pytest
from bit_ops_tool import BitOpsToolError, build_command, run_bit_ops


def test_build_command_matches_canonical_helper_shape() -> None:
    command = build_command({"op": "xor", "a": "0b11110000", "b": "0b00001111"})

    assert command[:4] == ["uv", "run", "python", command[3]]
    assert command[4:] == ["--op", "xor", "--a", "0b11110000", "--b", "0b00001111"]


def test_run_bit_ops_parses_helper_json() -> None:
    def _runner(*_args, **_kwargs) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout='{"ok": true, "result": "0b00001111"}',
            stderr="",
        )

    result = run_bit_ops({"op": "not", "a": "0b11110000"}, runner=_runner)

    assert result == {"ok": True, "result": "0b00001111"}


def test_run_bit_ops_raises_on_helper_error() -> None:
    def _runner(*_args, **_kwargs) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="bad input\n"
        )

    with pytest.raises(BitOpsToolError, match="bad input"):
        run_bit_ops({"op": "not", "a": "oops"}, runner=_runner)
