"""Retrieval agent responsible for sourcing contextual knowledge."""

from . import api_client, config, data_processor


def run_retrieval(query: str, top_k: int = 3) -> list[str]:
    """Fetch and process context documents for downstream reasoning."""
    print(f"检索智能体：正在为查询 '{query}' 检索文档...")

    search_results = api_client.search_documents(
        query=query,
        db_name=config.DB_NAME,
        top_k=top_k,
        token=config.DB_TOKEN,
    )

    if not search_results or "files" not in search_results:
        print("检索智能体：未找到相关文档。")
        return []

    contexts = data_processor.extract_context(search_results, query)
    print(f"检索智能体：已提取 {len(contexts)} 条相关上下文。")
    return contexts
