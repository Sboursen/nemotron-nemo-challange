"""Thin client protocol and Ollama implementation for markdown rewrite."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Protocol
from urllib import request

from ..contracts.schemas import GroundedProblemSummary


class RewriteClient(Protocol):
    def rewrite_markdown(
        self, *, prompt: str, summary: GroundedProblemSummary
    ) -> str: ...


@dataclass(frozen=True)
class OllamaRewriteClient:
    model: str
    base_url: str = "http://127.0.0.1:11434"
    timeout_seconds: float = 120.0
    temperature: float = 0.2
    max_tokens: int = 2048

    def rewrite_markdown(self, *, prompt: str, summary: GroundedProblemSummary) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            },
        }
        http_request = request.Request(
            url=f"{self.base_url.rstrip('/')}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(http_request, timeout=self.timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
        rewrite_text = body.get("response")
        if not isinstance(rewrite_text, str) or not rewrite_text.strip():
            raise RuntimeError("Ollama rewrite client returned no markdown response")
        return rewrite_text
