"""Query rewriting utility: rewrite user queries into retrieval-friendly queries using the LLM.

This module exposes a single function `rewrite_query(user_input)` which calls
`api_client.get_dialogue` with a focused rewrite prompt and returns a short,
keyword-rich query suitable for vector search. On any failure it returns the
original input as a safe fallback.
"""

from __future__ import annotations

from typing import Any, Iterable
import difflib
import re

from . import api_client, config
from .prompts import QUERY_REWRITE_PROMPT


_DEFINITION_HINTS = [
    "是什么", "什么是", "被称为", "称作", "叫什么", "定义", "解释", "原理", "目的", "特点", "作用", "原因", "意义", "介绍", "讲解", "说明",
]

_ACTION_HINTS = [
    "如何", "怎么", "怎样", "示例", "样例", "payload", "脚本", "代码", "利用", "绕过", "执行", "生成", "提供", "编写",
]


def _clean_response(resp: Any) -> str:
    if resp is None:
        return ""
    out = str(resp).strip()
    # Remove surrounding quotes or extra newlines
    out = out.strip(' "\'\n')
    # Prefer first line if multi-line (keep it concise)
    if "\n" in out:
        out = out.splitlines()[0].strip()
    return out


def _normalize_text(s: str) -> str:
    """Normalize text for similarity comparison: lowercase and remove punctuation
    (keep CJK and word characters), collapse whitespace."""
    if not s:
        return ""
    s = s.lower().strip()
    # keep word characters and CJK chars, replace others with space
    s = re.sub(r"[^\w\u4e00-\u9fff]+", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s


def _similarity(a: str, b: str) -> float:
    a_n = _normalize_text(a)
    b_n = _normalize_text(b)
    if not a_n or not b_n:
        return 0.0
    return difflib.SequenceMatcher(None, a_n, b_n).ratio()


def context_similarity(rewritten: str, contexts: Iterable[str]) -> float:
    """Compute the maximum similarity between the rewritten query and any
    retrieved context. Returns a float in [0.0, 1.0]. If no contexts provided,
    returns 0.0.
    """
    if not rewritten:
        return 0.0
    max_sim = 0.0
    for ctx in contexts or []:
        if not ctx:
            continue
        sim = _similarity(rewritten, ctx)
        if sim > max_sim:
            max_sim = sim
            # short-circuit if perfect match
            if max_sim >= 1.0:
                break
    return max_sim


def _looks_like_definition_question(user_input: str) -> bool:
    """Return True if the query appears to ask for a definition rather than execution guidance."""
    if not user_input:
        return False
    text = user_input.strip()
    lowered = text.lower()
    if any(h.lower() in lowered for h in _ACTION_HINTS):
        return False
    return any(hint in text for hint in _DEFINITION_HINTS) or text.endswith("?")


def rewrite_query(user_input: str) -> tuple[str, bool]:
    """Rewrite `user_input` into a retrieval-friendly query.

    Returns a tuple (rewritten_query, used_rewrite_flag).
    - `rewritten_query` is the cleaned rewrite on success, or the original
      `user_input` on failure.
    - `used_rewrite_flag` is True when the LLM produced a different, non-empty
      rewrite; False when fall back to original input.
    """
    if not user_input:
        return user_input, False

    if _looks_like_definition_question(user_input):
        return user_input, False

    try:
        response = api_client.get_dialogue(
            user_input=user_input,
            custom_prompt=QUERY_REWRITE_PROMPT,
            temperature=0.0,
            max_tokens=80,
            token=config.TOKEN,
        )

        if response and response.get("status") == "success":
            rewritten = _clean_response(response.get("response", ""))
            if rewritten:
                # decide whether the rewrite is meaningfully different using similarity
                sim = _similarity(user_input, rewritten)
                threshold = getattr(config, "QUERY_REWRITE_SIMILARITY_THRESHOLD", 0.8)
                used = sim < float(threshold)
                if not used:
                    return user_input, False
                print(f"查询重写：原始='{user_input}' -> 重写='{rewritten}' (sim={sim:.3f}, threshold={threshold}, used={used})")
                return (rewritten if used else user_input), used

        print("查询重写：LLM 未返回有效结果，使用原始查询。")
        return user_input, False

    except Exception as exc:  # pragma: no cover - defensive guard
        print(f"查询重写：发生异常，使用原始查询。错误: {exc}")
        return user_input, False
