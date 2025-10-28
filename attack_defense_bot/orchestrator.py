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
    if not security_result["is_safe"]:
        return {
            "status": "guard_blocked",
            "answer": security_result["message"],
            "retrievals": [],
            "guard": security_result,
        }

    retrieved_contexts = retrieval_agent.run_retrieval(user_input, top_k)

    thinking_result = answer_agent.run_thinking(
        user_input=user_input,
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
