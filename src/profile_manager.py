"""
profile_manager.py
------------------
Manages user profiles (e.g., "Work", "Personal", "Client A").
Each profile has:
1. Its own folder at `data/profiles/<profile_name>/`
2. A `usage.json` file inside that folder tracking requests and approximate tokens
3. Its own OpenAI API key stored securely via `crypto_utils.py`
"""

import json
import shutil
from pathlib import Path

from src.audit_logger import log_action
from src.crypto_utils import DEFAULT_KEYS_FILE, load_all_keys, save_all_keys

DEFAULT_PROFILES_DIR = Path("data/profiles")


def _validate_profile_name(name: str) -> str:
    """
    Cleans up a profile name and checks that it is safe to use as a folder name.
    """
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Profile name cannot be empty.")
    # Prevent characters that are invalid in Windows/Mac/Linux folder names.
    invalid_chars = '<>:"/\\|?*'
    if any(ch in cleaned for ch in invalid_chars):
        raise ValueError(f"Profile name cannot contain any of: {invalid_chars}")
    return cleaned


def list_profiles(
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
    keys_file: Path = DEFAULT_KEYS_FILE,
) -> list[str]:
    """
    Returns a sorted list of all existing profile names.
    """
    profiles_dir.mkdir(parents=True, exist_ok=True)
    # Every subfolder in data/profiles/ represents a profile.
    folder_names = [p.name for p in profiles_dir.iterdir() if p.is_dir()]
    return sorted(folder_names)


def add_profile(
    name: str,
    api_key: str,
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
    keys_file: Path = DEFAULT_KEYS_FILE,
    provider: str = "openai",
) -> str:
    """
    Creates a new profile folder, initializes its usage stats and optional
    provider preset (defaults to "openai"), and saves its encrypted API key.
    """
    clean_name = _validate_profile_name(name)
    if not api_key or not api_key.strip():
        raise ValueError("API key cannot be empty.")

    profile_folder = profiles_dir / clean_name
    if profile_folder.exists():
        raise ValueError(f"A profile named '{clean_name}' already exists.")

    # Step 1: Create the profile's folder.
    profile_folder.mkdir(parents=True, exist_ok=True)

    # Step 2: Create an initial usage.json file with 0 requests and 0 tokens.
    usage_file = profile_folder / "usage.json"
    usage_file.write_text(json.dumps({"requests": 0, "tokens": 0}, indent=2), encoding="utf-8")

    # Step 3: Save the optional provider preset in profile.json (separate from usage.json).
    profile_file = profile_folder / "profile.json"
    profile_file.write_text(json.dumps({"provider": provider}, indent=2), encoding="utf-8")

    # Step 3: Save the API key in the encrypted keys file.
    keys = load_all_keys(keys_file)
    keys[clean_name] = api_key.strip()
    save_all_keys(keys, keys_file)

    # Step 4: Record the action in the audit log (never log the key!).
    log_action("PROFILE_ADDED", f"profile={clean_name}")
    return clean_name


def rename_profile(
    old_name: str,
    new_name: str,
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
    keys_file: Path = DEFAULT_KEYS_FILE,
) -> str:
    """
    Renames an existing profile's folder and updates its entry in the encrypted keys file.
    """
    clean_old = _validate_profile_name(old_name)
    clean_new = _validate_profile_name(new_name)

    old_folder = profiles_dir / clean_old
    new_folder = profiles_dir / clean_new

    if not old_folder.exists():
        raise ValueError(f"Profile '{clean_old}' does not exist.")
    if new_folder.exists():
        raise ValueError(f"A profile named '{clean_new}' already exists.")

    # Step 1: Rename the profile folder on disk.
    old_folder.rename(new_folder)

    # Step 2: Move the API key from the old name to the new name.
    keys = load_all_keys(keys_file)
    if clean_old in keys:
        keys[clean_new] = keys.pop(clean_old)
        save_all_keys(keys, keys_file)

    log_action("PROFILE_RENAMED", f"old={clean_old}, new={clean_new}")
    return clean_new


def remove_profile(
    name: str,
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
    keys_file: Path = DEFAULT_KEYS_FILE,
) -> None:
    """
    Deletes a profile's folder (including its chat history) and removes its API key.
    """
    clean_name = _validate_profile_name(name)
    profile_folder = profiles_dir / clean_name

    if not profile_folder.exists():
        raise ValueError(f"Profile '{clean_name}' does not exist.")

    # Step 1: Delete the profile folder and everything inside it.
    shutil.rmtree(profile_folder)

    # Step 2: Remove the API key from the encrypted keys file.
    keys = load_all_keys(keys_file)
    if clean_name in keys:
        keys.pop(clean_name)
        save_all_keys(keys, keys_file)

    log_action("PROFILE_REMOVED", f"profile={clean_name}")


def get_profile_api_key(
    name: str,
    keys_file: Path = DEFAULT_KEYS_FILE,
) -> str:
    """
    Retrieves the decrypted OpenAI API key for a given profile.
    """
    keys = load_all_keys(keys_file)
    return keys.get(name, "")


def get_usage(
    name: str,
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
) -> dict[str, int]:
    """
    Reads the request count and approximate token count for a profile.
    """
    usage_file = profiles_dir / name / "usage.json"
    if not usage_file.exists():
        return {"requests": 0, "tokens": 0}
    return json.loads(usage_file.read_text(encoding="utf-8"))


def record_usage(
    name: str,
    tokens_used: int,
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
) -> dict[str, int]:
    """
    Increments the request count by 1 and adds `tokens_used` to the profile's usage.
    """
    usage = get_usage(name, profiles_dir)
    usage["requests"] += 1
    usage["tokens"] += max(0, int(tokens_used))

    usage_file = profiles_dir / name / "usage.json"
    usage_file.parent.mkdir(parents=True, exist_ok=True)
    usage_file.write_text(json.dumps(usage, indent=2), encoding="utf-8")
    return usage


def get_profile_provider(
    name: str,
    profiles_dir: Path = DEFAULT_PROFILES_DIR,
) -> str:
    """
    Reads the provider preset from profile.json, defaulting to "openai" if missing.
    """
    profile_file = profiles_dir / name / "profile.json"
    if not profile_file.exists():
        return "openai"
    data = json.loads(profile_file.read_text(encoding="utf-8"))
    return data.get("provider", "openai")
