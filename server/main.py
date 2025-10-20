"""FastAPI entry-point providing placeholder endpoints for the RAG assistant."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from threading import RLock
from typing import Dict, List
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import api_models as models
from .database import init_db

APP_TITLE = "Attack Defense Bot Backend"
APP_DESCRIPTION = "Early scaffold that exposes placeholder APIs for the front-end."

_default_origin = "http://localhost:5173"
_allowed_origins = {
    origin.strip()
    for origin in os.getenv("CORS_ALLOW_ORIGINS", _default_origin).split(",")
    if origin.strip()
}

app = FastAPI(title=APP_TITLE, description=APP_DESCRIPTION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(_allowed_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_sessions: Dict[str, models.ChatSession] = {}
_lock = RLock()


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _session_to_summary(session: models.ChatSession) -> models.ChatSessionSummary:
    last_preview = session.messages[-1].content[:60] if session.messages else None
    return models.ChatSessionSummary(
        id=session.id,
        title=session.title,
        createdAt=session.createdAt,
        updatedAt=session.updatedAt,
        lastMessagePreview=last_preview,
    )


def _seed_sample_data() -> None:
    with _lock:
        if _sessions:
            return
        created = _now_iso()
        assistant_message = models.ChatMessage(
            id=str(uuid4()),
            role="assistant",
            content="您好！这是预置的演示回答，后端尚未接入真实模型。",
            createdAt=created,
        )
        session = models.ChatSession(
            id="demo-session",
            title="演示会话",
            createdAt=created,
            updatedAt=created,
            lastMessagePreview=assistant_message.content[:60],
            messages=[assistant_message],
        )
        _sessions[session.id] = session


@app.on_event("startup")
def on_startup() -> None:
    """Initialise persistent storage and bootstrap demo data."""
    init_db()
    _seed_sample_data()


@app.get("/api/chats", response_model=List[models.ChatSessionSummary])
def list_chats() -> List[models.ChatSessionSummary]:
    with _lock:
        summaries = [_session_to_summary(session) for session in _sessions.values()]
    summaries.sort(key=lambda item: item.updatedAt, reverse=True)
    return summaries


@app.get("/api/chats/{chat_id}", response_model=models.ChatSession)
def get_chat(chat_id: str) -> models.ChatSession:
    with _lock:
        session = _sessions.get(chat_id)
        if session is None:
            raise HTTPException(status_code=404, detail="聊天会话不存在")
        return session


@app.post("/api/chats", response_model=models.ChatSessionSummary, status_code=201)
def create_chat(payload: models.CreateChatRequest) -> models.ChatSessionSummary:
    title = payload.title.strip() if payload.title else "新对话"
    now = _now_iso()
    session = models.ChatSession(
        id=str(uuid4()),
        title=title,
        createdAt=now,
        updatedAt=now,
        messages=[],
    )
    with _lock:
        _sessions[session.id] = session
    return _session_to_summary(session)


@app.post("/api/chat", response_model=models.SendMessageResult)
def send_message(payload: models.SendMessagePayload) -> models.SendMessageResult:
    user_input = payload.userInput.strip()
    if not user_input:
        raise HTTPException(status_code=400, detail="userInput 不能为空")

    with _lock:
        session: models.ChatSession
        if payload.chatId and payload.chatId in _sessions:
            session = _sessions[payload.chatId]
        else:
            now = _now_iso()
            session = models.ChatSession(
                id=payload.chatId or str(uuid4()),
                title="即时对话",
                createdAt=now,
                updatedAt=now,
                messages=[],
            )
            _sessions[session.id] = session

        now = _now_iso()
        user_message = models.ChatMessage(
            id=str(uuid4()),
            role="user",
            content=user_input,
            createdAt=now,
        )
        assistant_message = models.ChatMessage(
            id=str(uuid4()),
            role="assistant",
            content="这是一个固定的假回复。后续版本会接入真实的模型推理。",
            createdAt=_now_iso(),
        )
        session.messages.extend([user_message, assistant_message])
        session.updatedAt = assistant_message.createdAt
        session.lastMessagePreview = assistant_message.content[:60]

        summary = _session_to_summary(session)

    guard = models.GuardFeedback(safe=True)
    return models.SendMessageResult(
        chatId=session.id,
        session=summary,
        messages=session.messages,
        guard=guard,
        retrievals=[],
    )
