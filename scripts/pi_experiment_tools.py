#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

BITSTRING_RE = re.compile(r"0b[01]{8}")
REASONING_BLOCK_RE = re.compile(r"<reasoning>.*?</reasoning>", re.S)
BOXED_RE = re.compile(r"\\boxed\{([01]+)\}")
FORBIDDEN_VISIBLE_TAG_RE = re.compile(r"</?(thinking|think)>")
INLINE_TOOL_RESULT_RE = re.compile(r"bit_ops\([^\n]*?\)\s*(?:=>|=)\s*(0b[01]{8})")
DERIVED_ASSIGNMENT_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?!IN_\d+\b|OUT_\d+\b|Target_IN\b)([A-Za-z][A-Za-z0-9_]*)\s*=\s*(0b[01]{8})"
)


def load_json_lines(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events


def extract_visible_text(events: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for event in events:
        if event.get("type") == "message_update":
            assistant_event = event.get("assistantMessageEvent") or {}
            if assistant_event.get("type") == "text_delta":
                parts.append(str(assistant_event.get("delta", "")))
    return "".join(parts)


def validate_visible_contract(text: str) -> dict[str, Any]:
    stripped = text.strip()
    reasons: list[str] = []

    reasoning_matches = list(REASONING_BLOCK_RE.finditer(stripped))
    boxed_matches = list(BOXED_RE.finditer(stripped))

    if len(reasoning_matches) == 0:
        reasons.append("missing <reasoning> block")
    elif len(reasoning_matches) > 1:
        reasons.append("multiple <reasoning> blocks")

    if FORBIDDEN_VISIBLE_TAG_RE.search(stripped):
        reasons.append("forbidden <thinking> or <think> tag present")

    if len(boxed_matches) == 0:
        reasons.append(r"missing \boxed{[01]+} answer")
    elif len(boxed_matches) > 1:
        reasons.append("multiple boxed answers present")

    if stripped and not stripped.startswith("<reasoning>"):
        reasons.append("text appears before <reasoning>")

    if len(reasoning_matches) == 1 and len(boxed_matches) == 1:
        reasoning_match = reasoning_matches[0]
        boxed_match = boxed_matches[0]
        between = stripped[reasoning_match.end() : boxed_match.start()]
        after = stripped[boxed_match.end() :]

        if between.strip():
            reasons.append(
                "text appears between </reasoning> and the final \\boxed{...}"
            )
        if after.strip():
            reasons.append("text appears after the final \\boxed{...}")

    return {
        "visible_contract_ok": len(reasons) == 0,
        "contract_reasons": reasons,
        "forbidden_visible_tags_present": FORBIDDEN_VISIBLE_TAG_RE.search(stripped)
        is not None,
        "boxed_answer": boxed_matches[-1].group(1) if boxed_matches else "",
    }


def iter_bit_ops_outputs(value: Any) -> list[str]:
    outputs: list[str] = []
    if isinstance(value, str):
        outputs.extend(BITSTRING_RE.findall(value))
    elif isinstance(value, list):
        for item in value:
            outputs.extend(iter_bit_ops_outputs(item))
    elif isinstance(value, dict):
        for item in value.values():
            outputs.extend(iter_bit_ops_outputs(item))
    return outputs


def collect_tool_data(events: list[dict[str, Any]]) -> tuple[int, set[str]]:
    count = 0
    outputs: set[str] = set()
    for event in events:
        if event.get("toolName") != "bit_ops":
            continue
        if event.get("type") == "tool_execution_start":
            count += 1
        if event.get("type") == "tool_execution_end":
            outputs.update(iter_bit_ops_outputs(event.get("result")))
    return count, outputs


def count_thinking(events: list[dict[str, Any]]) -> tuple[int, int]:
    count = 0
    chars = 0
    for event in events:
        if event.get("type") != "message_update":
            continue
        assistant_event = event.get("assistantMessageEvent") or {}
        event_type = str(assistant_event.get("type", ""))
        if "thinking" not in event_type and "reasoning" not in event_type:
            continue
        if event_type == "text_delta":
            continue
        count += 1
        for key in ("delta", "text", "content", "thinking"):
            value = assistant_event.get(key)
            if isinstance(value, str):
                chars += len(value)
    return count, chars


def extract_final_section(text: str) -> str:
    match = re.search(r"<reasoning>(.*)</reasoning>", text, flags=re.S)
    if match is None:
        return ""
    reasoning_body = match.group(1)
    final_index = reasoning_body.find("# Final Validation")
    if final_index == -1:
        return ""
    return reasoning_body[final_index:]


def analyze_visible_grounding(text: str, recorded_outputs: set[str]) -> dict[str, Any]:
    final_section = extract_final_section(text)
    if final_section == "":
        return {
            "visible_grounding_ok": False,
            "missing_tool_justifications_count": 1,
            "missing_tool_justifications": [
                {
                    "line": 0,
                    "value": "# Final Validation",
                    "reason": "missing # Final Validation section",
                }
            ],
            "last_grounded_value": "",
        }

    missing: list[dict[str, Any]] = []
    last_grounded_value = ""
    for line_number, raw_line in enumerate(final_section.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        for value in INLINE_TOOL_RESULT_RE.findall(line):
            last_grounded_value = value
            if value not in recorded_outputs:
                missing.append(
                    {
                        "line": line_number,
                        "value": value,
                        "reason": "inline tool result not backed by recorded bit_ops output",
                    }
                )

        for name, value in DERIVED_ASSIGNMENT_RE.findall(line):
            last_grounded_value = value
            if value not in recorded_outputs:
                missing.append(
                    {
                        "line": line_number,
                        "value": value,
                        "reason": f"derived value `{name}` is not backed by a recorded bit_ops output",
                    }
                )

    boxed_matches = BOXED_RE.findall(text)
    boxed_answer = boxed_matches[-1] if boxed_matches else ""
    boxed_value = f"0b{boxed_answer}" if boxed_answer else ""
    boxed_matches_recorded_output = (
        boxed_value in recorded_outputs if boxed_value else False
    )
    boxed_matches_last_grounded_value = (
        boxed_value == last_grounded_value
        if boxed_value and last_grounded_value
        else False
    )

    if boxed_value and not boxed_matches_recorded_output:
        missing.append(
            {
                "line": 0,
                "value": boxed_value,
                "reason": "final boxed answer does not match any recorded bit_ops output",
            }
        )

    if boxed_value and last_grounded_value and boxed_value != last_grounded_value:
        missing.append(
            {
                "line": 0,
                "value": boxed_value,
                "reason": f"final boxed answer does not match the last grounded value `{last_grounded_value}`",
            }
        )

    return {
        "visible_grounding_ok": len(missing) == 0,
        "missing_tool_justifications_count": len(missing),
        "missing_tool_justifications": missing,
        "last_grounded_value": last_grounded_value,
        "boxed_matches_recorded_output": boxed_matches_recorded_output,
        "boxed_matches_last_grounded_value": boxed_matches_last_grounded_value,
    }


def summarize_payload_log(path: Path | None) -> dict[str, Any]:
    if path is None or not path.exists():
        return {
            "payload_request_count": 0,
            "payload_field_summary": {},
            "observed_temperature_values": [],
            "observed_reasoning_effort_values": [],
            "observed_reasoning_object_effort_values": [],
        }

    entries = load_json_lines(path)
    observed_temperatures = []
    observed_reasoning_efforts = []
    observed_reasoning_object_efforts = []
    payload_field_summary = (
        entries[-1].get("payloadFieldSummary", {}) if entries else {}
    )

    for entry in entries:
        summary = entry.get("payloadFieldSummary", {})
        if summary.get("hasTemperature"):
            observed_temperatures.append(summary.get("temperature"))
        if summary.get("hasReasoningEffort"):
            observed_reasoning_efforts.append(summary.get("reasoningEffort"))
        if (
            summary.get("hasReasoningObject")
            and summary.get("reasoningObjectEffort") is not None
        ):
            observed_reasoning_object_efforts.append(
                summary.get("reasoningObjectEffort")
            )

    return {
        "payload_request_count": len(entries),
        "payload_field_summary": payload_field_summary,
        "observed_temperature_values": observed_temperatures,
        "observed_reasoning_effort_values": observed_reasoning_efforts,
        "observed_reasoning_object_effort_values": observed_reasoning_object_efforts,
    }


def build_summary(args: argparse.Namespace) -> dict[str, Any]:
    events = load_json_lines(Path(args.raw_json))
    visible_path = Path(args.visible)
    visible_text = visible_path.read_text() if visible_path.exists() else ""
    gold_answer = Path(args.gold).read_text().strip()

    contract = validate_visible_contract(visible_text)
    bit_ops_call_count, recorded_outputs = collect_tool_data(events)
    thinking_event_count, thinking_char_count = count_thinking(events)
    grounding = analyze_visible_grounding(visible_text, recorded_outputs)
    payload_summary = summarize_payload_log(
        Path(args.payload_log) if args.payload_log else None
    )

    boxed_answer = contract["boxed_answer"]
    line_count = 0 if visible_text == "" else len(visible_text.splitlines())

    return {
        "provider": args.provider,
        "model": args.model,
        "variant_name": args.variant,
        "pi_exit_ok": bool(args.pi_exit_ok),
        "visible_contract_ok": contract["visible_contract_ok"],
        "contract_reasons": contract["contract_reasons"],
        "boxed_answer": boxed_answer,
        "gold_answer": gold_answer,
        "answer_correct": boxed_answer == gold_answer,
        "visible_line_count": line_count,
        "visible_byte_count": len(visible_text.encode("utf8")),
        "bit_ops_call_count": bit_ops_call_count,
        "forbidden_visible_tags_present": contract["forbidden_visible_tags_present"],
        "thinking_event_count": thinking_event_count,
        "thinking_char_count": thinking_char_count,
        "visible_grounding_ok": grounding["visible_grounding_ok"],
        "missing_tool_justifications_count": grounding[
            "missing_tool_justifications_count"
        ],
        "missing_tool_justifications": grounding["missing_tool_justifications"],
        "last_grounded_value": grounding["last_grounded_value"],
        "temperature": args.temperature,
        "reasoning_flag": args.reasoning_flag,
        "reasoning_effort_setting": args.reasoning_effort_setting,
        "request_patch_variant": args.request_patch_variant,
        "payload_request_count": payload_summary["payload_request_count"],
        "payload_field_summary": payload_summary["payload_field_summary"],
        "observed_temperature_values": payload_summary["observed_temperature_values"],
        "observed_reasoning_effort_values": payload_summary[
            "observed_reasoning_effort_values"
        ],
        "observed_reasoning_object_effort_values": payload_summary[
            "observed_reasoning_object_effort_values"
        ],
        "boxed_matches_recorded_output": grounding.get(
            "boxed_matches_recorded_output", False
        ),
        "boxed_matches_last_grounded_value": grounding.get(
            "boxed_matches_last_grounded_value", False
        ),
    }


def command_extract(args: argparse.Namespace) -> int:
    events = load_json_lines(Path(args.raw_json))
    sys.stdout.write(extract_visible_text(events))
    return 0


def command_summarize(args: argparse.Namespace) -> int:
    summary = build_summary(args)
    output = json.dumps(summary, indent=2, sort_keys=True)
    if args.summary_json:
        Path(args.summary_json).write_text(output + "\n")
    else:
        sys.stdout.write(output + "\n")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract and analyze Pi JSON run artifacts."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    extract_parser = subparsers.add_parser(
        "extract", help="Extract visible assistant text from Pi JSON."
    )
    extract_parser.add_argument("raw_json")
    extract_parser.set_defaults(func=command_extract)

    summarize_parser = subparsers.add_parser(
        "summarize", help="Summarize a Pi run into JSON metrics."
    )
    summarize_parser.add_argument("--raw-json", required=True)
    summarize_parser.add_argument("--visible", required=True)
    summarize_parser.add_argument("--gold", required=True)
    summarize_parser.add_argument("--summary-json")
    summarize_parser.add_argument("--payload-log")
    summarize_parser.add_argument("--provider", default="ollama")
    summarize_parser.add_argument("--model", required=True)
    summarize_parser.add_argument("--variant", required=True)
    summarize_parser.add_argument("--temperature", type=float)
    summarize_parser.add_argument("--reasoning-flag", action="store_true")
    summarize_parser.add_argument("--reasoning-effort-setting")
    summarize_parser.add_argument("--request-patch-variant", required=True)
    summarize_parser.add_argument("--pi-exit-ok", action="store_true")
    summarize_parser.set_defaults(func=command_summarize)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
