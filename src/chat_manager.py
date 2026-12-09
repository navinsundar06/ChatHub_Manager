"""
chat_manager.py
---------------
Handles saving/loading chat conversations as JSON files inside each profile's
folder, and sending messages to OpenAI using the official `openai` Python SDK.
Errors are converted into plain-language messages for beginners.
"""

import json
from pathlib import Path
from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

from src.audit_logger import log_action
from src.profile_manager import DEFAULT_PROFILES_DIR

DEFAULT_CONFIG_PATH = Path("config.json")


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> dict:
    """
    Reads model settings (like model name, temperature, max_tokens) from config.json.
    """
    if not config_path.exists():
        # Sensible fallback if config.json is missing.
        return {"model": "gpt-4o-mini", "temperature": 0.7, "max_tokens": 1000}
    return json.loads(config_path.read_text(encoding="utf-8"))


def get_conversation_path(
    profile_name: str,
    thread_id: str = "default",
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
) -> Path:
    """
    Returns the path to a specific chat thread's JSON file for a profile.
    Example: data/profiles/Work/chat_1.json
    """
    return profiles_dir / profile_name / f"{thread_id}.json"


def load_conversation(
    profile_name: str,
    thread_id: str = "default",
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
) -> list[dict[str, str]]:
    """
    Loads a saved conversation (a list of {"role": ..., "content": ...} dicts)
    from the profile's folder. Returns an empty list if no history exists yet.
    """
    chat_file = get_conversation_path(profile_name, thread_id, profiles_dir)
    if not chat_file.exists():
        return []
    return json.loads(chat_file.read_text(encoding="utf-8"))


def save_conversation(
    profile_name: str,
    messages: list[dict[str, str]],
    thread_id: str = "default",
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
) -> None:
    """
    Saves a conversation list to a JSON file inside the profile's folder.
    """
    chat_file = get_conversation_path(profile_name, thread_id, profiles_dir)
    chat_file.parent.mkdir(parents=True, exist_ok=True)
    chat_file.write_text(json.dumps(messages, indent=2), encoding="utf-8")


def send_message(
    profile_name: str,
    api_key: str,
    messages: list[dict[str, str]],
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> tuple[str, int]:
    """
    Sends the conversation to the configured AI provider (OpenAI or an
    OpenAI-compatible endpoint) and returns (assistant_reply, tokens_used).
    Converts technical SDK errors into plain-language RuntimeErrors.
    """
    config = load_config(config_path)
    model_name = config.get("model", "gpt-4o-mini")
    base_url = config.get("base_url", "").strip()
    temperature = config.get("temperature", 0.7)
    max_tokens = config.get("max_tokens", 1000)

    # Step 1: Some local providers (like Ollama) do not check the API key,
    # but the OpenAI SDK still requires a non-empty string.
    if not api_key:
        if base_url:
            effective_key = "not-needed"
        else:
            raise RuntimeError(
                f"No API key found for profile '{profile_name}'. Please add a valid API key."
            )
    else:
        effective_key = api_key

    # Step 2: Create the OpenAI client.
    # Pass base_url only if it is set; otherwise use the official OpenAI endpoint.
    if base_url:
        client = OpenAI(api_key=effective_key, base_url=base_url)
    else:
        client = OpenAI(api_key=effective_key)

    try:
        # Step 3: Call the Chat Completions API.
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # Step 4: Extract the AI's reply text and token usage.
        reply_text = response.choices[0].message.content or ""
        tokens_used = response.usage.total_tokens if response.usage else 0

        # Step 5: Log the action (never log message content or API keys!).
        log_action("CHAT_SENT", f"profile={profile_name}, model={model_name}, tokens={tokens_used}")
        return reply_text, tokens_used

    except AuthenticationError as exc:
        log_action("CHAT_ERROR_AUTH", f"profile={profile_name}")
        raise RuntimeError(
            "Invalid API key. Please check the API key for this profile."
        ) from exc

    except RateLimitError as exc:
        log_action("CHAT_ERROR_RATE_LIMIT", f"profile={profile_name}")
        raise RuntimeError(
            "Rate limit reached or quota exceeded. Please wait a moment or check your provider's usage limits."
        ) from exc

    except (APIConnectionError, APITimeoutError) as exc:
        log_action("CHAT_ERROR_NETWORK", f"profile={profile_name}")
        raise RuntimeError(
            "Could not reach the AI service at the configured address. "
            "Check that the service is running and the address in config.json is correct."
        ) from exc

    except Exception as exc:
        log_action("CHAT_ERROR_UNKNOWN", f"profile={profile_name}")
        raise RuntimeError(
            f"Something went wrong while talking to the AI service: {exc}"
        ) from exc
