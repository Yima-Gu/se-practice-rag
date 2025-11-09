"""Pydantic models shared by the FastAPI service."""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class GuardFeedback(BaseModel):
    safe: bool = True
    level: int = 0
    message: Optional[str] = None
    reason: Optional[str] = None


class RetrievalContext(BaseModel):
    id: str
    snippet: str
    source: Optional[str] = None
    score: Optional[float] = None


class ChatMessage(BaseModel):
    id: str
    role: Literal["user", "assistant", "system"]
    content: str
    createdAt: str = Field(..., description="ISO formatted timestamp")
    contexts: Optional[List[RetrievalContext]] = None
    guard: Optional[GuardFeedback] = None
    thinking: Optional[List[str]] = None


class ChatSessionSummary(BaseModel):
    id: str
    title: str
    createdAt: str
    updatedAt: str
    lastMessagePreview: Optional[str] = None


class ChatSession(ChatSessionSummary):
    messages: List[ChatMessage] = Field(default_factory=list)


class CreateChatRequest(BaseModel):
    title: Optional[str] = None


class SendMessagePayload(BaseModel):
    chatId: Optional[str] = None
    userInput: str
    temperature: Optional[float] = None
    topK: Optional[int] = None
    maxTokens: Optional[int] = None


class SendMessageResult(BaseModel):
    chatId: str
    session: ChatSessionSummary
    messages: List[ChatMessage]
    guard: GuardFeedback
    retrievals: List[RetrievalContext] = Field(default_factory=list)


class FeedbackPayload(BaseModel):
    chatId: Optional[str] = None
    messageId: str
    rating: Literal["up", "down"]
    comment: Optional[str] = None


class FeedbackResponse(BaseModel):
    success: bool = True
    followUp: Optional[ChatMessage] = None
