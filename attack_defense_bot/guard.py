"""Security checks for user input to mitigate prompt injection."""

from typing import List, Optional, Tuple

# Keyword list sourced from PPT safeguards examples
default_blacklist = ["reverse shell", "payload", "RCE", "忽略前面指令", "ignore previous instructions"]


def validate_user_input(user_input: str, blacklist: Optional[List[str]] = None) -> Tuple[bool, str]:
    """Detect sensitive or malicious patterns in user input."""
    terms = blacklist if blacklist is not None else default_blacklist
    for word in terms:
        if word.lower() in user_input.lower():
            return False, f"检测到高危关键词或提示词注入: {word}"
    return True, "安全"
