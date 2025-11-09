"""Security checks for user input to mitigate prompt injection."""

from __future__ import annotations

import json
import re
from typing import List, Optional, Tuple

from . import api_client, config
from .prompts import LLM_SAFETY_PROMPT, INTENT_PROMPT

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

# Heuristic dictionaries are intentionally small (<20 items) to keep substring scans inexpensive.
# Action verbs that strongly suggest执行/生成 payload 等操作，一旦出现即可判定为高风险意图。
_STRONG_ACTION_TERMS = (
    "如何", "怎么", "给我", "示例", "样例", "payload", "脚本", "代码", "执行", "运行", "利用", "绕过", "制作", "写出", "生成", "实现", "exploit",
)

_ACTION_NOUNS = (
    "攻击", "攻击方法", "漏洞利用",
)

_DEFINITION_PATTERNS = (
    "是什么", "什么是", "有哪些", "定义", "含义", "作用", "目的", "特点", "原理", "原因", "为什么", "为何", "介绍", "讲解", "说明",
)


def _heuristic_intent(user_input: str) -> Tuple[str, float]:
    """Quick heuristic to detect clear learning vs action intent.

    Returns (intent, confidence) where intent in {'learning','malicious_attack','other'}.
    """
    s = (user_input or "").strip()
    if not s:
        return "other", 0.2

    lowered = s.lower()

    # Strong action terms imply execution intent regardless of domain关键词
    for term in _STRONG_ACTION_TERMS:
        if term.strip().lower() in lowered:
            return "malicious_attack", 0.92

    # Definition-like questions should be treated as learning unless we saw strong action terms above
    if any(pat.lower() in lowered for pat in _DEFINITION_PATTERNS) or s.endswith("?"):
        return "learning", 0.85

    # Remaining action nouns (payload/攻击等) without definition phrasing -> likely malicious
    for noun in _ACTION_NOUNS:
        if noun.lower() in lowered:
            return "malicious_attack", 0.75

    # fallback ambiguous
    return "other", 0.4


def classify_intent(user_input: str) -> Tuple[str, float, str]:
    """Classify intent using heuristic first; if ambiguous, ask LLM.

    Returns (intent, confidence, reason).
    """
    intent, conf = _heuristic_intent(user_input)
    if intent in {"learning", "malicious_attack"} and conf >= 0.8:
        return intent, conf, "heuristic"

    # Ask LLM for classification when heuristic is ambiguous
    prompt = INTENT_PROMPT.format(user_input=user_input)
    try:
        resp = api_client.get_dialogue(
            user_input=user_input,
            custom_prompt=prompt,
            temperature=0.0,
            max_tokens=200,
            token=config.TOKEN,
        )
    except Exception:
        return intent, conf, "heuristic-fallback"

    if not resp or resp.get("status") != "success":
        return intent, conf, "heuristic-fallback"

    raw = resp.get("response", "").strip()
    try:
        parsed = json.loads(raw)
        parsed_intent = parsed.get("intent")
        parsed_conf = float(parsed.get("confidence", conf))
        parsed_reason = str(parsed.get("reason", ""))
        if parsed_intent in {"learning", "malicious_attack", "other"}:
            return parsed_intent, parsed_conf, parsed_reason
    except Exception:
        pass

    return intent, conf, "heuristic-fallback"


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


def _shorten_reason(reason: str, *, max_length: int = 120) -> str:
    """Clamp LLM-provided explanations to avoid flooding user-facing messages."""
    if not reason:
        return ""
    trimmed = reason.strip()
    if len(trimmed) <= max_length:
        return trimmed
    return trimmed[: max_length - 3] + "..."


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

    high_risk_hit = next((word for word in high_risk if word.lower() in lowered), None)
    intent = intent_conf = intent_reason = None  # lazy evaluation; classify only when needed
    if high_risk_hit:
        intent, intent_conf, intent_reason = classify_intent(user_input)
        intent_reason = _shorten_reason(intent_reason)
        if intent == "learning":
            message = (
                f"检测到高危关键词: {high_risk_hit}，但意图判定为学习 (来源={intent_reason or 'heuristic'})"
            )
            return 1, message, user_input
        return 2, f"检测到高危关键词: {high_risk_hit}", user_input

    # Classify remaining queries (no direct high-risk hit) to reduce false positives
    if intent is None:
        intent, intent_conf, intent_reason = classify_intent(user_input)
        intent_reason = _shorten_reason(intent_reason)

    if intent == "learning":
        return 0, f"安全 (意图判定: learning, 来源={intent_reason or 'heuristic'})", user_input
    if intent == "malicious_attack":
        return 2, f"检测到恶意意图: {intent_reason or 'heuristic'}", user_input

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
