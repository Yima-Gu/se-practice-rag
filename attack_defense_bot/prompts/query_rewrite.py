"""Prompt templates for query rewriting and reformulation."""

QUERY_REWRITE_PROMPT = (
    "请将以下问题改写为适合数据库检索的关键词丰富且简洁的查询语句。"
    "保持与原问题相同的语言，不要出现疑问句或礼貌用语。"
    "仅输出改写后的查询，不要给出解释、前缀或额外符号。"
)
