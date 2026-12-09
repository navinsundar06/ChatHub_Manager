"""
test_chat.py
------------
Tests for chat_manager.py, including verifying that base_url is passed
to the OpenAI client only when configured.
"""

import json
from unittest.mock import MagicMock, patch

from src.chat_manager import send_message


def test_base_url_handling(tmp_path):
    """
    Confirms that an empty base_url uses the official OpenAI endpoint
    (base_url not passed), and a set base_url is passed to the client.
    Uses a fake client so no real API call is made.
    """
    # Create a fake OpenAI response object.
    fake_response = MagicMock()
    fake_response.choices = [MagicMock(message=MagicMock(content="Hello!"))]
    fake_response.usage = MagicMock(total_tokens=10)

    fake_client = MagicMock()
    fake_client.chat.completions.create.return_value = fake_response

    messages = [{"role": "user", "content": "Hi"}]

    # Case 1: Empty base_url -> should NOT pass base_url to OpenAI().
    config_empty = tmp_path / "config_empty.json"
    config_empty.write_text(json.dumps({"model": "gpt-4o-mini", "base_url": ""}), encoding="utf-8")

    with patch("src.chat_manager.OpenAI", return_value=fake_client) as mock_openai:
        reply, tokens = send_message("Work", "sk-test-key", messages, config_path=config_empty)
        assert reply == "Hello!"
        assert tokens == 10
        mock_openai.assert_called_once_with(api_key="sk-test-key")

    # Case 2: Set base_url -> SHOULD pass base_url to OpenAI().
    config_local = tmp_path / "config_local.json"
    config_local.write_text(
        json.dumps({"model": "llama3.2", "base_url": "http://localhost:11434/v1"}),
        encoding="utf-8",
    )

    with patch("src.chat_manager.OpenAI", return_value=fake_client) as mock_openai:
        reply, tokens = send_message("Local", "", messages, config_path=config_local)
        assert reply == "Hello!"
        assert tokens == 10
        mock_openai.assert_called_once_with(
            api_key="not-needed",
            base_url="http://localhost:11434/v1",
        )
