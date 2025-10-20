import type { ChatSessionSummary } from "../types";

interface Props {
  sessions: ChatSessionSummary[];
  activeSessionId: string | null;
  isLoading: boolean;
  onSelect: (chatId: string) => void | Promise<void>;
  onCreate: () => void | Promise<void>;
}

export function ChatSidebar({ sessions, activeSessionId, isLoading, onSelect, onCreate }: Props) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <h1>安全问答</h1>
        <button className="primary" type="button" onClick={() => { void onCreate(); }}>
          新对话
        </button>
      </div>
      <div className="sidebar-body">
        {isLoading && <p className="muted">加载中...</p>}
        {!isLoading && sessions.length === 0 && <p className="muted">暂无历史记录</p>}
        {!isLoading &&
          sessions.map((session) => {
            const isActive = session.id === activeSessionId;
            return (
              <button
                key={session.id}
                type="button"
                className={`history-item${isActive ? " active" : ""}`}
                onClick={() => { void onSelect(session.id); }}
              >
                <span className="history-title">{session.title || "未命名对话"}</span>
                <span className="history-meta">{new Date(session.updatedAt).toLocaleString()}</span>
                {session.lastMessagePreview && (
                  <span className="history-preview">{session.lastMessagePreview}</span>
                )}
              </button>
            );
          })}
      </div>
    </aside>
  );
}
