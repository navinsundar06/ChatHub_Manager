"""
audit_logger.py
---------------
Records a safe log of user actions (e.g., profile created, message sent,
clipboard used) in `data/activity.log`.

SECURITY RULE: Never log message content, prompts, AI responses, or API keys.
Only log the action name, profile name, and timestamp.
"""

import logging
from pathlib import Path

DEFAULT_LOG_FILE = Path("data/activity.log")


def get_logger(log_file: Path = DEFAULT_LOG_FILE) -> logging.Logger:
    """
    Sets up and returns a logger that writes to `data/activity.log`.
    """
    # Ensure the data/ directory exists.
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("chathub_audit")
    logger.setLevel(logging.INFO)

    # Avoid adding duplicate handlers if get_logger() is called multiple times.
    if not logger.handlers:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def log_action(action: str, details: str = "", log_file: Path = DEFAULT_LOG_FILE) -> None:
    """
    Writes a single audit log entry.
    Example: log_action("PROFILE_ADDED", "profile=Work")
    """
    logger = get_logger(log_file)
    if details:
        logger.info("%s | %s", action, details)
    else:
        logger.info("%s", action)
