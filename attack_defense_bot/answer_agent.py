"""Answer agent responsible for model reasoning with CoT prompts."""

from __future__ import annotations

import json
from typing import Iterable, Mapping

from . import api_client, config, prompt_builder


def run_thinking(
    user_input: str,
    contexts: list[str],
    conversation_history: Iterable[Mapping[str, str]] | None = None,
    temperature: float = 0.7,
    max_tokens: int = 1000,
    critique_feedback: str | None = None,
) -> dict:
    """Call the dialogue API with a chain-of-thought prompt and return the answer."""
    print("思考智能体：正在构建CoT prompt...")
    final_prompt = prompt_builder.build_cot_prompt(
        user_input,
        contexts,
        conversation_history=conversation_history,
        critique_feedback=critique_feedback,
    )

    if critique_feedback:
        print("思考智能体：根据质检反馈重新生成答案...")
    else:
        print("思考智能体：正在调用大模型生成答案...")
    response = api_client.get_dialogue(
        user_input=final_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
        token=config.TOKEN,
    )

    if response and response.get("status") == "success":
        raw_text = response.get("response", "模型没有返回回答内容。")
        thoughts: list[str] = []
        answer_text = raw_text
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, dict):
                thinking = parsed.get("thinking")
                if isinstance(thinking, list):
                    thoughts = [str(item).strip() for item in thinking if str(item).strip()]
                final_answer = parsed.get("final_answer")
                if isinstance(final_answer, str) and final_answer.strip():
                    answer_text = final_answer.strip()
        except (TypeError, json.JSONDecodeError):
            pass

        print("思考智能体：成功获取答案。")
        return {
            "status": "success",
            "answer": answer_text,
            "thoughts": thoughts,
            "raw": raw_text,
        }

    print("思考智能体：获取答案失败。")
    return {
        "status": "error",
        "answer": "抱歉，调用模型时出错。",
        "thoughts": [],
    }


def run_followup(
    followup_prompt: str,
    temperature: float = 0.3,
    max_tokens: int = 200,
) -> dict:
    """Generate a brief clarifying question to ask the user.

    This bypasses the CoT builder and sends a short system-style
    instruction as `custom_prompt` to encourage a concise follow-up question.
    """
    print("追问智能体：生成追问 prompt...")
    system_instruction = (
        "你是一名礼貌且简洁的助理。当被要求对先前回答进行追问时，" \
        "只输出一条简短、礼貌的追问（例如：'抱歉，我的回答哪里不清楚？'）。不要给出额外解释或重复之前的回答。"
    )
    response = api_client.get_dialogue(
        user_input=followup_prompt,
        custom_prompt=system_instruction,
        temperature=temperature,
        max_tokens=max_tokens,
        token=config.TOKEN,
    )

    if response and response.get("status") == "success":
        return {"status": "success", "answer": response.get("response", "")}

    return {"status": "error", "answer": ""}
