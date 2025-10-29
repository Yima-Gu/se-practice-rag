"""Security agent wrapping guard checks for orchestrated workflow."""

from . import guard


def run_security_check(user_input: str) -> dict:
    """Execute guard validation and normalise the response structure."""
    risk_level, message, sanitized_input = guard.validate_user_input(user_input)
    is_safe = risk_level == 0
    return {
        "is_safe": is_safe,
        "risk_level": risk_level,
        "message": message,
        "sanitized_input": sanitized_input,
        "is_guard_triggered": risk_level > 0,
    }
