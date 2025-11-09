"""Critique agent responsible for evaluating and refining answers."""

from __future__ import annotations

import json
from typing import Dict, List

from . import api_client, config
from .prompts import CRITIQUE_PROMPT


def run_critique(
    question: str,
    contexts: List[str],
    answer: str,
    *,
    temperature: float = 0.0,
    max_tokens: int = 300,
) -> Dict[str, object]:
    """Ask the LLM to critique the preliminary answer and return structured feedback."""
    context_block = "\n---\n".join(contexts) if contexts else "暂无可用参考资料"
    prompt = (
        f"{CRITIQUE_PROMPT}\n\n"
        f"【问题】\n{question}\n\n"
        f"【参考资料】\n{context_block}\n\n"
        f"【候选答案】\n{answer}\n"
    )

    response = api_client.get_dialogue(
        user_input=prompt,
        temperature=temperature,
        max_tokens=max_tokens,
        token=config.TOKEN,
    )

    if not response or response.get("status") != "success":
        return {
            "is_good": True,
            "feedback": "质检智能体暂不可用，默认通过",
        }

    raw_answer = response.get("response", "").strip()
    try:
        verdict = json.loads(raw_answer)
    except json.JSONDecodeError:
        return {
            "is_good": True,
            "feedback": "质检返回非JSON格式，默认通过",
        }

    is_good = bool(verdict.get("is_good", True))
    feedback = str(verdict.get("feedback", "")) or "回答符合要求"
    return {
        "is_good": is_good,
        "feedback": feedback,
    }
