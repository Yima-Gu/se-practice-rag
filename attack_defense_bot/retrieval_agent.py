"""Retrieval agent responsible for sourcing contextual knowledge."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from . import api_client, config, data_processor


def _database_sources(top_k: int) -> List[Dict[str, Optional[str]]]:
    sources: List[Dict[str, Optional[str]]] = []

    if config.DB_NAME:
        sources.append(
            {
                "name": config.DB_NAME,
                "token": config.DB_TOKEN,
                "metric": config.DB_METRIC_TYPE,
                "label": config.DB_LABEL,
                "top_k": top_k,
            }
        )

    fallback_name = config.FALLBACK_DB_NAME
    if fallback_name and fallback_name != config.DB_NAME:
        sources.append(
            {
                "name": fallback_name,
                "token": config.FALLBACK_DB_TOKEN or config.DB_TOKEN,
                "metric": config.FALLBACK_DB_METRIC_TYPE or config.DB_METRIC_TYPE,
                "label": config.FALLBACK_DB_LABEL or fallback_name,
                "top_k": top_k,
            }
        )

    return sources


def _annotate_contexts(contexts: Iterable[str], label: Optional[str]) -> List[str]:
    if not label:
        return [ctx for ctx in contexts if ctx]

    prefix = f"[{label}] "
    annotated: List[str] = []
    for ctx in contexts:
        if not ctx:
            continue
        annotated.append(f"{prefix}{ctx}")
    return annotated


def run_retrieval(query: str, top_k: int = 3) -> list[str]:
    """Fetch and process context documents for downstream reasoning."""
    print(f"检索智能体：正在为查询 '{query}' 检索文档...")

    aggregated: List[str] = []
    seen_keys: set[Tuple[str, str]] = set()

    for source in _database_sources(top_k):
        db_name = source["name"]
        if not db_name:
            continue

        print(f"检索智能体：查询数据库 '{db_name}'...")
        search_results = api_client.search_documents(
            query=query,
            db_name=db_name,
            top_k=source["top_k"],
            metric_type=source.get("metric"),
            token=source.get("token"),
        )

        if not search_results or "files" not in search_results:
            print(f"检索智能体：数据库 '{db_name}' 未返回结果。")
            continue

        contexts = data_processor.extract_context(search_results, query)
        annotated_contexts = _annotate_contexts(contexts, source.get("label"))

        for ctx in annotated_contexts:
            stripped = ctx.strip()
            if not stripped:
                continue
            key = (db_name, stripped)
            if key in seen_keys:
                continue
            aggregated.append(ctx)
            seen_keys.add(key)
            if len(aggregated) >= top_k:
                break

        if len(aggregated) >= top_k:
            break

    if not aggregated:
        print("检索智能体：未找到相关文档。")
    else:
        print(f"检索智能体：已提取 {len(aggregated)} 条相关上下文。")
    return aggregated
