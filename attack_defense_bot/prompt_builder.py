"""Prompt assembly utilities."""


from typing import List


SYSTEM_PROMPT_HEADER = "已知信息如下:"  # Derived from PPT guidance for context framing


def build_prompt(user_input: str, contexts: List[str]) -> str:
    """Combine context snippets with the user question for the final LLM prompt."""
    if not contexts:
        return user_input

    context_str = "\n---\n".join(contexts)
    prompt = f"""
{SYSTEM_PROMPT_HEADER}
---
{context_str}
---
请根据上述已知信息回答以下问题: {user_input}
""".strip()

    return prompt
