import type {
  ChatSession,
  ChatSessionSummary,
  SendMessagePayload,
  SendMessageResult
} from "../types";
import type { FeedbackPayload, FeedbackResponse } from "../types";

const RAW_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const NORMALIZED_BASE = RAW_BASE_URL.replace(/\/$/, "");
const API_BASE_URL = NORMALIZED_BASE.endsWith("/api") ? NORMALIZED_BASE : `${NORMALIZED_BASE}/api`;

async function request<T>(
  input: string,
  init?: RequestInit,
  // 1. 将 credentials 作为参数传入，并设置更安全的默认值 "same-origin"
  credentials: RequestCredentials = "same-origin" 
): Promise<T> {

  // 2. 从 init 中解构出 headers，避免 ...init 将其覆盖
  const { headers: initHeaders, ...restOfInit } = init ?? {};

  // 3. 这是 Content-Type 建议：只在有 body 时才设置
  const hasBody = !!restOfInit.body; // 检查 restOfInit.body
  const defaultHeaders: HeadersInit = hasBody
    ? { "Content-Type": "application/json" }
    : {};

  // 4. 正确合并所有 headers
  const mergedHeaders: HeadersInit = {
    ...defaultHeaders,
    ...(initHeaders ?? {}), // 使用解构出的 initHeaders
  };

  // 5. 构造最终的 fetch 调用
  const response = await fetch(input, {
    ...restOfInit,      // 传入 body, method, signal 等
    headers: mergedHeaders, // 传入合并后的 headers
    credentials,        // 传入 credentials 参数
  });

  // 6. 你原有的错误处理和返回逻辑
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export async function fetchSessions(): Promise<ChatSessionSummary[]> {
  return request<ChatSessionSummary[]>(`${API_BASE_URL}/chats`);
}

export async function fetchSession(chatId: string): Promise<ChatSession> {
  return request<ChatSession>(`${API_BASE_URL}/chats/${chatId}`);
}

export async function createSession(title?: string): Promise<ChatSessionSummary> {
  return request<ChatSessionSummary>(`${API_BASE_URL}/chats`, {
    method: "POST",
    body: JSON.stringify({ title })
  });
}

export async function sendMessage(
  payload: SendMessagePayload
): Promise<SendMessageResult> {
  return request<SendMessageResult>(`${API_BASE_URL}/chat`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function postFeedback(payload: FeedbackPayload): Promise<FeedbackResponse> {
  return request<FeedbackResponse>(`${API_BASE_URL}/feedback`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
