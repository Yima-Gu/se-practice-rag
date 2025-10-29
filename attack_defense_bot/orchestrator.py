"""Coordinator orchestrating security, retrieval, and reasoning agents."""

from typing import Dict, List, Tuple

from . import answer_agent, critique_agent, retrieval_agent, security_agent


def _run_reasoning_with_critique(
    question: str,
    contexts: List[str],
    temperature: float,
    max_tokens: int,
) -> Tuple[dict, dict]:
    """Run the answer agent and optionally refine the result via critique feedback."""
    initial_result = answer_agent.run_thinking(
        user_input=question,
        contexts=contexts,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    critique_summary: Dict[str, object] = {
        "is_good": initial_result.get("status") == "success",
        "feedback": "质检默认通过",
        "was_revised": False,
    }

    if initial_result.get("status") != "success":
        return initial_result, critique_summary

    critique_result = critique_agent.run_critique(
        question=question,
        contexts=contexts,
        answer=initial_result.get("answer", ""),
    )
    critique_summary.update(critique_result)

    if not bool(critique_result.get("is_good", True)):
        feedback = str(critique_result.get("feedback", "请修订答案")) or "请修订答案"
        revised_result = answer_agent.run_thinking(
            user_input=question,
            contexts=contexts,
            temperature=temperature,
            max_tokens=max_tokens,
            critique_feedback=feedback,
        )
        if revised_result.get("status") == "success":
            critique_summary["was_revised"] = True
            return revised_result, critique_summary

        critique_summary["revision_failed"] = True

    return initial_result, critique_summary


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
            "critique": None,
        }

    if risk_level == 1:
        if user_input and not sanitized_input.strip():
            return {
                "status": "guard_warning",
                "answer": security_result["message"],
                "retrievals": [],
                "guard": security_result,
                "critique": None,
            }

        retrieved_contexts = retrieval_agent.run_retrieval(sanitized_input, top_k)
        thinking_result, critique_summary = _run_reasoning_with_critique(
            sanitized_input,
            retrieved_contexts,
            temperature,
            max_tokens,
        )

        if thinking_result.get("status") == "success":
            answer_text = (
                "⚠️ 检测到可疑内容，以下回答仅针对安全部分：\n"
                f"{thinking_result['answer']}"
            )
            final_status = "guard_warning"
        else:
            answer_text = thinking_result.get("answer", "")
            final_status = thinking_result.get("status", "error")

        return {
            "status": final_status,
            "answer": answer_text,
            "retrievals": retrieved_contexts,
            "guard": security_result,
            "critique": critique_summary,
        }

    retrieved_contexts = retrieval_agent.run_retrieval(sanitized_input, top_k)

    thinking_result, critique_summary = _run_reasoning_with_critique(
        sanitized_input,
        retrieved_contexts,
        temperature,
        max_tokens,
    )

    return {
        "status": thinking_result["status"],
        "answer": thinking_result["answer"],
        "retrievals": retrieved_contexts,
        "guard": security_result,
        "critique": critique_summary,
    }
