"""Coordinator orchestrating security, retrieval, and reasoning agents."""

from typing import Dict, Iterable, List, Mapping, Tuple
import re

from . import answer_agent, critique_agent, retrieval_agent, security_agent, query_rewriter, config


# Markers used to detect model default "can't answer with current data" responses.
# Extracted to module-level to avoid duplication and make updates consistent.
_CANNOT_ANSWER_MARKERS = [
    "根据现有资料，我无法回答",
    "根据现有资料，我无法回答这个问题",
    "我无法回答",
]


def _is_sql(text: str) -> bool:
    """Heuristic check whether the given text looks like an SQL statement.

    This is intentionally lightweight: it checks for common SQL command
    prefixes and some typical SQL tokens. Good enough to distinguish
    short keyword rewrites from actual SQL input in practice.
    """
    if not text:
        return False
    s = str(text).strip()
    # check for SQL statement starting keywords
    if re.match(r"^(select|insert|update|delete|with|create|alter|drop|use)\b", s, re.I):
        return True
    # presence of FROM and WHERE together is a strong signal
    if re.search(r"\bfrom\b", s, re.I) and re.search(r"\bwhere\b", s, re.I):
        return True
    # semicolon + SELECT or common SQL punctuation
    if ";" in s and re.search(r"\bselect\b", s, re.I):
        return True
    return False


def _same_language_type(a: str, b: str) -> bool:
    """Return True if both inputs appear to be SQL or both non-SQL."""
    return _is_sql(a) == _is_sql(b)


def _run_reasoning_with_critique(
    question: str,
    contexts: List[str],
    temperature: float,
    max_tokens: int,
    conversation_history: Iterable[Mapping[str, str]] | None = None,
) -> Tuple[dict, dict]:
    """Run the answer agent and optionally refine the result via critique feedback."""
    initial_result = answer_agent.run_thinking(
        user_input=question,
        contexts=contexts,
        conversation_history=conversation_history,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    critique_summary: Dict[str, object] = {
        "is_good": None,
        "feedback": "质检尚未执行",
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
        feedback = str(critique_result.get("feedback", "")) or "请修订答案"
        revised_result = answer_agent.run_thinking(
            user_input=question,
            contexts=contexts,
            conversation_history=conversation_history,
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
    conversation_history: Iterable[Mapping[str, str]] | None = None,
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
        # rewrite the sanitized input into a retrieval-friendly query
        rewritten_query, rewrite_used = query_rewriter.rewrite_query(sanitized_input)
        retrieved_contexts = retrieval_agent.run_retrieval(rewritten_query, top_k)

        thinking_result, critique_summary = _run_reasoning_with_critique(
            sanitized_input,
            retrieved_contexts,
            temperature,
            max_tokens,
            conversation_history,
        )

        if thinking_result.get("status") == "success":
            base_answer = thinking_result['answer']
            final_status = "guard_warning"
            answer_text = f"⚠️ 检测到可疑内容，以下回答仅针对安全部分：\n{base_answer}"
        else:
            base_answer = thinking_result.get("answer", "")
            final_status = thinking_result.get("status", "error")
            answer_text = base_answer

        # 如果启用了重写且检索结果与重写存在足够关联，则使用约定格式输出；
        # 但如果模型的最终回答是类似“根据现有资料，我无法回答”的缺省回复，
        # 则不要显示建议语段（避免把模型的猜测当作用户意图）。
        if rewrite_used and retrieved_contexts:
            # 如果模型明确表示无法回答或模型没有产生可靠答案，则跳过建议
            # 仅当模型返回成功状态且答案长度达到最低阈值，且上下文相似度达到阈值时，才提示重写建议。
            min_ans_len = getattr(
                config, "QUERY_REWRITE_SUGGESTION_MIN_ANSWER_LENGTH", 20
            )
            is_successful_answer = thinking_result.get("status") == "success"
            if (
                is_successful_answer
                and len(base_answer.strip()) >= int(min_ans_len)
                and not any(m in base_answer for m in _CANNOT_ANSWER_MARKERS)
                and _same_language_type(sanitized_input, rewritten_query)
            ):
                context_sim = query_rewriter.context_similarity(rewritten_query, retrieved_contexts)
                min_thr = getattr(config, "QUERY_REWRITE_SUGGESTION_MIN_CONTEXT_SIMILARITY", 0.15)
                if context_sim >= float(min_thr):
                    wrapped = f'您是不是想问“{rewritten_query}”？{base_answer}'
                    answer_text = wrapped

        return {
            "status": final_status,
            "answer": answer_text,
            "thoughts": thinking_result.get("thoughts", []),
            "retrievals": retrieved_contexts,
            "guard": security_result,
            "critique": critique_summary,
        }

    # rewrite the sanitized input into a retrieval-friendly query
    rewritten_query, rewrite_used = query_rewriter.rewrite_query(sanitized_input)
    retrieved_contexts = retrieval_agent.run_retrieval(rewritten_query, top_k)

    thinking_result, critique_summary = _run_reasoning_with_critique(
        sanitized_input,
        retrieved_contexts,
        temperature,
        max_tokens,
        conversation_history,
    )

    # 统一包装答案，若使用了重写则展示建议性问题
    base_answer = thinking_result.get("answer", "")
    final_status = thinking_result.get("status", "error")
    answer_text = base_answer
    if rewrite_used and retrieved_contexts:
        # 同样的约束：必须是成功的回答且答案长度满足最小阈值，才展示建议
        min_ans_len = getattr(config, "QUERY_REWRITE_SUGGESTION_MIN_ANSWER_LENGTH", 20)
        is_successful_answer = thinking_result.get("status") == "success"
        if (
            is_successful_answer
            and len(base_answer.strip()) >= int(min_ans_len)
            and not any(m in base_answer for m in _CANNOT_ANSWER_MARKERS)
            and _same_language_type(sanitized_input, rewritten_query)
        ):
            context_sim = query_rewriter.context_similarity(rewritten_query, retrieved_contexts)
            min_thr = getattr(config, "QUERY_REWRITE_SUGGESTION_MIN_CONTEXT_SIMILARITY", 0.15)
            if context_sim >= float(min_thr):
                answer_text = f'您是不是想问“{rewritten_query}”？{base_answer}'

    return {
        "status": final_status,
        "answer": answer_text,
        "thoughts": thinking_result.get("thoughts", []),
        "retrievals": retrieved_contexts,
        "guard": security_result,
        "critique": critique_summary,
    }
