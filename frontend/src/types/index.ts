export type ChatRole = "user" | "assistant" | "system";

export interface RetrievalContext {
  id: string;
  snippet: string;
  source?: string;
  score?: number;
}

export interface GuardFeedback {
  safe: boolean;
  level: number;
  message?: string;
  reason?: string;
}

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  createdAt: string;
  contexts?: RetrievalContext[];
  guard?: GuardFeedback;
  thinking?: string[];
}

export interface ChatSessionSummary {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  lastMessagePreview?: string;
}

export interface ChatSession extends ChatSessionSummary {
  messages: ChatMessage[];
}

export interface SendMessagePayload {
  chatId: string | null;
  userInput: string;
  temperature?: number;
  topK?: number;
  maxTokens?: number;
}

export interface SendMessageResult {
  chatId: string;
  session?: ChatSessionSummary;
  messages: ChatMessage[];
  guard?: GuardFeedback;
  retrievals?: RetrievalContext[];
}

export interface FeedbackPayload {
  chatId?: string | null;
  messageId: string;
  rating: "up" | "down";
  comment?: string | null;
}

export interface FeedbackResponse {
  success: boolean;
  followUp?: ChatMessage | null;
}
