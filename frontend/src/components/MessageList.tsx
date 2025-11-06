import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useState } from "react";

import type { ChatMessage } from "../types";

interface Props {
  messages: ChatMessage[];
  isSending: boolean;
  onFeedback?: (messageId: string, rating: "up" | "down") => Promise<void> | void;
  feedbackState?: Record<string, { rating: "up" | "down"; savedAt: string }>;
  feedbackPendingId?: string | null;
}

export function MessageList({ messages, isSending, onFeedback, feedbackState, feedbackPendingId }: Props) {
  const [clickedKeys, setClickedKeys] = useState<Record<string, boolean>>({});

  function animateClick(id: string, rating: "up" | "down") {
    const key = `${id}-${rating}`;
    setClickedKeys((prev) => ({ ...prev, [key]: true }));
    window.setTimeout(() =>
      setClickedKeys((prev) => {
        const copy = { ...prev };
        delete copy[key];
        return copy;
      }),
      300
    );
  }
  return (
    <section className="message-list">
      {messages.map((message) => {
        const acknowledgement = feedbackState?.[message.id];
        const isPendingFeedback = feedbackPendingId === message.id;
        const disableFeedback = isPendingFeedback || Boolean(acknowledgement);

        return (
          <article key={message.id} className={`message ${message.role}`}>
          <header className="message-head">
            <span className="message-role">{formatRole(message.role)}</span>
            <time className="message-time">{new Date(message.createdAt).toLocaleString()}</time>
          </header>
          {message.role === "assistant" && message.thinking && message.thinking.length > 0 && (
            <details className="message-thinking" open>
              <summary>深度思考</summary>
              <ol>
                {message.thinking.map((step, idx) => (
                  <li key={idx}>{step}</li>
                ))}
              </ol>
            </details>
          )}
          <ReactMarkdown className="message-body" remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
          <div className="message-meta">
            {message.contexts && message.contexts.length > 0 && (
              <details className="message-contexts">
                <summary>检索到的上下文</summary>
                <ul>
                  {message.contexts.map((ctx) => (
                    <li key={ctx.id}>
                      <p>{ctx.snippet}</p>
                      <footer>
                        {ctx.source && <span className="muted">来源：{ctx.source}</span>}
                        {typeof ctx.score === "number" && <span className="muted">相关性：{ctx.score.toFixed(2)}</span>}
                      </footer>
                    </li>
                  ))}
                </ul>
              </details>
            )}
            {message.guard && !message.guard.safe && (
              <div className="message-guard alert">
                {message.guard.level > 0 ? `风险等级 ${message.guard.level}：` : null}
                {message.guard.message ?? message.guard.reason ?? "命中安全策略"}
              </div>
            )}
          </div>
          {message.role === "assistant" && (
            <footer className="message-footer">
              <div className="message-actions">
              <button
                type="button"
                aria-label="thumbs-up"
                className={clickedKeys[`${message.id}-up`] ? "btn-clicked" : ""}
                disabled={disableFeedback}
                onClick={() => {
                  if (disableFeedback) return;
                  animateClick(message.id, "up");
                  void onFeedback?.(message.id, "up");
                }}
              >
                👍
              </button>
              <button
                type="button"
                aria-label="thumbs-down"
                className={clickedKeys[`${message.id}-down`] ? "btn-clicked" : ""}
                disabled={disableFeedback}
                onClick={() => {
                  if (disableFeedback) return;
                  animateClick(message.id, "down");
                  void onFeedback?.(message.id, "down");
                }}
              >
                👎
              </button>
              {acknowledgement && (
                <span
                  className={`message-feedback ${acknowledgement.rating}`}
                  role="status"
                  aria-live="polite"
                >
                  {acknowledgement.rating === "up"
                    ? "已收到你的点赞 🙌"
                    : "已记录反馈，我们会继续改进。"}
                </span>
              )}
              </div>
            </footer>
          )}
          </article>
        );
      })}
      {isSending && <p className="muted" role="status" aria-live="polite">AI 正在思考...</p>}
    </section>
  );
}

function formatRole(role: ChatMessage["role"]): string {
  switch (role) {
    case "assistant":
      return "AI";
    case "system":
      return "系统";
    default:
      return "用户";
  }
}
