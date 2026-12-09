"""
crypto_utils.py
---------------
Handles encrypting, decrypting, and masking OpenAI API keys.
We NEVER store API keys in plain text. Instead, we use the `cryptography`
library's Fernet symmetric encryption, with the master encryption key
read from an environment variable (`CHATHUB_ENCRYPTION_KEY`).
"""

import json
import os
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken

# Name of the environment variable that holds the master encryption key.
ENV_KEY_NAME = "CHATHUB_ENCRYPTION_KEY"

# Default path where the encrypted API keys file will be saved.
DEFAULT_KEYS_FILE = Path("data/keys.enc")


def get_cipher() -> Fernet:
    """
    Reads the encryption key from the environment variable (or Streamlit host
    secrets) and returns a Fernet cipher object ready to encrypt or decrypt data.
    """
    # Step 1: Read the key from the environment variable, or fall back to st.secrets.
    key = os.environ.get(ENV_KEY_NAME)
    if not key:
        try:
            import streamlit as st
            key = st.secrets.get(ENV_KEY_NAME)
        except Exception:
            key = None

    # Step 2: If the key is missing, raise a clear, helpful error message.
    if not key:
        raise ValueError(
            f"Missing encryption key! Please set the '{ENV_KEY_NAME}' environment variable. "
            "See README.md for step-by-step instructions."
        )

    # Step 3: Fernet expects the key as bytes, so we encode the string to UTF-8.
    try:
        return Fernet(key.strip().encode("utf-8"))
    except Exception as exc:
        raise ValueError(
            f"The '{ENV_KEY_NAME}' environment variable is not a valid Fernet key."
        ) from exc


def load_all_keys(keys_file: Path = DEFAULT_KEYS_FILE) -> dict[str, str]:
    """
    Loads and decrypts all saved profile API keys from disk.
    Returns a dictionary like: {"Work": "sk-...", "Personal": "sk-..."}
    """
    # If the encrypted file doesn't exist yet (first run), return an empty dictionary.
    if not keys_file.exists():
        return {}

    cipher = get_cipher()
    encrypted_data = keys_file.read_bytes()

    # If the file is empty, return an empty dictionary.
    if not encrypted_data:
        return {}

    try:
        # Decrypt the bytes back into a JSON string, then parse it into a Python dict.
        decrypted_bytes = cipher.decrypt(encrypted_data)
        return json.loads(decrypted_bytes.decode("utf-8"))
    except InvalidToken as exc:
        raise ValueError(
            "Could not decrypt API keys. The CHATHUB_ENCRYPTION_KEY may be wrong "
            "or the keys.enc file may be corrupted."
        ) from exc


def save_all_keys(keys: dict[str, str], keys_file: Path = DEFAULT_KEYS_FILE) -> None:
    """
    Encrypts the dictionary of profile API keys and saves it to disk.
    """
    # Make sure the parent folder (e.g., data/) exists before writing.
    keys_file.parent.mkdir(parents=True, exist_ok=True)

    cipher = get_cipher()
    # Convert the Python dict to a JSON string, then to bytes, then encrypt it.
    json_bytes = json.dumps(keys).encode("utf-8")
    encrypted_data = cipher.encrypt(json_bytes)

    keys_file.write_bytes(encrypted_data)


def mask_key(api_key: str) -> str:
    """
    Masks an API key so only the last 4 characters are visible in the UI.
    Example: "sk-proj-1234567890abcd" -> "****abcd"
    """
    if not api_key:
        return "(not set)"
    if len(api_key) <= 4:
        return "****"
    return f"****{api_key[-4:]}"
