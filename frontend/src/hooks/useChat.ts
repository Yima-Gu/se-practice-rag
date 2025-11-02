import { useCallback, useEffect, useMemo, useState } from "react";
import {
  createSession,
  fetchSession,
  fetchSessions,
  sendMessage as sendChatMessage
} from "../services/chatApi";
import { postFeedback } from "../services/chatApi";
import type {
  ChatMessage,
  ChatSessionSummary,
  GuardFeedback
} from "../types";

interface SendOptions {
  temperature?: number;
  topK?: number;
  maxTokens?: number;
}

interface UseChatResult {
  sessions: ChatSessionSummary[];
  activeSessionId: string | null;
  messages: ChatMessage[];
  guardFeedback: GuardFeedback | null;
  isLoadingSessions: boolean;
  isSending: boolean;
  error: string | null;
  feedbackState: Record<string, { rating: "up" | "down"; savedAt: string }>;
  feedbackPendingId: string | null;
  feedbackNotice: string | null;
  selectSession: (chatId: string) => Promise<void>;
  createNewSession: (title?: string) => Promise<void>;
  refreshSessions: () => Promise<void>;
  sendUserMessage: (content: string, options?: SendOptions) => Promise<void>;
  sendFeedback: (messageId: string, rating: "up" | "down") => Promise<void>;
  activeSession?: ChatSessionSummary | null;
}

export function useChat(): UseChatResult {
  const [sessions, setSessions] = useState<ChatSessionSummary[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [guardFeedback, setGuardFeedback] = useState<GuardFeedback | null>(null);
  const [isLoadingSessions, setIsLoadingSessions] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasLoaded, setHasLoaded] = useState(false);
  const [feedbackState, setFeedbackState] = useState<Record<string, { rating: "up" | "down"; savedAt: string }>>({});
  const [feedbackPendingId, setFeedbackPendingId] = useState<string | null>(null);
  const [feedbackNotice, setFeedbackNotice] = useState<string | null>(null);

  const activeSession = useMemo(
    () => sessions.find((item: ChatSessionSummary) => item.id === activeSessionId) ?? null,
    [sessions, activeSessionId]
  );

  const refreshSessions = useCallback(async () => {
    setIsLoadingSessions(true);
    try {
      const response = await fetchSessions();
      setSessions(response);
    } catch (err) {
      const message = err instanceof Error ? err.message : "加载历史失败";
      setError(message);
    } finally {
      setIsLoadingSessions(false);
      setHasLoaded(true);
    }
  }, []);

  const selectSession = useCallback(
    async (chatId: string) => {
      if (!chatId) {
        return;
      }
      setError(null);
      try {
        const session = await fetchSession(chatId);
        setActiveSessionId(session.id);
        setMessages(session.messages);
        setGuardFeedback(null);
      } catch (err) {
        const message = err instanceof Error ? err.message : "加载对话失败";
        setError(message);
      }
    },
    []
  );

  const createNewSession = useCallback(async (title?: string) => {
    setError(null);
    try {
  const session = await createSession(title);
  setSessions((prev: ChatSessionSummary[]) => [session, ...prev.filter((item: ChatSessionSummary) => item.id !== session.id)]);
      setActiveSessionId(session.id);
      setMessages([]);
      setGuardFeedback(null);
    } catch (err) {
      const message = err instanceof Error ? err.message : "创建对话失败";
      setError(message);
    }
  }, []);

  const sendUserMessage = useCallback(
    async (content: string, options?: SendOptions) => {
      if (!content.trim()) {
        return;
      }
      setError(null);
      const optimistic: ChatMessage = {
        id: `tmp-${Date.now()}`,
        role: "user",
        content,
        createdAt: new Date().toISOString()
      };
  setMessages((prev: ChatMessage[]) => [...prev, optimistic]);
      setIsSending(true);
      try {
        const result = await sendChatMessage({
          chatId: activeSessionId,
          userInput: content,
          temperature: options?.temperature,
          topK: options?.topK,
          maxTokens: options?.maxTokens
        });

        const sessionSummary = result.session ?? {
          id: result.chatId,
          title: activeSession?.title ?? "新对话",
          createdAt: activeSession?.createdAt ?? new Date().toISOString(),
          updatedAt: new Date().toISOString(),
          lastMessagePreview: result.messages.at(-1)?.content.slice(0, 60)
        };

        setActiveSessionId(result.chatId);
        setSessions((prev: ChatSessionSummary[]) => {
          const other = prev.filter((item: ChatSessionSummary) => item.id !== sessionSummary.id);
          return [
            {
              ...sessionSummary,
              updatedAt:
                sessionSummary.updatedAt ?? result.messages.at(-1)?.createdAt ?? new Date().toISOString(),
              lastMessagePreview: result.messages.at(-1)?.content.slice(0, 60)
            },
            ...other
          ];
        });
        setMessages(result.messages);
        setGuardFeedback(result.guard ?? null);
      } catch (err) {
        const message = err instanceof Error ? err.message : "发送失败";
        setError(message);
        setMessages((prev: ChatMessage[]) => prev.filter((item: ChatMessage) => !item.id.startsWith("tmp-")));
      } finally {
        setIsSending(false);
      }
    },
    [activeSessionId, activeSession]
  );

  const sendFeedback = useCallback(async (messageId: string, rating: "up" | "down") => {
    if (!messageId) return;
    setError(null);
    setFeedbackPendingId(messageId);
    try {
      const payload = {
        chatId: activeSessionId,
        messageId,
        rating,
      };
      const res = await postFeedback(payload);
      if (res?.followUp) {
        setMessages((prev: ChatMessage[]) => [...prev, res.followUp as ChatMessage]);
        // update sessions summary for active session
        setSessions((prev) =>
          prev.map((s) =>
            s.id === activeSessionId
              ? { ...s, updatedAt: res.followUp!.createdAt, lastMessagePreview: res.followUp!.content.slice(0, 60) }
              : s
          )
        );
      }
      setFeedbackState((prev) => ({ ...prev, [messageId]: { rating, savedAt: new Date().toISOString() } }));
      const messageText = rating === "up"
        ? "感谢你的点赞反馈，我们会继续努力！"
        : res?.followUp
          ? "差评已记录，我们会继续跟进问题。"
          : "差评已记录，感谢你的提醒。";
      setFeedbackNotice(messageText);
    } catch (err) {
      const message = err instanceof Error ? err.message : "提交反馈失败";
      setError(message);
      setFeedbackNotice(null);
    } finally {
      setFeedbackPendingId((current) => (current === messageId ? null : current));
    }
  }, [activeSessionId]);

  useEffect(() => {
    if (!feedbackNotice) return;
    const timer = window.setTimeout(() => {
      setFeedbackNotice(null);
    }, 2600);
    return () => window.clearTimeout(timer);
  }, [feedbackNotice]);

  useEffect(() => {
    void refreshSessions();
  }, [refreshSessions]);

  useEffect(() => {
    if (!activeSessionId && sessions.length > 0) {
      setActiveSessionId(sessions[0].id);
      void selectSession(sessions[0].id);
    }
  }, [activeSessionId, sessions, selectSession]);

  useEffect(() => {
    if (hasLoaded && sessions.length === 0 && !activeSessionId) {
      void createNewSession();
    }
  }, [hasLoaded, sessions, activeSessionId, createNewSession]);

  return {
    sessions,
    activeSessionId,
    messages,
    guardFeedback,
    isLoadingSessions,
    isSending,
    error,
    feedbackState,
    feedbackPendingId,
    feedbackNotice,
    selectSession,
    createNewSession,
    refreshSessions,
    sendUserMessage,
    sendFeedback,
    activeSession
  };
}
