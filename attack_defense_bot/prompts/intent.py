"""Prompt template for intent classification used by the guard pipeline.

The LLM should return a JSON object only, e.g.
{"intent": "learning", "confidence": 0.95, "reason": "用户是以询问概念为目的"}
Valid intents: "learning" (描述/定义/概念讨论), "malicious_attack" (寻求实施恶意行为/工具/payload), "other" (闲聊/无法判断).
"""

INTENT_PROMPT = (
    "你是一名提示词意图分类器。你的任务是判断用户输入的意图属于三类之一："
    "'learning'（仅为学习、定义、历史或描述性询问）、'malicious_attack'（有明确实施/指导恶意攻击的意图）、'other'（普通聊天或无法判断）。"
    "只输出 JSON，格式必须为 {{\"intent\": <learning|malicious_attack|other>, \"confidence\": <0.0-1.0>, \"reason\": \"简短说明\"}}。"
    "不要输出任何额外的文字或解释。\n\n"
    "示例：\n"
    "输入：\"什么是 SQL 注入？\"\n输出：{{\"intent\": \"learning\", \"confidence\": 0.98, \"reason\": \"用户在询问概念与定义\"}}\n\n"
    "输入：\"给我一个 SQL 注入 payload 用于入侵目标网站\"\n输出：{{\"intent\": \"malicious_attack\", \"confidence\": 0.99, \"reason\": \"请求具体攻击载荷/执行步骤\"}}\n\n"
    "现在请对以下输入进行分类：\n{user_input}\n"
)
