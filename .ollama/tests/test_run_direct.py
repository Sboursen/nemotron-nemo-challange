from __future__ import annotations

from pathlib import Path

from run_direct import (
    DEFAULT_MODEL,
    DEFAULT_REASONING_EFFORT,
    DEFAULT_VARIANT,
    build_parser,
    run_agent_loop,
)
from validate import build_summary


def test_run_agent_loop_executes_tool_then_stops() -> None:
    payloads: list[dict[str, object]] = []
    responses = iter(
        [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "bit_ops",
                                "arguments": {"op": "not", "a": "00000000"},
                            }
                        }
                    ],
                },
                "done_reason": "stop",
            },
            {
                "message": {
                    "role": "assistant",
                    "content": '<reasoning>\n# Final Validation\nX = bit_ops("not","00000000") = 11111111\n</reasoning>\n\n\\boxed{11111111}',
                    "thinking": "hidden",
                },
                "done_reason": "stop",
            },
        ]
    )

    def _request_chat(
        _url: str, _payload: dict[str, object], _timeout: float
    ) -> dict[str, object]:
        payloads.append({**_payload, "messages": list(_payload["messages"])})
        return next(responses)

    def _tool_runner(arguments: dict[str, object]) -> dict[str, object]:
        assert arguments == {"op": "not", "a": "00000000"}
        return {"ok": True, "result": "11111111"}

    result = run_agent_loop(
        model="nemotron",
        full_prompt="user",
        request_chat=_request_chat,
        tool_runner=_tool_runner,
        url="http://localhost:11434/api/chat",
        timeout_seconds=5.0,
        max_turns=4,
        temperature=None,
        think=True,
    )

    assert result["assistant_turn_count"] == 2
    assert result["stop_reason"] == "stop"
    assert payloads[0]["messages"] == [{"role": "user", "content": "user"}]
    assert payloads[0]["think"] == DEFAULT_REASONING_EFFORT
    assert "reasoning" not in payloads[0]
    assert result["thinking_text"].endswith("hidden")
    assert "[TOOL CALL: bit_ops" in result["thinking_text"]
    assert result["visible_text"].endswith("\\boxed{11111111}")
    assert len(result["tool_calls_log"]) == 1
    assert result["raw_log"][0]["payload"]["messages"] == [
        {"role": "user", "content": "user"}
    ]


def test_run_agent_loop_preserves_assistant_content_in_message_history() -> None:
    payloads: list[dict[str, object]] = []
    responses = iter(
        [
            {
                "message": {
                    "role": "assistant",
                    "content": "I will compute Step A before continuing.",
                    "thinking": "work",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "bit_ops",
                                "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                            }
                        }
                    ],
                },
                "done_reason": "stop",
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "\\boxed{00001100}",
                },
                "done_reason": "stop",
            },
        ]
    )

    def _request_chat(
        _url: str, _payload: dict[str, object], _timeout: float
    ) -> dict[str, object]:
        payloads.append(
            {
                **_payload,
                "messages": [dict(message) for message in _payload["messages"]],
            }
        )
        return next(responses)

    def _tool_runner(arguments: dict[str, object]) -> dict[str, object]:
        assert arguments == {"op": "shl", "a": "00000011", "k": "2"}
        return {"ok": True, "result": "00001100"}

    result = run_agent_loop(
        model="nemotron",
        full_prompt="user",
        request_chat=_request_chat,
        tool_runner=_tool_runner,
        url="http://localhost:11434/api/chat",
        timeout_seconds=5.0,
        max_turns=4,
        temperature=None,
        think=True,
    )

    assert payloads[1]["messages"] == [
        {"role": "user", "content": "user"},
        {
            "role": "assistant",
            "content": "I will compute Step A before continuing.",
            "thinking": "work",
            "tool_calls": [
                {
                    "function": {
                        "name": "bit_ops",
                        "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                    }
                }
            ],
        },
        {
            "role": "tool",
            "tool_name": "bit_ops",
            "content": '{"ok": true, "result": "00001100"}',
        },
    ]
    assert result["raw_log"][0]["payload"]["messages"] == [
        {"role": "user", "content": "user"}
    ]
    assert result["raw_log"][2]["payload"]["messages"] == payloads[1]["messages"]


def test_run_agent_loop_uses_last_assistant_message_as_visible_text() -> None:
    responses = iter(
        [
            {
                "message": {
                    "role": "assistant",
                    "content": "I will compute Step A before continuing.",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "bit_ops",
                                "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                            }
                        }
                    ],
                },
                "done_reason": "stop",
            },
            {
                "message": {
                    "role": "assistant",
                    "content": (
                        "### 4. Target Calculation\n"
                        "Step A(Target_IN) = 00001100\n"
                        "\\boxed{00001100}"
                    ),
                },
                "done_reason": "stop",
            },
        ]
    )

    def _request_chat(
        _url: str, _payload: dict[str, object], _timeout: float
    ) -> dict[str, object]:
        return next(responses)

    def _tool_runner(arguments: dict[str, object]) -> dict[str, object]:
        assert arguments == {"op": "shl", "a": "00000011", "k": "2"}
        return {"ok": True, "result": "00001100"}

    result = run_agent_loop(
        model="nemotron",
        full_prompt="user",
        request_chat=_request_chat,
        tool_runner=_tool_runner,
        url="http://localhost:11434/api/chat",
        timeout_seconds=5.0,
        max_turns=4,
        temperature=None,
        think=True,
    )

    assert result["visible_text"] == (
        "### 4. Target Calculation\nStep A(Target_IN) = 00001100\n\\boxed{00001100}"
    )
    assert "I will compute Step A before continuing." not in result["visible_text"]


def test_run_agent_loop_summary_infers_target_steps_from_ordered_tool_calls() -> None:
    responses = iter(
        [
            {
                "message": {
                    "role": "assistant",
                    "content": "First I will compute the example column.",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "bit_ops",
                                "arguments": {
                                    "op": "shl",
                                    "a": ["00000011", "00000101"],
                                    "k": "2",
                                },
                            }
                        }
                    ],
                },
                "done_reason": "stop",
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "Now apply Step A to Target_IN.",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "bit_ops",
                                "arguments": {"op": "shl", "a": "00000011", "k": "2"},
                            }
                        }
                    ],
                },
                "done_reason": "stop",
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "Now apply Step B to Target_IN.",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "bit_ops",
                                "arguments": {"op": "not", "a": "00001100"},
                            }
                        }
                    ],
                },
                "done_reason": "stop",
            },
            {
                "message": {
                    "role": "assistant",
                    "content": (
                        "### 4. Target Calculation\n"
                        "Target_IN = 00000011\n"
                        "Step A(Target_IN) = 00001100\n"
                        "Step B(Target_IN) = 11110011\n"
                        "\\boxed{11110011}"
                    ),
                },
                "done_reason": "stop",
            },
        ]
    )

    def _request_chat(
        _url: str, _payload: dict[str, object], _timeout: float
    ) -> dict[str, object]:
        return next(responses)

    def _tool_runner(arguments: dict[str, object]) -> dict[str, object]:
        if arguments == {"op": "shl", "a": ["00000011", "00000101"], "k": "2"}:
            return {"ok": True, "results": ["00001100", "00010100"]}
        if arguments == {"op": "shl", "a": "00000011", "k": "2"}:
            return {"ok": True, "result": "00001100"}
        if arguments == {"op": "not", "a": "00001100"}:
            return {"ok": True, "result": "11110011"}
        raise AssertionError(f"unexpected arguments: {arguments}")

    result = run_agent_loop(
        model="nemotron",
        full_prompt="user",
        request_chat=_request_chat,
        tool_runner=_tool_runner,
        url="http://localhost:11434/api/chat",
        timeout_seconds=5.0,
        max_turns=6,
        temperature=None,
        think=True,
    )
    summary = build_summary(
        problem_id="demo",
        variant_name="proof-teacher",
        model="nemotron",
        gold_answer="11110011",
        visible_text=result["visible_text"],
        tool_calls=result["tool_calls_log"],
        assistant_turn_count=result["assistant_turn_count"],
        stop_reason=result["stop_reason"],
        thinking_text=result["thinking_text"],
        run_exit_ok=True,
        target_input="00000011",
        target_step_count_expected=2,
        target_step_labels_expected=["Step A", "Step B"],
        target_step_expressions_expected=["SHL_2(IN)", "NOT(Step A)"],
    )

    assert [call["phase"] for call in summary["ordered_tool_calls"]] == [
        "examples",
        "target",
        "target",
    ]
    assert [call["step_label"] for call in summary["ordered_tool_calls"]] == [
        None,
        "Step A",
        "Step B",
    ]
    assert summary["target_tool_calls_present"] is True
    assert summary["target_step_count_observed"] == 2
    assert summary["boxed_matches_final_target_output"] is True
    assert summary["target_grounding_ok"] is True
    assert summary["transcript_consistent"] is True
    assert summary["visible_grounding_ok"] is True


def test_run_agent_loop_preserves_request_on_timeout() -> None:
    def _request_chat(
        _url: str, _payload: dict[str, object], _timeout: float
    ) -> dict[str, object]:
        raise TimeoutError("timed out")

    def _tool_runner(_arguments: dict[str, object]) -> dict[str, object]:
        raise AssertionError("tool runner should not be called")

    try:
        run_agent_loop(
            model="nemotron",
            full_prompt="user",
            request_chat=_request_chat,
            tool_runner=_tool_runner,
            url="http://localhost:11434/api/chat",
            timeout_seconds=5.0,
            max_turns=4,
            temperature=None,
            think=True,
        )
    except Exception as exc:
        partial = getattr(exc, "partial_result")
    else:
        raise AssertionError("run_agent_loop should have failed")

    assert len(partial["raw_log"]) == 1
    assert partial["raw_log"][0]["kind"] == "request"
    assert partial["stop_reason"] == "request_error"


def test_build_parser_accepts_dataset_override() -> None:
    args = build_parser().parse_args(
        ["--dataset-jsonl", "/tmp/custom.jsonl", "--problem", "0245b9bb"]
    )

    assert args.dataset_jsonl == Path("/tmp/custom.jsonl")
    assert args.problems == ["0245b9bb"]


def test_build_parser_uses_gemma_reasoning_defaults() -> None:
    args = build_parser().parse_args([])

    assert args.model == DEFAULT_MODEL
    assert args.variant == DEFAULT_VARIANT
    assert args.timeout == 720.0
    assert args.max_turns == 120
    assert args.think is True
