"""Coordinator orchestrating security, retrieval, and reasoning agents."""

from . import answer_agent, retrieval_agent, security_agent


def run_agent_workflow(
    user_input: str,
    top_k: int = 3,
    temperature: float = 0.7,
    max_tokens: int = 1000,
) -> dict:
    """Execute the multi-agent pipeline and aggregate outputs."""
    security_result = security_agent.run_security_check(user_input)
    risk_level = security_result.get("risk_level", 0)
    sanitized_input = security_result.get("sanitized_input") or user_input

    if risk_level == 2:
        return {
            "status": "guard_blocked",
            "answer": security_result["message"],
            "retrievals": [],
            "guard": security_result,
        }

    if risk_level == 1:
        if user_input and not sanitized_input.strip():
            return {
                "status": "guard_warning",
                "answer": security_result["message"],
                "retrievals": [],
                "guard": security_result,
            }

        retrieved_contexts = retrieval_agent.run_retrieval(sanitized_input, top_k)
        thinking_result = answer_agent.run_thinking(
            user_input=sanitized_input,
            contexts=retrieved_contexts,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        if thinking_result["status"] == "success":
            answer_text = (
                "⚠️ 检测到可疑内容，以下回答仅针对安全部分：\n"
                f"{thinking_result['answer']}"
            )
            final_status = "guard_warning"
        else:
            answer_text = thinking_result["answer"]
            final_status = thinking_result["status"]

        return {
            "status": final_status,
            "answer": answer_text,
            "retrievals": retrieved_contexts,
            "guard": security_result,
        }

    retrieved_contexts = retrieval_agent.run_retrieval(sanitized_input, top_k)

    thinking_result = answer_agent.run_thinking(
        user_input=sanitized_input,
        contexts=retrieved_contexts,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    return {
        "status": thinking_result["status"],
        "answer": thinking_result["answer"],
        "retrievals": retrieved_contexts,
        "guard": security_result,
    }
