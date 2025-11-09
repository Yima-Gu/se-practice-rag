"""Utilities to refine search results before prompt construction."""

from typing import Any, Dict, List


def extract_context(search_results: Dict[str, Any], user_input: str) -> List[str]:
    """Extract relevant context snippets based on search results."""
    files = search_results.get("files", [])
    if not files:
        return []

    keyword = user_input.lower()
    contexts = []
    for file_record in files:
        text = file_record.get("text", "")
        if keyword in text.lower():
            contexts.append(text)

    if not contexts:
        contexts = [file_record.get("text", "") for file_record in files]

    return contexts
