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
        "description": (
            "Run exact 8-bit bit operations via the canonical Python helper. "
            "Inputs a, b, and c may be a single plain 8-bit binary string like "
            "10101010 or an array of them for batch evaluation. Batch arrays are "
            "the default; pass a single string only when working one example at a "
            "time. Use a for every operator; use b for and/or/xor/maj/ch; use c "
            "for maj/ch; use k for shl/shr/rotl as a string integer from 0 to 7. "
            "Scalar bit inputs may be broadcast across batch arrays. Results are "
            "returned as plain 8-bit binary strings."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "op": {
                    "type": "string",
                    "description": (
                        "Operator to run: not=flip each bit of a; rev=reverse the "
                        "8-bit order of a; shl=logical left shift of a by k with "
                        "zero fill; shr=logical right shift of a by k with zero "
                        "fill; rotl=rotate a left by k; and=bitwise AND of a and "
                        "b; or=bitwise OR of a and b; xor=bitwise XOR of a and b; "
                        "maj=bitwise majority of a, b, and c; ch=bitwise choose "
                        "using a as the selector, choosing b when a has bit 1 and c "
                        "when a has bit 0."
                    ),
                },
                "a": {
                    "anyOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ],
                    "description": (
                        "First plain 8-bit binary input like 10101010, or an array of "
                        "such inputs for batch evaluation. Batch is the default form. "
                        "Required for every operator."
                    ),
                },
                "b": {
                    "anyOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ],
                    "description": (
                        "Second plain 8-bit binary input like 10101010, or an array "
                        "of such inputs for batch evaluation. Required only for and, "
                        "or, xor, maj, and ch."
                    ),
                },
                "c": {
                    "anyOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ],
                    "description": (
                        "Third plain 8-bit binary input like 10101010, or an array of "
                        "such inputs for batch evaluation. Required only for maj and ch."
                    ),
                },
                "k": {
                    "type": "string",
                    "description": (
                        "Shift or rotation amount. Required only for shl, shr, and "
                        "rotl. Must be a string integer from 0 to 7."
                    ),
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
            rendered = json.dumps(value) if isinstance(value, list) else str(value)
            command.extend([f"--{key}", rendered])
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
