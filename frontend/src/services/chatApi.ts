import type {
  ChatSession,
  ChatSessionSummary,
  SendMessagePayload,
  SendMessageResult
} from "../types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(input: string, init?: RequestInit): Promise<T> {
  const response = await fetch(input, {
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    ...init
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export async function fetchSessions(): Promise<ChatSessionSummary[]> {
  return request<ChatSessionSummary[]>(`${BASE_URL}/api/chats`);
}

export async function fetchSession(chatId: string): Promise<ChatSession> {
  return request<ChatSession>(`${BASE_URL}/api/chats/${chatId}`);
}

export async function createSession(title?: string): Promise<ChatSessionSummary> {
  return request<ChatSessionSummary>(`${BASE_URL}/api/chats`, {
    method: "POST",
    body: JSON.stringify({ title })
  });
}

export async function sendMessage(
  payload: SendMessagePayload
): Promise<SendMessageResult> {
  return request<SendMessageResult>(`${BASE_URL}/api/chat`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
