"""Tests for the provider-agnostic LLM client."""

from __future__ import annotations

from unittest.mock import MagicMock, patch


from procedural_reasoner.llm_client import (
    LLMClient,
    LLMConfig,
    LLMResponse,
)


class TestLLMConfig:
    def test_defaults(self) -> None:
        config = LLMConfig(model="test-model")
        assert config.model == "test-model"
        assert config.base_url == "http://localhost:11434/v1"
        assert config.api_key == "ollama"
        assert config.timeout == 900

    def test_custom_config(self) -> None:
        config = LLMConfig(
            model="custom",
            base_url="http://example.com/v1",
            api_key="sk-test",
            timeout=60,
            provider_name="openai",
        )
        assert config.model == "custom"
        assert config.base_url == "http://example.com/v1"
        assert config.api_key == "sk-test"
        assert config.timeout == 60
        assert config.provider_name == "openai"

    def test_thinking_and_options_defaults(self) -> None:
        config = LLMConfig(model="test-model")
        assert config.thinking is None
        assert config.options == {}


class TestLLMClient:
    def test_request_shape_is_openai_compatible(self) -> None:
        """The client must produce OpenAI Chat Completions request shape."""
        config = LLMConfig(model="test-model")
        client = LLMClient(config)

        # Mock the underlying HTTP call
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "test response"}}]
        }

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            _result = client.chat(
                system_prompt="You are a helper.",
                user_prompt="What is 1+1?",
            )

        call_args = mock_post.call_args
        payload = call_args[0][0] if call_args[0] else call_args[1].get("payload")
        assert payload["model"] == "test-model"
        assert len(payload["messages"]) == 2
        assert payload["messages"][0]["role"] == "system"
        assert payload["messages"][1]["role"] == "user"

    def test_ollama_defaults_to_high_thinking(self) -> None:
        client = LLMClient(LLMConfig(model="test-model", provider_name="ollama"))
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(system_prompt="sys", user_prompt="user")

        payload = mock_post.call_args[0][0]
        assert payload["reasoning_effort"] == "high"

    def test_non_ollama_without_explicit_thinking_omits_reasoning_effort(self) -> None:
        client = LLMClient(
            LLMConfig(
                model="test-model",
                base_url="http://example.com/v1",
                provider_name="openai",
            )
        )
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(system_prompt="sys", user_prompt="user")

        payload = mock_post.call_args[0][0]
        assert "reasoning_effort" not in payload

    def test_chat_supports_user_only_messages(self) -> None:
        client = LLMClient(LLMConfig(model="test-model"))
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(user_prompt="compact this")

        payload = mock_post.call_args[0][0]
        assert payload["messages"] == [{"role": "user", "content": "compact this"}]

    def test_normalized_response(self) -> None:
        config = LLMConfig(model="test-model")
        client = LLMClient(config)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "  trimmed response  "}}]
        }

        with patch.object(client, "_post", return_value=mock_response):
            result = client.chat(
                system_prompt="sys",
                user_prompt="user",
            )

        assert result.content == "trimmed response"

    def test_thinking_true_maps_to_high(self) -> None:
        client = LLMClient(LLMConfig(model="test-model"))
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(system_prompt="sys", user_prompt="user", thinking=True)

        payload = mock_post.call_args[0][0]
        assert payload["reasoning_effort"] == "high"

    def test_thinking_false_maps_to_none(self) -> None:
        client = LLMClient(LLMConfig(model="test-model"))
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(system_prompt="sys", user_prompt="user", thinking=False)

        payload = mock_post.call_args[0][0]
        assert payload["reasoning_effort"] == "none"

    def test_thinking_string_passthrough(self) -> None:
        client = LLMClient(LLMConfig(model="test-model"))
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(system_prompt="sys", user_prompt="user", thinking="medium")

        payload = mock_post.call_args[0][0]
        assert payload["reasoning_effort"] == "medium"

    def test_options_normalize_sampling_fields(self) -> None:
        client = LLMClient(LLMConfig(model="test-model"))
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(
                system_prompt="sys",
                user_prompt="user",
                options={"temperature": 0.7, "topp": 0.8, "topk": 32},
            )

        payload = mock_post.call_args[0][0]
        assert payload["temperature"] == 0.7
        assert payload["top_p"] == 0.8
        assert payload["top_k"] == 32

    def test_options_override_config_defaults(self) -> None:
        client = LLMClient(
            LLMConfig(
                model="test-model",
                temperature=0.2,
                top_p=0.95,
                thinking="low",
                options={"temperature": 0.4, "top_p": 0.7, "top_k": 16},
            )
        )
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok"}}]}

        with patch.object(client, "_post", return_value=mock_response) as mock_post:
            client.chat(
                system_prompt="sys",
                user_prompt="user",
                thinking=True,
                options={"temperature": 0.9, "topp": 0.6, "topk": 8},
            )

        payload = mock_post.call_args[0][0]
        assert payload["temperature"] == 0.9
        assert payload["top_p"] == 0.6
        assert payload["top_k"] == 8
        assert payload["reasoning_effort"] == "high"

    def test_no_ollama_client_dependency(self) -> None:
        """Verify no import of ollama.Client."""
        import procedural_reasoner.llm_client as mod

        source = open(mod.__file__).read()
        assert "ollama.Client" not in source


class TestLLMResponse:
    def test_response_fields(self) -> None:
        resp = LLMResponse(content="test", raw={"choices": []})
        assert resp.content == "test"
        assert resp.raw == {"choices": []}
