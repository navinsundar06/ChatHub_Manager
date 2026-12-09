"""
test_clipboard.py
-----------------
Tests for clipboard.py (adding, pasting, and removing clips).
"""

from src.clipboard import add_clip, paste_clip, remove_clip


def test_clipboard_add_paste_remove():
    """
    Verifies that text can be added to the in-app clipboard,
    pasted by index, and removed.
    """
    clips = []

    add_clip(clips, "Hello from Work", "Work")
    assert len(clips) == 1
    assert clips[0]["source_profile"] == "Work"

    pasted = paste_clip(clips, 0)
    assert pasted == "Hello from Work"

    removed = remove_clip(clips, 0)
    assert removed["text"] == "Hello from Work"
    assert clips == []
