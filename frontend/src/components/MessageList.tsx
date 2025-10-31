import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useState } from "react";

import type { ChatMessage } from "../types";

interface Props {
  messages: ChatMessage[];
  isSending: boolean;
  onFeedback?: (messageId: string, rating: "up" | "down") => Promise<void> | void;
}

export function MessageList({ messages, isSending, onFeedback }: Props) {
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
      {messages.map((message) => (
        <article key={message.id} className={`message ${message.role}`}>
          <header className="message-head">
            <span className="message-role">{formatRole(message.role)}</span>
            <time className="message-time">{new Date(message.createdAt).toLocaleString()}</time>
          </header>
          <ReactMarkdown className="message-body" remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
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
          {message.role === "assistant" && (
            <div className="message-actions">
              <button
                type="button"
                aria-label="thumbs-up"
                className={clickedKeys[`${message.id}-up`] ? "btn-clicked" : ""}
                onClick={() => {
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
                onClick={() => {
                  animateClick(message.id, "down");
                  void onFeedback?.(message.id, "down");
                }}
              >
                👎
              </button>
            </div>
          )}
        </article>
      ))}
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
