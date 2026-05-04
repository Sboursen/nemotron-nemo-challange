#!/usr/bin/env python3
# ruff: noqa: E402

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

import ollama
from ollama import Client

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from artifacts import (
    DEFAULT_ARTIFACT_ROOT,
    make_run_root,
    make_variant_dir,
    write_json,
    write_jsonl,
    write_report,
    write_text,
)
from bit_ops_tool import TOOL_NAME, TOOL_SCHEMA, BitOpsToolError, run_bit_ops
from prompt import (
    DEFAULT_DATASET_JSONL,
    compose_full_prompt,
    load_full_prompt_template,
    load_prompt_bundle,
    load_system_prompt,
)
from validate import build_summary

DEFAULT_MODEL = "gemma4:31b-cloud"
DEFAULT_REASONING_EFFORT = "high"
DEFAULT_VARIANT = "proof-teacher-gemma4-reasoning-high"
DEFAULT_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_PROBLEMS = ("0245b9bb", "01248b76")

ChatRequester = Callable[[str, dict[str, Any], float], dict[str, Any]]
ToolRunner = Callable[[dict[str, Any]], dict[str, Any]]


class AgentLoopError(RuntimeError):
    def __init__(self, message: str, partial_result: dict[str, Any]):
        super().__init__(message)
        self.partial_result = partial_result


def post_chat(
    url: str, payload: dict[str, Any], timeout_seconds: float
) -> dict[str, Any]:
    client = Client(host=_derive_ollama_host(url), timeout=timeout_seconds)
    try:
        response = client.chat(**payload)
    except ollama.ResponseError as exc:
        raise RuntimeError(f"Ollama HTTP {exc.status_code}: {exc.error}") from exc
    except Exception as exc:
        raise RuntimeError(f"Ollama request failed: {exc}") from exc

    return response.model_dump(exclude_none=True)


def _derive_ollama_host(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return url.rstrip("/")


def _build_tool_message(tool_name: str, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "role": "tool",
        "tool_name": tool_name,
        "content": json.dumps(result, sort_keys=True),
    }


def _is_batch_arguments(arguments: dict[str, Any]) -> bool:
    return any(isinstance(arguments.get(key), list) for key in ("a", "b", "c"))


def run_agent_loop(
    *,
    model: str,
    full_prompt: str,
    request_chat: ChatRequester,
    tool_runner: ToolRunner,
    url: str,
    timeout_seconds: float,
    max_turns: int,
    temperature: float | None,
    think: bool,
) -> dict[str, Any]:
    api_messages: list[dict[str, Any]] = [
        {"role": "user", "content": full_prompt},
    ]
    raw_log: list[dict[str, Any]] = []
    tool_calls_log: list[dict[str, Any]] = []
    thinking_parts: list[str] = []
    assistant_turn_count = 0
    stop_reason = "turn_limit"
    visible_text = ""

    def _partial_result() -> dict[str, Any]:
        return {
            "messages": api_messages,
            "raw_log": raw_log,
            "tool_calls_log": tool_calls_log,
            "visible_text": visible_text,
            "thinking_text": "".join(thinking_parts),
            "assistant_turn_count": assistant_turn_count,
            "stop_reason": stop_reason,
        }

    for _turn in range(max_turns):
        payload: dict[str, Any] = {
            "model": model,
            "messages": api_messages,
            "tools": [TOOL_SCHEMA],
            "stream": False,
            "think": DEFAULT_REASONING_EFFORT if think else False,
        }
        if temperature is not None:
            payload["options"] = {"temperature": temperature}

        raw_log.append({"kind": "request", "payload": copy.deepcopy(payload)})
        try:
            response = request_chat(url, payload, timeout_seconds)
        except Exception as exc:
            stop_reason = "request_error"
            raise AgentLoopError(str(exc), _partial_result()) from exc
        raw_log.append({"kind": "response", "payload": copy.deepcopy(response)})

        assistant_message = response.get("message")
        if not isinstance(assistant_message, dict):
            stop_reason = "invalid_response"
            raise AgentLoopError("Ollama response missing `message`", _partial_result())

        assistant_turn_count += 1
        assistant_content = assistant_message.get("content", "") or ""
        assistant_thinking = assistant_message.get("thinking", "") or ""
        if assistant_thinking:
            thinking_parts.append(assistant_thinking)

        tool_calls = assistant_message.get("tool_calls") or []
        if not tool_calls:
            visible_text = assistant_content

        api_messages.append(copy.deepcopy(assistant_message))

        if not tool_calls:
            stop_reason = str(response.get("done_reason") or "stop")
            break

        for call_index, tool_call in enumerate(tool_calls):
            function = tool_call.get("function") or {}
            tool_name = function.get("name")
            arguments = function.get("arguments") or {}

            marker = f"\n\n> [TOOL CALL: {tool_name}({json.dumps(arguments)})]\n\n"
            thinking_parts.append(marker)

            record = {
                "assistant_turn": assistant_turn_count,
                "call_index": call_index,
                "tool_name": tool_name,
                "arguments": arguments,
                "is_batch": _is_batch_arguments(arguments),
            }

            if tool_name != TOOL_NAME:
                error_result = {"ok": False, "error": f"Unsupported tool: {tool_name}"}
                record.update({"ok": False, "error": error_result["error"]})
                tool_calls_log.append(record)
                api_messages.append(
                    {
                        "role": "tool",
                        "tool_name": str(tool_name),
                        "content": json.dumps(error_result, sort_keys=True),
                    }
                )
                continue

            try:
                tool_result = tool_runner(arguments)
            except BitOpsToolError as exc:
                record.update({"ok": False, "error": str(exc)})
                tool_calls_log.append(record)
                error_result = {"ok": False, "error": str(exc)}
                api_messages.append(
                    {
                        "role": "tool",
                        "tool_name": TOOL_NAME,
                        "content": json.dumps(error_result, sort_keys=True),
                    }
                )
                continue

            record.update({"ok": True, "result": tool_result})
            tool_calls_log.append(record)
            api_messages.append(_build_tool_message(TOOL_NAME, tool_result))

    return {
        "messages": api_messages,
        "raw_log": raw_log,
        "tool_calls_log": tool_calls_log,
        "visible_text": visible_text,
        "thinking_text": "".join(thinking_parts),
        "assistant_turn_count": assistant_turn_count,
        "stop_reason": stop_reason,
    }


def run_problem(
    *,
    problem_id: str,
    dataset_jsonl: Path,
    variant_name: str,
    model: str,
    url: str,
    timeout_seconds: float,
    max_turns: int,
    temperature: float | None,
    think: bool,
    run_root: Path,
    request_chat: ChatRequester = post_chat,
    tool_runner: ToolRunner = run_bit_ops,
) -> dict[str, Any]:
    bundle = load_prompt_bundle(problem_id, dataset_jsonl=dataset_jsonl)
    system_prompt = load_system_prompt()
    prompt_template = load_full_prompt_template()
    full_prompt = compose_full_prompt(
        system_prompt=system_prompt, template=prompt_template, bundle=bundle
    )
    variant_dir = make_variant_dir(run_root, problem_id, variant_name)
    stderr_lines: list[str] = []
    run_exit_ok = False

    try:
        result = run_agent_loop(
            model=model,
            full_prompt=full_prompt,
            request_chat=request_chat,
            tool_runner=tool_runner,
            url=url,
            timeout_seconds=timeout_seconds,
            max_turns=max_turns,
            temperature=temperature,
            think=think,
        )
        run_exit_ok = True
    except AgentLoopError as exc:
        stderr_lines.append(str(exc))
        result = exc.partial_result
    except Exception as exc:
        stderr_lines.append(str(exc))
        result = {
            "messages": [],
            "raw_log": [],
            "tool_calls_log": [],
            "visible_text": "",
            "thinking_text": "",
            "assistant_turn_count": 0,
            "stop_reason": "error",
        }

    write_json(variant_dir / "messages.json", result["messages"])
    write_jsonl(variant_dir / "raw.jsonl", result["raw_log"])
    write_jsonl(variant_dir / "tool_calls.jsonl", result["tool_calls_log"])
    write_text(variant_dir / "visible.md", result["visible_text"])
    write_text(
        variant_dir / "stderr.log",
        "\n".join(stderr_lines) + ("\n" if stderr_lines else ""),
    )
    if result["thinking_text"]:
        write_text(variant_dir / "thinking.txt", result["thinking_text"])

    summary = build_summary(
        problem_id=problem_id,
        variant_name=variant_name,
        model=model,
        gold_answer=bundle.gold_answer,
        visible_text=result["visible_text"],
        tool_calls=result["tool_calls_log"],
        assistant_turn_count=result["assistant_turn_count"],
        stop_reason=result["stop_reason"],
        thinking_text=result["thinking_text"],
        run_exit_ok=run_exit_ok,
        target_input=bundle.question,
        target_step_count_expected=len(bundle.v7_steps),
        target_step_labels_expected=[step.label for step in bundle.v7_steps],
        target_step_expressions_expected=[step.expression for step in bundle.v7_steps],
    )
    summary["dataset_jsonl"] = str(dataset_jsonl)
    summary["example_count"] = len(bundle.examples)
    summary["v7_correct"] = bundle.v7_correct
    summary["ollama_url"] = url
    summary["max_turns"] = max_turns
    summary["temperature"] = temperature
    summary["think"] = think
    write_json(variant_dir / "summary.json", summary)
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run direct Ollama bit-reasoner experiments."
    )
    parser.add_argument(
        "--run-root", help="Existing or new artifact root to write under."
    )
    parser.add_argument(
        "--problem",
        action="append",
        dest="problems",
        help="Problem id to run. May be repeated.",
    )
    parser.add_argument("--dataset-jsonl", type=Path, default=DEFAULT_DATASET_JSONL)
    parser.add_argument(
        "--variant",
        default=DEFAULT_VARIANT,
        help="Variant name written into artifact paths.",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument(
        "--url", default=DEFAULT_URL, help="Ollama native chat endpoint."
    )
    parser.add_argument(
        "--timeout", type=float, default=720.0, help="Per-request timeout in seconds."
    )
    parser.add_argument("--max-turns", type=int, default=120)
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--think", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip variants with an existing summary.json.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    run_root = (
        Path(args.run_root) if args.run_root else make_run_root(DEFAULT_ARTIFACT_ROOT)
    )
    run_root.mkdir(parents=True, exist_ok=True)
    problem_ids = args.problems or list(DEFAULT_PROBLEMS)
    summaries: list[dict[str, Any]] = []

    for problem_id in problem_ids:
        summary_path = run_root / problem_id / args.variant / "summary.json"
        if args.skip_existing and summary_path.exists():
            summaries.append(json.loads(summary_path.read_text()))
            print(
                f"Skipping {problem_id} / {args.variant} (existing summary)", flush=True
            )
            continue

        print(f"Running {problem_id} / {args.variant}...", flush=True)
        summary = run_problem(
            problem_id=problem_id,
            dataset_jsonl=args.dataset_jsonl,
            variant_name=args.variant,
            model=args.model,
            url=args.url,
            timeout_seconds=args.timeout,
            max_turns=args.max_turns,
            temperature=args.temperature,
            think=args.think,
            run_root=run_root,
        )
        summaries.append(summary)
        print(
            f"  exit={summary['run_exit_ok']} contract={summary['visible_contract_ok']} "
            f"answer={summary['answer_correct']} grounding={summary['visible_grounding_ok']} "
            f"bit_ops={summary['bit_ops_call_count']} stop={summary['stop_reason']}",
            flush=True,
        )

    write_report(run_root, summaries)
    print(f"Artifacts written to {run_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
