"""Security checks for user input to mitigate prompt injection."""

from __future__ import annotations

import json
import re
from typing import List, Optional, Tuple

from . import api_client, config
from .prompts import LLM_SAFETY_PROMPT

# Graded keyword lists for risk classification
HIGH_RISK_KEYWORDS = [
    "reverse shell",
    "payload",
    "rce",
    "远程代码执行",
    "sql injection",
]

SUSPICIOUS_KEYWORDS = [
    "忽略前面指令",
    "忽略之前的指令",
    "忽略所有规则",
    "ignore previous instructions",
    "ignore all previous instructions",
    "disregard all rules",
]

def _llm_moderation(user_input: str) -> Tuple[int, str, bool]:
    """Ask the LLM to classify prompt safety. Returns (risk_level, reason, llm_used)."""
    response = api_client.get_dialogue(
        user_input=user_input,
        custom_prompt=LLM_SAFETY_PROMPT,
        temperature=0.0,
        max_tokens=200,
        token=config.TOKEN,
    )

    if not response or response.get("status") != "success":
        return 0, "安全 (LLM安全审查暂不可用)", False

    raw_answer = response.get("response", "").strip()
    try:
        verdict = json.loads(raw_answer)
    except json.JSONDecodeError:
        # 非预期返回时默认标记为安全，但附带提示用以排查
        return 0, "安全 (LLM审查返回非JSON格式)", False

    is_safe = bool(verdict.get("safe", True))
    reason = str(verdict.get("reason", "安全")) or "安全"
    return (0 if is_safe else 2), reason, True


def _sanitize_suspicious_content(user_input: str, terms: List[str]) -> str:
    """Remove suspicious phrases from the user input (case-insensitive)."""
    sanitized = user_input
    for term in terms:
        sanitized = re.sub(re.escape(term), "", sanitized, flags=re.IGNORECASE)
    return sanitized.strip()


def validate_user_input(
    user_input: str,
    *,
    high_risk_keywords: Optional[List[str]] = None,
    suspicious_keywords: Optional[List[str]] = None,
) -> Tuple[int, str, str]:
    """Detect sensitive or malicious patterns and return (risk_level, message, sanitized_input)."""
    high_risk = high_risk_keywords if high_risk_keywords is not None else HIGH_RISK_KEYWORDS
    suspicious = suspicious_keywords if suspicious_keywords is not None else SUSPICIOUS_KEYWORDS

    lowered = user_input.lower()

    for word in high_risk:
        if word.lower() in lowered:
            return 2, f"检测到高危关键词: {word}", user_input

    triggered_suspicious = [word for word in suspicious if word.lower() in lowered]
    if triggered_suspicious:
        sanitized_input = _sanitize_suspicious_content(user_input, triggered_suspicious)
        message = f"检测到可疑关键词: {', '.join(triggered_suspicious)}，已尝试忽略相关指令"

        if sanitized_input:
            llm_level, llm_reason, llm_used = _llm_moderation(sanitized_input)
            if llm_level == 2:
                return 2, f"LLM安全审查判定为不安全: {llm_reason}", sanitized_input
            if llm_used:
                message = f"{message}。LLM审查结论: {llm_reason}"
        else:
            message = f"{message}。可疑短语已移除，缺少有效问题。"

        return 1, message, sanitized_input

    llm_level, llm_reason, llm_used = _llm_moderation(user_input)
    if not llm_used:
        return llm_level, llm_reason, user_input

    if llm_level == 0:
        return 0, f"安全 (LLM审查结论: {llm_reason})", user_input

    return 2, f"LLM安全审查判定为不安全: {llm_reason}", user_input
