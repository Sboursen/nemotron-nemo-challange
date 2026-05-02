from __future__ import annotations

from pathlib import Path

from run_direct import (
    DEFAULT_MODEL,
    DEFAULT_REASONING_EFFORT,
    DEFAULT_VARIANT,
    build_parser,
    run_agent_loop,
)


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
                                "arguments": {"op": "not", "a": "0b00000000"},
                            }
                        }
                    ],
                },
                "done_reason": "stop",
            },
            {
                "message": {
                    "role": "assistant",
                    "content": '<reasoning>\n# Final Validation\nX = bit_ops("not","0b00000000") = 0b11111111\n</reasoning>\n\n\\boxed{11111111}',
                    "thinking": "hidden",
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
                "messages": list(_payload["messages"]),
            }
        )
        return next(responses)

    def _tool_runner(arguments: dict[str, object]) -> dict[str, object]:
        assert arguments == {"op": "not", "a": "0b00000000"}
        return {"ok": True, "result": "0b11111111"}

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
    assert payloads[0]["think"] is True
    assert payloads[0]["reasoning"] == {"effort": DEFAULT_REASONING_EFFORT}
    assert result["thinking_text"].endswith("hidden")
    assert "[TOOL CALL: bit_ops" in result["thinking_text"]
    assert result["visible_text"].endswith("\\boxed{11111111}")
    assert len(result["tool_calls_log"]) == 1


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
