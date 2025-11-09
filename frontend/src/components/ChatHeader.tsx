import type { GuardFeedback } from "../types";

interface Props {
  guard: GuardFeedback | null;
  isBusy: boolean;
  lastUpdated?: string;
  onRefresh: () => void;
}

export function ChatHeader({ guard, isBusy, lastUpdated, onRefresh }: Props) {
  const guardMessage = guard
    ? guard.safe
      ? "安全策略已生效"
      : `触发安全策略（等级 ${guard.level ?? "未知"}）：${guard.message ?? guard.reason ?? "未知原因"}`
    : "安全检查已启用";

  return (
    <header className="chat-header">
      <div className={`status-banner${guard && !guard.safe ? " alert" : ""}`}>
        <span>{guardMessage}</span>
        <span className="status-indicator">{isBusy ? "处理中..." : "待命"}</span>
      </div>
      <div className="chat-meta">
        {lastUpdated && <span className="muted">最近更新：{new Date(lastUpdated).toLocaleString()}</span>}
        <button className="ghost" type="button" onClick={onRefresh} disabled={isBusy}>
          刷新
        </button>
      </div>
    </header>
  );
}
