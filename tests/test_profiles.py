"""
test_profiles.py
----------------
Tests for profile_manager.py (adding, renaming, removing profiles,
and storing the optional provider in profile.json).
"""

import json
from cryptography.fernet import Fernet

from src.profile_manager import (
    add_profile,
    get_profile_api_key,
    get_profile_provider,
    list_profiles,
    remove_profile,
    rename_profile,
)


def test_add_rename_remove_profile(tmp_path, monkeypatch):
    """
    Verifies that a profile can be added, renamed, and removed,
    and that its provider is stored in profile.json (not usage.json).
    """
    monkeypatch.setenv("CHATHUB_ENCRYPTION_KEY", Fernet.generate_key().decode())
    profiles_dir = tmp_path / "profiles"
    keys_file = tmp_path / "keys.enc"

    # 1. Add profile
    add_profile("Work", "sk-work-1234", profiles_dir=profiles_dir, keys_file=keys_file, provider="groq")
    assert list_profiles(profiles_dir=profiles_dir, keys_file=keys_file) == ["Work"]
    assert get_profile_api_key("Work", keys_file=keys_file) == "sk-work-1234"
    assert get_profile_provider("Work", profiles_dir=profiles_dir) == "groq"

    # Confirm usage.json only has requests and tokens.
    usage_data = json.loads((profiles_dir / "Work" / "usage.json").read_text(encoding="utf-8"))
    assert set(usage_data.keys()) == {"requests", "tokens"}

    # 2. Rename profile
    rename_profile("Work", "ClientA", profiles_dir=profiles_dir, keys_file=keys_file)
    assert list_profiles(profiles_dir=profiles_dir, keys_file=keys_file) == ["ClientA"]
    assert get_profile_api_key("ClientA", keys_file=keys_file) == "sk-work-1234"

    # 3. Remove profile
    remove_profile("ClientA", profiles_dir=profiles_dir, keys_file=keys_file)
    assert list_profiles(profiles_dir=profiles_dir, keys_file=keys_file) == []
