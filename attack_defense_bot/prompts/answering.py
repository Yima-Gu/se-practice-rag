"""Prompt templates for answer generation workflows."""

from __future__ import annotations

from typing import Sequence


COT_WITH_CONTEXT_TEMPLATE = (
    """
你是一名专业的网络安全助教。请严格遵循以下步骤来回答用户的问题：

1. **分析问题**: 仔细阅读用户的问题：“{user_input}”。
2. **关联资料**: 详细分析下面提供的“参考资料”，找出与问题直接相关的关键信息。
3. **构建逻辑**: 基于这些关键信息，构建一个清晰、分步骤的回答逻辑。
4. **生成答案**: 最后，根据你的逻辑和参考资料，生成一个准确、完整的答案。如果参考资料无法回答问题，请明确指出“根据现有资料，我无法回答这个问题”。

---
**参考资料:**
{context_block}
---

**用户问题:**
{user_input}

请开始你的回答：
""".strip()
)

FOLLOWUP_SYSTEM_PROMPT = (
    "你是一名礼貌且简洁的助理。当被要求对先前回答进行追问时，"
    "只输出一条简短、礼貌的追问（例如：'抱歉，我的回答哪里不清楚？'）。不要给出额外解释或重复之前的回答。"
)


def build_cot_prompt(
    user_input: str,
    contexts: Sequence[str],
    critique_feedback: str | None = None,
) -> str:
    """Construct a chain-of-thought style prompt for the answer agent."""
    if contexts:
        context_block = "\n---\n".join(contexts)
        prompt = COT_WITH_CONTEXT_TEMPLATE.format(
            user_input=user_input,
            context_block=context_block,
        )
    else:
        prompt = user_input.strip()

    if critique_feedback:
        prompt = (
            f"{prompt}\n\n---\n质检反馈：{critique_feedback}\n"
            "请结合上述反馈修订你的最终回答，直接输出修订后的答案。"
        )

    return prompt
