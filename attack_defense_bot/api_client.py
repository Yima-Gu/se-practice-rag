"""HTTP client for interacting with the DART platform."""

from typing import Any, Dict, Iterable, List, Optional

import requests

from . import config

import os
DEFAULT_TIMEOUT = int(os.environ.get("API_CLIENT_TIMEOUT", "10"))
_CREDENTIAL_WARNING_EMITTED: Dict[str, bool] = {}


def _warn_if_missing_credentials(token: str, context: str) -> None:
    """Inform the operator when credentials look suspicious."""
    if _CREDENTIAL_WARNING_EMITTED.get(context):
        return

    warnings: List[str] = []
    if not token:
        warnings.append(f"未配置 {context} token，接口将直接返回 401/403。")
    elif token == "token_common" and context == "database":
        warnings.append("当前使用共享数据库 token_common，仅支持 common_dataset 的只读访问。")
    if config.BASE_URL.endswith("default-api-url.com/api"):
        warnings.append("BASE_URL 仍为默认值，请在 config.py 或环境变量中进行配置。")
    if warnings:
        print("; ".join(warnings))
        _CREDENTIAL_WARNING_EMITTED[context] = True


def _handle_http_error(exc: requests.HTTPError) -> Dict[str, Any]:
    status = exc.response.status_code if exc.response is not None else "unknown"
    detail = exc.response.text.strip() if exc.response is not None else ""
    print(f"网络请求错误({status}): {detail or exc}")
    return {}


def _effective_token(token: Optional[str], fallback: str) -> str:
    return token or fallback


def search_documents(
    query: str,
    db_name: Optional[str] = None,
    top_k: int = 3,
    metric_type: Optional[str] = None,
    score_threshold: Optional[float] = None,
    expr: Optional[str] = None,
    token: Optional[str] = None,
) -> Dict[str, Any]:
    """Call the vector search endpoint and return matching documents."""
    effective_token = _effective_token(token, config.DB_TOKEN)
    _warn_if_missing_credentials(effective_token, "database")
    target_db = db_name or config.DB_NAME
    url = f"{config.BASE_URL}/databases/{target_db}/search"
    payload = {
        "token": effective_token,
        "query": query,
        "top_k": top_k,
    }
    if metric_type is not None:
        payload["metric_type"] = metric_type
    if score_threshold is not None:
        payload["score_threshold"] = score_threshold
    if expr is not None:
        payload["expr"] = expr
    try:
        response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        return _handle_http_error(exc)
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}


def get_dialogue(
    user_input: str,
    custom_prompt: str = "",
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    token: Optional[str] = None,
) -> Dict[str, Any]:
    """Call the dialogue endpoint to obtain a model response."""
    effective_token = _effective_token(token, config.TOKEN)
    _warn_if_missing_credentials(effective_token, "api")
    url = f"{config.BASE_URL}/dialogue"
    payload = {
        "token": effective_token,
        "user_input": user_input,
        "custom_prompt": custom_prompt,
    }
    if temperature is not None:
        payload["temperature"] = temperature
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens
    try:
        response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        return _handle_http_error(exc)
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}


def create_database(database_name: str, metric_type: Optional[str] = None, token: Optional[str] = None) -> Dict[str, Any]:
    """Wrap POST /api/databases for creating a personal database."""
    effective_token = _effective_token(token, config.TOKEN)
    _warn_if_missing_credentials(effective_token, "database")
    url = f"{config.BASE_URL}/databases"
    payload: Dict[str, Any] = {
        "database_name": database_name,
        "token": effective_token,
    }
    if metric_type is not None:
        payload["metric_type"] = metric_type
    try:
        response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        return _handle_http_error(exc)
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}


def list_databases(token: Optional[str] = None) -> Dict[str, Any]:
    """Wrap GET /api/databases to list databases tied to the token."""
    effective_token = _effective_token(token, config.TOKEN)
    _warn_if_missing_credentials(effective_token, "database")
    url = f"{config.BASE_URL}/databases"
    params = {"token": effective_token}
    try:
        response = requests.get(url, params=params, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        return _handle_http_error(exc)
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}


def upload_files(
    files: Iterable[Dict[str, Any]],
    db_name: Optional[str] = None,
    token: Optional[str] = None,
) -> Dict[str, Any]:
    """Wrap POST /api/databases/:database_name/files for bulk uploads."""
    effective_token = _effective_token(token, config.DB_TOKEN)
    _warn_if_missing_credentials(effective_token, "database")
    target_db = db_name or config.DB_NAME
    url = f"{config.BASE_URL}/databases/{target_db}/files"
    payload = {
        "token": effective_token,
        "files": list(files),
    }
    try:
        response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        return _handle_http_error(exc)
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}


def list_files(
    db_name: Optional[str] = None,
    offset: Optional[int] = None,
    limit: Optional[int] = None,
    token: Optional[str] = None,
) -> Dict[str, Any]:
    """Wrap GET /api/databases/:database_name/files to enumerate stored files."""
    effective_token = _effective_token(token, config.DB_TOKEN)
    _warn_if_missing_credentials(effective_token, "database")
    target_db = db_name or config.DB_NAME
    url = f"{config.BASE_URL}/databases/{target_db}/files"
    params: Dict[str, Any] = {"token": effective_token}
    if offset is not None:
        params["offset"] = offset
    if limit is not None:
        params["limit"] = limit
    try:
        response = requests.get(url, params=params, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        return _handle_http_error(exc)
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}


def delete_file(file_id: str, db_name: Optional[str] = None, token: Optional[str] = None) -> Dict[str, Any]:
    """Wrap DELETE /api/databases/:database_name/files/:file_id."""
    effective_token = _effective_token(token, config.DB_TOKEN)
    _warn_if_missing_credentials(effective_token, "database")
    target_db = db_name or config.DB_NAME
    url = f"{config.BASE_URL}/databases/{target_db}/files/{file_id}"
    params = {"token": effective_token}
    try:
        response = requests.delete(url, params=params, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        return _handle_http_error(exc)
    except requests.RequestException as exc:
        print(f"网络请求错误: {exc}")
        return {}
