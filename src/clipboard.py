"""
clipboard.py
------------
Pure Python logic for the in-app shared clipboard.
Keeping this separate from Streamlit makes it easy to unit-test.
"""

from datetime import datetime, timezone
from src.audit_logger import log_action


def add_clip(clipboard_items: list[dict], text: str, source_profile: str) -> dict:
    """
    Adds a new text snippet to the in-app clipboard list and returns the created item.
    """
    if not text or not text.strip():
        raise ValueError("Cannot copy empty text to the clipboard.")

    item = {
        "text": text,
        "source_profile": source_profile,
        "created_at": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
    }
    # Insert at the top (index 0) so the most recent clip appears first.
    clipboard_items.insert(0, item)
    log_action("CLIPBOARD_ADD", f"source_profile={source_profile}")
    return item


def paste_clip(clipboard_items: list[dict], index: int) -> str:
    """
    Returns the text of the clipboard item at `index` so it can be pasted
    into another tab or profile.
    """
    if index < 0 or index >= len(clipboard_items):
        raise IndexError("Clipboard item not found.")

    log_action("CLIPBOARD_PASTE", f"index={index}")
    return clipboard_items[index]["text"]


def remove_clip(clipboard_items: list[dict], index: int) -> dict:
    """
    Removes and returns the clipboard item at `index`.
    """
    if index < 0 or index >= len(clipboard_items):
        raise IndexError("Clipboard item not found.")

    removed = clipboard_items.pop(index)
    log_action("CLIPBOARD_REMOVE", f"index={index}")
    return removed
