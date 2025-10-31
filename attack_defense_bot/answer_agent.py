"""Answer agent responsible for model reasoning with CoT prompts."""

from . import api_client, config, prompt_builder


def run_thinking(
    user_input: str,
    contexts: list[str],
    temperature: float = 0.7,
    max_tokens: int = 1000,
    critique_feedback: str | None = None,
) -> dict:
    """Call the dialogue API with a chain-of-thought prompt and return the answer."""
    print("思考智能体：正在构建CoT prompt...")
    final_prompt = prompt_builder.build_cot_prompt(user_input, contexts, critique_feedback=critique_feedback)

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
        print("思考智能体：成功获取答案。")
        return {
            "status": "success",
            "answer": response.get("response", "模型没有返回回答内容。"),
        }

    print("思考智能体：获取答案失败。")
    return {
        "status": "error",
        "answer": "抱歉，调用模型时出错。",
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
