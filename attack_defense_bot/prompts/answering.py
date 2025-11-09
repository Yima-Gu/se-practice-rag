"""Prompt templates for answer generation workflows."""

from __future__ import annotations

from typing import Iterable, Mapping, Sequence


def _format_history(
    history: Iterable[Mapping[str, str]] | None,
    max_turns: int = 6,
) -> str:
    if not history:
        return ""

    recent = list(history)[-max_turns:]
    formatted: list[str] = []
    for item in recent:
        role = item.get("role", "user").strip()
        content = item.get("content", "").strip()
        if not content:
            continue
        label = "用户" if role == "user" else ("AI" if role == "assistant" else "系统")
        formatted.append(f"- {label}: {content}")
    return "\n".join(formatted)


COT_WITH_CONTEXT_TEMPLATE = (
        """
你是一名专业的网络安全助教，请综合对话上下文和检索资料回答用户的新问题。

=== 对话历史 (供参考，可忽略占位符) ===
{history_block}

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
1. "thinking" 数组使用 2-5 个精炼步骤，每步只讨论一个要点。
2. "final_answer" 必须结合当前问题与参考资料，且在首次提及每条证据时引用原始标记（如存在则使用 `[security_expert_corpus]`、`[public_corpus]` 等）。
3. 若资料不足或无法回答，请在 "final_answer" 中明确说明原因，并给出合规建议。
4. 禁止输出除上述 JSON 外的任何文本，且不要重复历史回答的原文。
""".strip()
)

FOLLOWUP_SYSTEM_PROMPT = (
    "你是一名礼貌且简洁的助理。当被要求对先前回答进行追问时，"
    "只输出一条简短、礼貌的追问（例如：'抱歉，我的回答哪里不清楚？'）。不要给出额外解释或重复之前的回答。"
)


def build_cot_prompt(
    user_input: str,
    contexts: Sequence[str],
    conversation_history: Iterable[Mapping[str, str]] | None = None,
    critique_feedback: str | None = None,
) -> str:
    """Construct a chain-of-thought style prompt for the answer agent."""

    history_block = _format_history(conversation_history) or "(无历史对话)"
    context_block = "\n---\n".join(contexts) if contexts else "(当前没有检索到参考资料，可结合既有知识回答)"

    prompt = COT_WITH_CONTEXT_TEMPLATE.format(
        history_block=history_block,
        user_input=user_input,
        context_block=context_block,
    )

    if critique_feedback:
        prompt = (
            f"{prompt}\n\n---\n质检反馈：{critique_feedback}\n"
            "请综合反馈重新输出符合上述 JSON 结构的结果。"
        )

    return prompt
