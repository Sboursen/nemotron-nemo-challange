"""Provider-agnostic LLM client using OpenAI-compatible Chat Completions API."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Literal


ThinkingSetting = bool | Literal["high", "medium", "low"] | None


@dataclass
class LLMConfig:
    """Configuration for the LLM client."""

    model: str
    base_url: str = "http://localhost:11434/v1"
    api_key: str = "ollama"
    timeout: int = 900
    provider_name: str = ""
    temperature: float = 0.2
    top_p: float = 0.95
    thinking: ThinkingSetting = None
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LLMResponse:
    """Normalized LLM response."""

    content: str
    raw: dict[str, Any]


class LLMClientError(RuntimeError):
    """Error from the LLM client."""


class LLMClient:
    """Provider-agnostic client using OpenAI Chat Completions API shape."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def chat(
        self,
        *,
        system_prompt: str | None = None,
        user_prompt: str,
        format: dict[str, Any] | None = None,
        thinking: ThinkingSetting = None,
        options: dict[str, Any] | None = None,
    ) -> LLMResponse:
        """Send a chat completion request and return the normalized response."""
        merged_options = self._normalize_options(self.config.options)
        if options is not None:
            merged_options.update(self._normalize_options(options))

        messages = [{"role": "user", "content": user_prompt}]
        if system_prompt is not None:
            messages.insert(0, {"role": "system", "content": system_prompt})

        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": merged_options.get("temperature", self.config.temperature),
            "top_p": merged_options.get("top_p", self.config.top_p),
        }

        top_k = merged_options.get("top_k")
        if top_k is not None:
            payload["top_k"] = top_k

        reasoning_effort = self._normalize_reasoning_effort(
            self._resolve_thinking(thinking)
        )
        if reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort

        if format is not None:
            if "/v1" in self.config.base_url:
                payload["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "structured_output",
                        "strict": True,
                        "schema": format,
                    },
                }
            else:
                payload["format"] = format

        response = self._post(payload)
        raw = (
            response.json()
            if hasattr(response, "json")
            else json.loads(
                response.read().decode("utf-8")
                if hasattr(response, "read")
                else str(response)
            )
        )

        content = raw["choices"][0]["message"]["content"].strip()
        return LLMResponse(content=content, raw=raw)

    def _resolve_thinking(self, thinking: ThinkingSetting) -> ThinkingSetting:
        if thinking is not None:
            return thinking
        if self.config.thinking is not None:
            return self.config.thinking
        if self._is_ollama_provider():
            return "high"
        return None

    def _is_ollama_provider(self) -> bool:
        provider_name = self.config.provider_name.strip().lower()
        if provider_name:
            return provider_name == "ollama"
        return self.config.base_url.startswith("http://localhost:11434")

    def _normalize_reasoning_effort(self, thinking: ThinkingSetting) -> str | None:
        if thinking is None:
            return None
        if thinking is True:
            return "high"
        if thinking is False:
            return "none"
        if thinking in {"high", "medium", "low"}:
            return thinking
        raise LLMClientError(
            "thinking must be one of True, False, 'high', 'medium', or 'low'"
        )

    def _normalize_options(self, options: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(options)
        if "topp" in normalized:
            normalized["top_p"] = normalized.pop("topp")
        if "topk" in normalized:
            normalized["top_k"] = normalized.pop("topk")
        return normalized

    def _post(self, payload: dict[str, Any]) -> Any:
        """Send POST request to the chat completions endpoint."""
        url = f"{self.config.base_url}/chat/completions"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.api_key}",
            },
            method="POST",
        )

        try:
            response = urllib.request.urlopen(req, timeout=self.config.timeout)
        except urllib.error.URLError as exc:
            raise LLMClientError(f"LLM request failed: {exc}") from exc

        body = json.loads(response.read().decode("utf-8"))

        return _HttpResponse(status_code=response.status, _body=body)


@dataclass
class _HttpResponse:
    """Minimal mock-compatible HTTP response."""

    status_code: int
    _body: dict[str, Any]

    def json(self) -> dict[str, Any]:
        return self._body
