"""Prompt templates for orchestrated agents."""

from __future__ import annotations

from typing import Iterable, Mapping


def _format_history(history: Iterable[Mapping[str, str]] | None, max_turns: int = 6) -> str:
    if not history:
        return ""

    tail = list(history)[-max_turns:]
    formatted_lines: list[str] = []
    for item in tail:
        role = item.get("role", "user").strip()
        content = item.get("content", "").strip()
        if not content:
            continue
        label = "用户" if role == "user" else ("AI" if role == "assistant" else "系统")
        formatted_lines.append(f"- {label}: {content}")
    if not formatted_lines:
        return ""
    return "\n".join(formatted_lines)


def build_cot_prompt(
    user_input: str,
    contexts: list[str],
    conversation_history: Iterable[Mapping[str, str]] | None = None,
    critique_feedback: str | None = None,
) -> str:
    """Construct a chain-of-thought style prompt for the answer agent."""

    history_block = _format_history(conversation_history)
    context_block = "\n---\n".join(contexts) if contexts else "(当前没有检索到参考资料，可结合既有知识回答)"

    prompt = f"""
你是一名专业的网络安全助教，请综合对话上下文和检索资料回答用户的新问题。

=== 对话历史 (供参考) ===
{history_block or "(无历史对话)"}

=== 用户最新问题 ===
{user_input}

=== 检索参考资料 ===
{context_block}

请先进行逐步思考，再给出最终答案，并严格输出以下 JSON 结构：
{{
  "thinking": ["步骤1", "步骤2", ...],
  "final_answer": "请用简洁中文描述最终结论"
}}

要求：
1. "thinking" 数组中每个元素只描述一个清晰思考步骤。
2. "final_answer" 需要结合本次对话语境与参考资料，避免重复历史回答，并明确引用到的关键信息。
3. 若资料不足，请在 "final_answer" 中说明原因。
""".strip()

    if critique_feedback:
        prompt = (
            f"{prompt}\n\n---\n质检反馈：{critique_feedback}\n"
            "请综合反馈重新输出符合上述 JSON 结构的结果。"
        )

    return prompt
