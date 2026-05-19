"""Thin client protocol and OpenAI-compatible rewrite implementation."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Literal, Protocol
from urllib import error, request

from ..contracts.schemas import GroundedProblemSummary


ThinkingSetting = bool | Literal["high", "medium", "low"] | None


class RewriteClient(Protocol):
    def rewrite_markdown(
        self, *, prompt: str, summary: GroundedProblemSummary
    ) -> str: ...


class RewriteClientError(RuntimeError):
    """Error raised while requesting or parsing LLM rewrite output."""


@dataclass(frozen=True)
class OllamaRewriteClient:
    """Ollama rewrite client using the OpenAI-compatible chat endpoint."""

    model: str
    base_url: str = "http://127.0.0.1:11434"
    api_key: str = "ollama"
    timeout_seconds: float = 900.0
    temperature: float = 0.2
    top_p: float = 0.95
    max_tokens: int = 7200
    think: ThinkingSetting = True

    def rewrite_markdown(self, *, prompt: str, summary: GroundedProblemSummary) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
        }
        reasoning_effort = self._normalize_reasoning_effort(self.think)
        if reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort

        http_request = request.Request(
            url=f"{self._chat_base_url()}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with request.urlopen(
                http_request, timeout=self.timeout_seconds
            ) as response:
                body = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RewriteClientError(
                f"LLM rewrite request failed with HTTP {exc.code}: {detail}"
            ) from exc
        except error.URLError as exc:
            raise RewriteClientError(f"LLM rewrite request failed: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise RewriteClientError("LLM rewrite response was not valid JSON") from exc

        rewrite_text = self._extract_content(body)
        if not isinstance(rewrite_text, str) or not rewrite_text.strip():
            raise RewriteClientError("LLM rewrite client returned no markdown response")
        return rewrite_text

    def _chat_base_url(self) -> str:
        base_url = self.base_url.rstrip("/")
        if base_url.endswith("/chat/completions"):
            return base_url.removesuffix("/chat/completions")
        if base_url.endswith("/v1"):
            return base_url
        if base_url.endswith("/api"):
            return f"{base_url.removesuffix('/api')}/v1"
        return f"{base_url}/v1"

    def _normalize_reasoning_effort(self, thinking: ThinkingSetting) -> str | None:
        if thinking is None:
            return None
        if thinking is True:
            return "high"
        if thinking is False:
            return "none"
        if thinking in {"high", "medium", "low"}:
            return thinking
        raise RewriteClientError(
            "think must be one of True, False, 'high', 'medium', or 'low'"
        )

    def _extract_content(self, body: dict[str, Any]) -> str:
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RewriteClientError(
                "LLM rewrite response did not contain choices[0].message.content"
            ) from exc
        if not isinstance(content, str):
            raise RewriteClientError("LLM rewrite response content was not text")
        return content.strip()
