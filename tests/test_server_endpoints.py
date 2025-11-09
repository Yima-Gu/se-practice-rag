from __future__ import annotations

from typing import Generator

import pytest
from fastapi.testclient import TestClient

import server.main as main_module


@pytest.fixture(autouse=True)
def reset_sessions() -> Generator[None, None, None]:
    """Ensure in-memory sessions are isolated between tests."""
    main_module._sessions.clear()
    yield
    main_module._sessions.clear()


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """Provide a TestClient with the workflow call stubbed out."""

    def fake_workflow(**_: object) -> dict[str, object]:
        return {
            "status": "success",
            "answer": "这是一个测试回答",
            "retrievals": ["测试上下文 1"],
            "thoughts": ["首先分析测试需求", "然后给出答案"],
            "guard": {
                "is_safe": True,
                "risk_level": 0,
                "message": None,
            },
        }

    monkeypatch.setattr(main_module, "run_agent_workflow", fake_workflow)

    with TestClient(main_module.app) as test_client:
        yield test_client


def test_create_chat(client: TestClient) -> None:
    response = client.post("/api/chats", json={"title": "测试会话"})
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "测试会话"
    assert "id" in data


def test_send_message_flow(client: TestClient) -> None:
    create_response = client.post("/api/chats", json={"title": "消息测试"})
    chat_id = create_response.json()["id"]

    payload = {
        "chatId": chat_id,
        "userInput": "你好，测试机器人",
        "topK": 2,
        "temperature": 0.5,
        "maxTokens": 128,
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["chatId"] == chat_id
    assert len(data["messages"]) >= 2  # 用户消息 + 助手消息
    assistant_messages = [msg for msg in data["messages"] if msg["role"] == "assistant"]
    assert assistant_messages, "应该包含助手回复"
    assert assistant_messages[0]["thinking"] == ["首先分析测试需求", "然后给出答案"]
    assert assistant_messages[0]["contexts"], "助手消息应包含检索上下文"

    summary_list = client.get("/api/chats").json()
    assert any(item["id"] == chat_id for item in summary_list)