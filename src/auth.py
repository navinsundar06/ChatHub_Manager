"""
auth.py
-------
Simple team login helper using salted PBKDF2-SHA256 password hashes.
Approved usernames and their salted hashes are read from either:
1. Streamlit's `st.secrets["users"]` (e.g., on Streamlit Community Cloud), or
2. The `CHATHUB_USERS_JSON` environment variable (e.g., '{"alice": "salt$hash"}').

Never store plain-text passwords in the repository.
"""

import hashlib
import hmac
import json
import os
import secrets


def hash_password(password: str, salt: str | None = None) -> str:
    """
    Creates a salted PBKDF2-SHA256 hash in the format 'salt$hex_hash'.
    Use this helper in Python to generate hashes for your team members.
    """
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 600_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """
    Checks a plain-text password against a stored 'salt$hex_hash' string.
    """
    if "$" not in stored_hash:
        return False
    salt, expected_hex = stored_hash.split("$", 1)
    computed = hash_password(password, salt=salt)
    return hmac.compare_digest(computed, f"{salt}${expected_hex}")


def load_users() -> dict[str, str]:
    """
    Loads the {username: salted_hash} mapping from environment variables
    or Streamlit's host secrets settings.
    """
    env_users = os.environ.get("CHATHUB_USERS_JSON")
    if env_users:
        return json.loads(env_users)

    try:
        import streamlit as st
        if "users" in st.secrets:
            return dict(st.secrets["users"])
    except Exception:
        pass

    return {}
