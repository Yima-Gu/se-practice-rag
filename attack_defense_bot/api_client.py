"""HTTP client for interacting with the DART platform."""

from typing import Any, Dict

import requests

from . import config


DEFAULT_TIMEOUT = 10  # seconds


def search_documents(query: str, db_name: str = "common_dataset", top_k: int = 3) -> Dict[str, Any]:
    """Call the vector search endpoint and return matching documents."""
    url = f"{config.BASE_URL}/databases/{db_name}/search"
    payload = {
        "token": config.TOKEN,
        "query": query,
        "top_k": top_k,
    }
    try:
        response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}


def get_dialogue(user_input: str, custom_prompt: str = "") -> Dict[str, Any]:
    """Call the dialogue endpoint to obtain a model response."""
    url = f"{config.BASE_URL}/dialogue"
    payload = {
        "token": config.TOKEN,
        "user_input": user_input,
        "custom_prompt": custom_prompt,
    }
    try:
        response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}
