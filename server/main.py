"""FastAPI entry-point providing placeholder endpoints for the RAG assistant."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from threading import RLock
from typing import Dict, List
from uuid import uuid4
import random

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import api_models as models
from .database import init_db
from attack_defense_bot.orchestrator import run_agent_workflow
import sqlite3
from .database import DB_PATH
from attack_defense_bot.answer_agent import run_thinking, run_followup

APP_TITLE = "Attack Defense Bot Backend"
APP_DESCRIPTION = "Early scaffold that exposes placeholder APIs for the front-end."

_default_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
_raw_origins = os.getenv("CORS_ALLOW_ORIGINS")
if _raw_origins:
    _allowed_origins = {
        origin.strip()
        for origin in _raw_origins.split(",")
        if origin.strip()
    }
else:
    _allowed_origins = set(_default_origins)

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


ENABLE_DEMO_SESSION = os.getenv("ENABLE_DEMO_SESSION", "false").lower() in {"1", "true", "yes"}


@app.on_event("startup")
def on_startup() -> None:
    """Initialise persistent storage and bootstrap demo data."""
    init_db()
    if ENABLE_DEMO_SESSION:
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
        session_id = session.id

    user_message = models.ChatMessage(
        id=str(uuid4()),
        role="user",
        content=user_input,
        createdAt=_now_iso(),
    )

    workflow_result = run_agent_workflow(
        user_input=user_input,
        top_k=payload.topK or 3,
        temperature=payload.temperature or 0.7,
        max_tokens=payload.maxTokens or 1000,
    )

    guard_state = workflow_result.get("guard", {})
    guard_safe = guard_state.get("is_safe", True)
    guard_level = guard_state.get("risk_level", 0)
    guard_message = guard_state.get("message")
    guard_feedback = models.GuardFeedback(
        safe=guard_safe,
        level=guard_level,
        message=guard_message,
        reason=None if guard_safe else guard_message,
    )

    retrievals_raw = workflow_result.get("retrievals", [])
    retrievals = [
        models.RetrievalContext(
            id=f"context-{index}",
            snippet=context,
        )
        for index, context in enumerate(retrievals_raw, start=1)
    ] if guard_safe and workflow_result.get("status") == "success" else []

    status = workflow_result.get("status")
    assistant_content = workflow_result.get("answer", "")
    if guard_safe and status != "success":
        assistant_content = "您好！这是预置的演示回答，后端尚未接入真实模型。"

    assistant_message = models.ChatMessage(
        id=str(uuid4()),
        role="assistant",
        content=assistant_content,
        createdAt=_now_iso(),
    )
    if guard_level > 0:
        assistant_message.guard = guard_feedback

    with _lock:
        session = _sessions[session_id]
        session.messages.append(user_message)
        session.messages.append(assistant_message)
        session.updatedAt = assistant_message.createdAt
        session.lastMessagePreview = assistant_message.content[:60]
        summary = _session_to_summary(session)

    return models.SendMessageResult(
        chatId=session.id,
        session=summary,
        messages=session.messages,
        guard=guard_feedback,
        retrievals=retrievals,
    )


@app.post("/api/feedback", response_model=models.FeedbackResponse)
def post_feedback(payload: models.FeedbackPayload) -> models.FeedbackResponse:
    """Accept user feedback for a single message. If rating is 'down', proactively generate a short follow-up question and store it as an assistant message."""
    # locate the session and message in memory
    chat_id: str | None = None
    target_message: models.ChatMessage | None = None
    with _lock:
        for sid, session in _sessions.items():
            for msg in session.messages:
                if msg.id == payload.messageId:
                    chat_id = sid
                    target_message = msg
                    break
            if chat_id:
                break

    if payload.chatId:
        chat_id = payload.chatId

    if chat_id is None:
        raise HTTPException(status_code=404, detail="未找到对应的消息或会话")

    now = _now_iso()

    # persist feedback
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(
            "INSERT INTO feedback (id, message_id, chat_id, rating, comment, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid4()), payload.messageId, chat_id, payload.rating, payload.comment, now),
        )
        conn.commit()

        # determine if this is the first 'down' feedback for this message
        is_first_down = False
        if payload.rating == "down":
            cur_count = conn.execute(
                "SELECT COUNT(1) FROM feedback WHERE message_id = ? AND rating = 'down'",
                (payload.messageId,),
            ).fetchone()
            count_down = cur_count[0] if cur_count else 0
            is_first_down = count_down == 1

        follow_up_message = None

        if payload.rating == "down" and is_first_down:
            # On the first down-rating for this message, pick one clarifying follow-up at random
            choices = [
                "抱歉，请问我的回答有什么问题？",
                "不好意思，我希望能把问题讲得更清楚，您有什么建议吗？",
                "您对我刚才的回答有什么不清楚或者需要补充的地方吗？",
            ]
            follow_up_content = random.choice(choices)
            # log which follow-up was selected for debugging/analysis
            print(f"反馈追问已选择: '{follow_up_content}' (message_id={payload.messageId}, chat_id={chat_id})")
            if follow_up_content:
                follow_up_message = models.ChatMessage(
                    id=str(uuid4()),
                    role="assistant",
                    content=follow_up_content,
                    createdAt=_now_iso(),
                )

                # ensure session exists in sessions table before inserting message (to satisfy FK)
                cur = conn.execute("SELECT id FROM sessions WHERE id = ?", (chat_id,))
                if cur.fetchone() is None:
                    # ensure there's a sessions row for the FK; prefer in-memory session data if present
                    session = None
                    with _lock:
                        session = _sessions.get(chat_id)
                    conn.execute(
                        "INSERT OR IGNORE INTO sessions (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                        (
                            chat_id,
                            session.title if session else "对话",
                            session.createdAt if session else now,
                            session.updatedAt if session else now,
                        ),
                    )
                # insert assistant message into messages table
                conn.execute(
                    "INSERT INTO messages (id, session_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                    (follow_up_message.id, chat_id, follow_up_message.role, follow_up_message.content, follow_up_message.createdAt),
                )
                conn.commit()

                # append to in-memory session
                with _lock:
                    session = _sessions.get(chat_id)
                    if session:
                        session.messages.append(follow_up_message)
                        session.updatedAt = follow_up_message.createdAt
                        session.lastMessagePreview = follow_up_message.content[:60]

        return models.FeedbackResponse(success=True, followUp=follow_up_message)
    finally:
        conn.close()
