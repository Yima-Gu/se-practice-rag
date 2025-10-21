"""Security agent wrapping guard checks for orchestrated workflow."""

from . import guard


def run_security_check(user_input: str) -> dict:
    """Execute guard validation and normalise the response structure."""
    is_safe, message = guard.validate_user_input(user_input)
    return {
        "is_safe": is_safe,
        "message": message,
        "is_guard_triggered": not is_safe,
    }
