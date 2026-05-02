from __future__ import annotations

import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BITSTRING_RE = re.compile(r"0b[01]{8}")
BOXED_RE = re.compile(r"\\boxed\{([01]+)\}")
FORBIDDEN_VISIBLE_TAG_RE = re.compile(r"</?(thinking|think)>")


def validate_visible_contract(text: str) -> dict[str, Any]:
    stripped = text.strip()
    reasons: list[str] = []
    boxed_matches = list(BOXED_RE.finditer(stripped))

    if FORBIDDEN_VISIBLE_TAG_RE.search(stripped):
        reasons.append("forbidden <thinking> or <think> tag present")

    if len(boxed_matches) == 0:
        reasons.append(r"missing \boxed{[01]+} answer")
    elif boxed_matches:
        boxed_match = boxed_matches[-1]
        after = stripped[boxed_match.end() :]
        if after.strip():
            reasons.append("text appears after the final \\boxed{...}")

    return {
        "visible_contract_ok": len(reasons) == 0,
        "contract_reasons": reasons,
        "forbidden_visible_tags_present": FORBIDDEN_VISIBLE_TAG_RE.search(stripped)
        is not None,
        "boxed_answer": boxed_matches[-1].group(1) if boxed_matches else "",
    }


def collect_recorded_outputs(tool_calls: list[dict[str, Any]]) -> set[str]:
    outputs: set[str] = set()
    for call in tool_calls:
        result = call.get("result")
        if isinstance(result, dict):
            outputs.update(_iter_bitstrings(result))
    return outputs


def _iter_bitstrings(value: Any) -> list[str]:
    outputs: list[str] = []
    if isinstance(value, str):
        outputs.extend(BITSTRING_RE.findall(value))
    elif isinstance(value, list):
        for item in value:
            outputs.extend(_iter_bitstrings(item))
    elif isinstance(value, dict):
        for item in value.values():
            outputs.extend(_iter_bitstrings(item))
    return outputs


def analyze_visible_grounding(text: str, recorded_outputs: set[str]) -> dict[str, Any]:
    boxed_matches = BOXED_RE.findall(text)
    boxed_answer = boxed_matches[-1] if boxed_matches else ""
    boxed_value = f"0b{boxed_answer}" if boxed_answer else ""

    missing: list[dict[str, Any]] = []
    if not boxed_value:
        missing.append(
            {
                "line": 0,
                "value": "",
                "reason": "no boxed answer found to ground",
            }
        )
    elif boxed_value not in recorded_outputs:
        missing.append(
            {
                "line": 0,
                "value": boxed_value,
                "reason": "final boxed answer does not match any recorded bit_ops output",
            }
        )

    return {
        "visible_grounding_ok": len(missing) == 0,
        "missing_tool_justifications_count": len(missing),
        "missing_tool_justifications": missing,
        "boxed_matches_recorded_output": boxed_value in recorded_outputs
        if boxed_value
        else False,
    }


def build_summary(
    *,
    problem_id: str,
    variant_name: str,
    model: str,
    gold_answer: str,
    visible_text: str,
    tool_calls: list[dict[str, Any]],
    assistant_turn_count: int,
    stop_reason: str,
    thinking_text: str,
    run_exit_ok: bool,
) -> dict[str, Any]:
    contract = validate_visible_contract(visible_text)
    recorded_outputs = collect_recorded_outputs(tool_calls)
    grounding = analyze_visible_grounding(visible_text, recorded_outputs)
    boxed_answer = contract["boxed_answer"]

    return {
        "problem_id": problem_id,
        "variant_name": variant_name,
        "model": model,
        "run_exit_ok": run_exit_ok,
        "visible_contract_ok": contract["visible_contract_ok"],
        "contract_reasons": contract["contract_reasons"],
        "boxed_answer": boxed_answer,
        "gold_answer": gold_answer,
        "answer_correct": boxed_answer == gold_answer,
        "visible_line_count": 0
        if visible_text == ""
        else len(visible_text.splitlines()),
        "visible_byte_count": len(visible_text.encode("utf8")),
        "bit_ops_call_count": len(tool_calls),
        "ordered_tool_calls": [
            {
                "tool_name": call.get("tool_name"),
                "arguments": call.get("arguments"),
                "ok": call.get("ok"),
                "result": call.get("result"),
                "error": call.get("error"),
            }
            for call in tool_calls
        ],
        "forbidden_visible_tags_present": contract["forbidden_visible_tags_present"],
        "assistant_turn_count": assistant_turn_count,
        "stop_reason": stop_reason,
        "stopped_naturally": stop_reason == "stop",
        "visible_grounding_ok": grounding["visible_grounding_ok"],
        "missing_tool_justifications_count": grounding[
            "missing_tool_justifications_count"
        ],
        "missing_tool_justifications": grounding["missing_tool_justifications"],
        "boxed_matches_recorded_output": grounding["boxed_matches_recorded_output"],
        "thinking_present": thinking_text != "",
        "thinking_char_count": len(thinking_text),
    }
