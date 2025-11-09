"""Central registry for prompt templates used by attack_defense_bot."""

from .answering import COT_WITH_CONTEXT_TEMPLATE, FOLLOWUP_SYSTEM_PROMPT, build_cot_prompt
from .critique import CRITIQUE_PROMPT
from .query_rewrite import QUERY_REWRITE_PROMPT
from .security import LLM_SAFETY_PROMPT
from .intent import INTENT_PROMPT

__all__ = [
    "COT_WITH_CONTEXT_TEMPLATE",
    "FOLLOWUP_SYSTEM_PROMPT",
    "build_cot_prompt",
    "CRITIQUE_PROMPT",
    "QUERY_REWRITE_PROMPT",
    "LLM_SAFETY_PROMPT",
    "INTENT_PROMPT",
]
