from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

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
                        "Third plain 8-bit binary input like 10101010, or an array "
                        "of such inputs for batch evaluation. Required only for maj "
                        "and ch."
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


class BitOpsToolError(RuntimeError):
    pass


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCRIPT_PATH = Path(__file__).resolve().with_name("bit_ops.py")


def _is_bit_string(value: object) -> bool:
    return isinstance(value, str) and len(value) == 8 and set(value) <= {"0", "1"}


def _infer_expected_batch_count(arguments: dict[str, Any]) -> int:
    counts = [
        len(value)
        for key in ("a", "b", "c")
        if isinstance(value := arguments.get(key), list)
    ]
    return max(counts, default=0)


def _validate_common_payload(
    payload: dict[str, Any], arguments: dict[str, Any]
) -> None:
    if payload.get("ok") is not True:
        raise BitOpsToolError(f"bit_ops returned unsuccessful payload: {payload!r}")
    if payload.get("op") != arguments["op"]:
        raise BitOpsToolError(
            f"bit_ops returned mismatched operator payload: {payload!r}"
        )
    if payload.get("width") != 8:
        raise BitOpsToolError(f"bit_ops returned invalid width payload: {payload!r}")
    if not isinstance(payload.get("inputs"), dict):
        raise BitOpsToolError(f"bit_ops returned malformed inputs payload: {payload!r}")


def _validate_scalar_payload(payload: dict[str, Any]) -> None:
    if "results" in payload:
        raise BitOpsToolError(
            f"bit_ops returned batch payload for scalar request: {payload!r}"
        )
    if "result" not in payload:
        raise BitOpsToolError(f"bit_ops returned no scalar result payload: {payload!r}")
    if not _is_bit_string(payload["result"]):
        raise BitOpsToolError(
            f"bit_ops returned invalid scalar result payload: {payload!r}"
        )


def _validate_batch_payload(payload: dict[str, Any], expected_batch_count: int) -> None:
    if "result" in payload:
        raise BitOpsToolError(
            f"bit_ops returned scalar payload for batch request: {payload!r}"
        )
    if "results" not in payload:
        raise BitOpsToolError(f"bit_ops returned no batch results payload: {payload!r}")

    batch_count = payload.get("batch_count")
    results = payload["results"]
    if not isinstance(batch_count, int):
        raise BitOpsToolError(
            f"bit_ops returned invalid batch_count payload: {payload!r}"
        )
    if batch_count != expected_batch_count:
        raise BitOpsToolError(
            f"bit_ops returned mismatched batch_count payload: {payload!r}"
        )
    if not isinstance(results, list) or len(results) != batch_count:
        raise BitOpsToolError(
            f"bit_ops returned mismatched results payload: {payload!r}"
        )
    if not all(_is_bit_string(item) for item in results):
        raise BitOpsToolError(
            f"bit_ops returned invalid batch result payload: {payload!r}"
        )


def build_command(
    arguments: dict[str, Any], script_path: Path = DEFAULT_SCRIPT_PATH
) -> list[str]:
    command = ["uv", "run", "python", str(script_path)]
    for key in ("op", "a", "b", "c", "k"):
        if key not in arguments or arguments[key] is None:
            continue

        value = arguments[key]
        if isinstance(value, list):
            rendered = json.dumps(value)
        else:
            rendered = str(value)

        command.extend([f"--{key}", rendered])
    return command


def run_bit_ops(
    arguments: dict[str, Any],
    *,
    repo_root: Path = REPO_ROOT,
    script_path: Path = DEFAULT_SCRIPT_PATH,
    runner: Any = subprocess.run,
) -> dict[str, Any]:
    command = build_command(arguments, script_path=script_path)
    completed = runner(
        command,
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )

    if completed.returncode != 0:
        raise BitOpsToolError(completed.stderr.strip() or "bit_ops command failed")

    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise BitOpsToolError(
            f"bit_ops returned invalid JSON: {completed.stdout!r}"
        ) from exc

    if not isinstance(payload, dict):
        raise BitOpsToolError(f"bit_ops returned malformed JSON payload: {payload!r}")

    _validate_common_payload(payload, arguments)
    expected_batch_count = _infer_expected_batch_count(arguments)
    if expected_batch_count == 0:
        _validate_scalar_payload(payload)
    else:
        _validate_batch_payload(payload, expected_batch_count)

    return payload
