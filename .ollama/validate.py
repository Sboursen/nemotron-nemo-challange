from __future__ import annotations

import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BITSTRING_RE = re.compile(r"(?<![01])[01]{8}(?![01])")
BOXED_RE = re.compile(r"\\boxed\{([01]+)\}")
FORBIDDEN_VISIBLE_TAG_RE = re.compile(r"</?(thinking|think)>")
STEP_EXPR_WITH_K_RE = re.compile(r"^([A-Z]+)_(\d+)\((.+)\)$")
STEP_EXPR_RE = re.compile(r"^([A-Z]+)\((.*)\)$")


def _is_batch_arguments(arguments: dict[str, Any]) -> bool:
    return any(isinstance(arguments.get(key), list) for key in ("a", "b", "c"))


def _call_is_batch(call: dict[str, Any]) -> bool:
    if "is_batch" in call:
        return bool(call.get("is_batch"))
    arguments = call.get("arguments")
    return isinstance(arguments, dict) and _is_batch_arguments(arguments)


def _extract_scalar_result(call: dict[str, Any]) -> str:
    result = call.get("result")
    if not isinstance(result, dict):
        return ""
    value = result.get("result")
    return value if isinstance(value, str) else ""


def _split_step_refs(raw_refs: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in raw_refs.split(",") if part.strip())


def _parse_execution_step(expression: str) -> tuple[str, tuple[str, ...], str | None]:
    match = STEP_EXPR_WITH_K_RE.fullmatch(expression.strip())
    if match is not None:
        op, k, raw_refs = match.groups()
        return op.lower(), _split_step_refs(raw_refs), k

    match = STEP_EXPR_RE.fullmatch(expression.strip())
    if match is None:
        raise ValueError(f"Unsupported execution step expression: {expression}")

    op, raw_refs = match.groups()
    return op.lower(), _split_step_refs(raw_refs), None


def _build_expected_target_arguments(
    expression: str, known_values: dict[str, str]
) -> dict[str, Any] | None:
    op, refs, k = _parse_execution_step(expression)
    resolved_refs: list[str] = []
    for ref in refs:
        if ref not in known_values:
            return None
        resolved_refs.append(known_values[ref])

    expected: dict[str, Any] = {"op": op}
    if resolved_refs:
        expected["a"] = resolved_refs[0]
    if len(resolved_refs) >= 2:
        expected["b"] = resolved_refs[1]
    if len(resolved_refs) >= 3:
        expected["c"] = resolved_refs[2]
    if k is not None:
        expected["k"] = k
    return expected


def _infer_target_tool_calls(
    tool_calls: list[dict[str, Any]],
    *,
    target_input: str,
    target_step_labels_expected: list[str],
    target_step_expressions_expected: list[str],
) -> list[dict[str, Any]]:
    inferred: list[dict[str, Any]] = []
    known_values: dict[str, str] = {"IN": target_input} if target_input else {}
    next_step_index = 0

    for call_index, call in enumerate(tool_calls):
        if next_step_index >= len(target_step_expressions_expected):
            break
        if call.get("tool_name") != "bit_ops" or call.get("ok") is not True:
            continue

        arguments = call.get("arguments")
        if not isinstance(arguments, dict) or _is_batch_arguments(arguments):
            continue

        scalar_result = _extract_scalar_result(call)
        if not scalar_result:
            continue

        expected_arguments = _build_expected_target_arguments(
            target_step_expressions_expected[next_step_index], known_values
        )
        if expected_arguments != arguments:
            continue

        step_label = target_step_labels_expected[next_step_index]
        known_values[step_label] = scalar_result
        inferred.append(
            {
                **call,
                "call_index": call_index,
                "phase": "target",
                "step_label": step_label,
                "is_batch": False,
            }
        )
        next_step_index += 1

    return inferred


def _legacy_target_tool_calls(tool_calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    target_calls: list[dict[str, Any]] = []
    for call_index, call in enumerate(tool_calls):
        if call.get("phase") != "target" or call.get("ok") is not True:
            continue
        if _call_is_batch(call):
            continue
        if _extract_scalar_result(call):
            target_calls.append({**call, "call_index": call_index})
    return target_calls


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


def collect_target_tool_calls(
    tool_calls: list[dict[str, Any]],
    *,
    target_input: str = "",
    target_step_labels_expected: list[str] | None = None,
    target_step_expressions_expected: list[str] | None = None,
) -> list[dict[str, Any]]:
    target_step_labels_expected = target_step_labels_expected or []
    target_step_expressions_expected = target_step_expressions_expected or []

    if len(target_step_labels_expected) == len(target_step_expressions_expected) and (
        len(target_step_labels_expected) > 0
    ):
        return _infer_target_tool_calls(
            tool_calls,
            target_input=target_input,
            target_step_labels_expected=target_step_labels_expected,
            target_step_expressions_expected=target_step_expressions_expected,
        )

    return _legacy_target_tool_calls(tool_calls)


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


def _render_visible_text_from_events(transcript_events: list[dict[str, Any]]) -> str:
    return "".join(
        event.get("content", "")
        for event in transcript_events
        if event.get("included_in_visible") and event.get("content")
    )


def _collect_target_visible_values(
    text: str, *, target_input: str, boxed_answer: str
) -> list[str]:
    values: list[str] = []
    in_target_section = False
    for line in text.splitlines():
        lower = line.lower()
        if (
            "target calculation" in lower
            or "target_in" in lower
            or "target input" in lower
        ):
            in_target_section = True
        if boxed_answer and f"\\boxed{{{boxed_answer}}}" in line:
            break
        if not in_target_section:
            continue
        for value in BITSTRING_RE.findall(line):
            if value in {target_input, boxed_answer}:
                continue
            values.append(value)
    return values


def analyze_visible_grounding(text: str, recorded_outputs: set[str]) -> dict[str, Any]:
    boxed_matches = BOXED_RE.findall(text)
    boxed_answer = boxed_matches[-1] if boxed_matches else ""
    boxed_value = boxed_answer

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


def analyze_target_grounding(
    *,
    visible_text: str,
    boxed_answer: str,
    tool_calls: list[dict[str, Any]],
    target_input: str,
    target_step_count_expected: int,
    target_step_labels_expected: list[str],
    target_step_expressions_expected: list[str],
    transcript_events: list[dict[str, Any]],
) -> dict[str, Any]:
    if target_step_count_expected <= 0:
        transcript_consistent = (
            not transcript_events
        ) or _render_visible_text_from_events(transcript_events) == visible_text
        return {
            "target_tool_calls_present": False,
            "target_step_count_expected": target_step_count_expected,
            "target_step_count_observed": 0,
            "target_grounding_ok": True,
            "boxed_matches_final_target_output": False,
            "final_target_output": "",
            "target_steps_follow_expected_order": True,
            "transcript_consistent": transcript_consistent,
            "unbacked_target_values": [],
            "missing_tool_justifications": [],
        }

    target_calls = collect_target_tool_calls(
        tool_calls,
        target_input=target_input,
        target_step_labels_expected=target_step_labels_expected,
        target_step_expressions_expected=target_step_expressions_expected,
    )
    target_outputs = {
        call["result"]["result"]
        for call in target_calls
        if isinstance(call.get("result"), dict)
        and isinstance(call["result"].get("result"), str)
    }
    observed_labels = [str(call.get("step_label") or "") for call in target_calls]
    final_target_output = (
        str(target_calls[-1]["result"]["result"]) if target_calls else ""
    )
    boxed_matches_final_target_output = bool(boxed_answer) and (
        boxed_answer == final_target_output
    )
    expected_label_prefix = target_step_labels_expected[: len(observed_labels)]
    target_steps_follow_expected_order = observed_labels == expected_label_prefix
    rendered_from_events = _render_visible_text_from_events(transcript_events)
    unbacked_target_values = [
        value
        for value in _collect_target_visible_values(
            visible_text,
            target_input=target_input,
            boxed_answer=boxed_answer,
        )
        if value not in target_outputs
    ]

    missing: list[dict[str, Any]] = []
    if not target_calls:
        missing.append(
            {
                "line": 0,
                "value": boxed_answer,
                "reason": "final boxed answer is missing target-phase scalar bit_ops calls",
            }
        )
    if target_calls and len(target_calls) != target_step_count_expected:
        missing.append(
            {
                "line": 0,
                "value": final_target_output,
                "reason": (
                    "target-phase scalar bit_ops coverage is incomplete "
                    f"({len(target_calls)}/{target_step_count_expected} steps observed)"
                ),
            }
        )
    if target_calls and not target_steps_follow_expected_order:
        missing.append(
            {
                "line": 0,
                "value": ", ".join(observed_labels),
                "reason": "target-phase scalar bit_ops calls do not follow the provided execution step order",
            }
        )
    if target_calls and not boxed_matches_final_target_output:
        missing.append(
            {
                "line": 0,
                "value": boxed_answer,
                "reason": "final boxed answer does not match the final target-phase bit_ops output",
            }
        )
    for value in unbacked_target_values:
        missing.append(
            {
                "line": 0,
                "value": value,
                "reason": "visible target-phase bitstring is not backed by a recorded target-phase bit_ops output",
            }
        )

    transcript_consistent = (
        (not transcript_events) or rendered_from_events == visible_text
    ) and not unbacked_target_values
    target_grounding_ok = (
        bool(target_calls)
        and len(target_calls) == target_step_count_expected
        and target_steps_follow_expected_order
        and boxed_matches_final_target_output
    )

    return {
        "target_tool_calls_present": bool(target_calls),
        "target_step_count_expected": target_step_count_expected,
        "target_step_count_observed": len(target_calls),
        "target_grounding_ok": target_grounding_ok,
        "boxed_matches_final_target_output": boxed_matches_final_target_output,
        "final_target_output": final_target_output,
        "target_steps_follow_expected_order": target_steps_follow_expected_order,
        "transcript_consistent": transcript_consistent,
        "unbacked_target_values": unbacked_target_values,
        "missing_tool_justifications": missing,
    }


def build_summary(
    *,
    problem_id: str,
    variant_name: str,
    model: str,
    gold_answer: str,
    visible_text: str,
    tool_calls: list[dict[str, Any]],
    transcript_events: list[dict[str, Any]] | None = None,
    assistant_turn_count: int,
    stop_reason: str,
    thinking_text: str,
    run_exit_ok: bool,
    target_input: str = "",
    target_step_count_expected: int = 0,
    target_step_labels_expected: list[str] | None = None,
    target_step_expressions_expected: list[str] | None = None,
) -> dict[str, Any]:
    transcript_events = transcript_events or []
    target_step_labels_expected = target_step_labels_expected or []
    target_step_expressions_expected = target_step_expressions_expected or []
    contract = validate_visible_contract(visible_text)
    recorded_outputs = collect_recorded_outputs(tool_calls)
    grounding = analyze_visible_grounding(visible_text, recorded_outputs)
    boxed_answer = contract["boxed_answer"]
    inferred_target_calls = collect_target_tool_calls(
        tool_calls,
        target_input=target_input,
        target_step_labels_expected=target_step_labels_expected,
        target_step_expressions_expected=target_step_expressions_expected,
    )
    target_grounding = analyze_target_grounding(
        visible_text=visible_text,
        boxed_answer=boxed_answer,
        tool_calls=tool_calls,
        target_input=target_input,
        target_step_count_expected=target_step_count_expected,
        target_step_labels_expected=target_step_labels_expected,
        target_step_expressions_expected=target_step_expressions_expected,
        transcript_events=transcript_events,
    )
    inferred_target_call_indexes = {
        int(call["call_index"]) for call in inferred_target_calls
    }
    inferred_target_labels = {
        int(call["call_index"]): call.get("step_label")
        for call in inferred_target_calls
    }
    missing_tool_justifications = (
        grounding["missing_tool_justifications"]
        + target_grounding["missing_tool_justifications"]
    )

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
                "phase": "target"
                if index in inferred_target_call_indexes
                else "examples",
                "step_label": inferred_target_labels.get(index),
                "is_batch": _call_is_batch(call),
            }
            for index, call in enumerate(tool_calls)
        ],
        "forbidden_visible_tags_present": contract["forbidden_visible_tags_present"],
        "assistant_turn_count": assistant_turn_count,
        "stop_reason": stop_reason,
        "stopped_naturally": stop_reason == "stop",
        "visible_grounding_ok": (
            grounding["visible_grounding_ok"]
            and target_grounding["target_grounding_ok"]
            and target_grounding["transcript_consistent"]
        ),
        "missing_tool_justifications_count": len(missing_tool_justifications),
        "missing_tool_justifications": missing_tool_justifications,
        "boxed_matches_recorded_output": grounding["boxed_matches_recorded_output"],
        "target_tool_calls_present": target_grounding["target_tool_calls_present"],
        "target_step_count_expected": target_grounding["target_step_count_expected"],
        "target_step_count_observed": target_grounding["target_step_count_observed"],
        "target_grounding_ok": target_grounding["target_grounding_ok"],
        "boxed_matches_final_target_output": target_grounding[
            "boxed_matches_final_target_output"
        ],
        "final_target_output": target_grounding["final_target_output"],
        "target_steps_follow_expected_order": target_grounding[
            "target_steps_follow_expected_order"
        ],
        "transcript_consistent": target_grounding["transcript_consistent"],
        "unbacked_target_values": target_grounding["unbacked_target_values"],
        "transcript_event_count": len(transcript_events),
        "thinking_present": thinking_text != "",
        "thinking_char_count": len(thinking_text),
    }
