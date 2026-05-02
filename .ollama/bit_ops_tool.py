from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
BIT_OPS_SCRIPT = REPO_ROOT / ".opencode" / "tools" / "bit_ops.py"
TOOL_NAME = "bit_ops"
TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": TOOL_NAME,
        "description": "Run exact 8-bit bit operations via the canonical Python helper.",
        "parameters": {
            "type": "object",
            "properties": {
                "op": {
                    "type": "string",
                    "description": "One of: not, rev, shl, shr, rotl, and, or, xor, maj, ch",
                },
                "a": {
                    "type": "string",
                    "description": "First 8-bit binary input like 0b10101010",
                },
                "b": {
                    "type": "string",
                    "description": "Second 8-bit binary input like 0b10101010",
                },
                "c": {
                    "type": "string",
                    "description": "Third 8-bit binary input like 0b10101010",
                },
                "k": {
                    "type": "string",
                    "description": "Shift or rotation amount as a string from 0 to 7",
                },
            },
            "required": ["op"],
            "additionalProperties": False,
        },
    },
}

CompletedProcessFactory = Callable[..., subprocess.CompletedProcess[str]]


class BitOpsToolError(RuntimeError):
    pass


def build_command(
    arguments: dict[str, Any], script_path: Path = BIT_OPS_SCRIPT
) -> list[str]:
    command = ["uv", "run", "python", str(script_path), "--op", str(arguments["op"])]
    for key in ("a", "b", "c", "k"):
        value = arguments.get(key)
        if value is not None:
            command.extend([f"--{key}", str(value)])
    return command


def run_bit_ops(
    arguments: dict[str, Any],
    *,
    repo_root: Path = REPO_ROOT,
    script_path: Path = BIT_OPS_SCRIPT,
    runner: CompletedProcessFactory = subprocess.run,
) -> dict[str, Any]:
    completed = runner(
        build_command(arguments, script_path),
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise BitOpsToolError(
            completed.stderr.strip()
            or f"bit_ops failed with exit code {completed.returncode}"
        )

    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise BitOpsToolError("bit_ops returned invalid JSON") from exc
