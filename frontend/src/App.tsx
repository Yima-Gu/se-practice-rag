import { ChatHeader } from "./components/ChatHeader";
import { ChatSidebar } from "./components/ChatSidebar";
import { MessageInput } from "./components/MessageInput";
import { MessageList } from "./components/MessageList";
import { useChat } from "./hooks/useChat";

function App() {
  const {
    sessions,
    activeSessionId,
    activeSession,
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
    sendFeedback
  } = useChat();

  const lastUpdated = messages.at(-1)?.createdAt ?? activeSession?.updatedAt;

  return (
    <div className="app-shell">
      <ChatSidebar
        sessions={sessions}
        activeSessionId={activeSessionId}
        isLoading={isLoadingSessions}
        onSelect={selectSession}
        onCreate={createNewSession}
      />
      <main className="chat-area">
        <ChatHeader
          guard={guardFeedback}
          isBusy={isSending}
          lastUpdated={lastUpdated}
          onRefresh={() => { void refreshSessions(); }}
        />
        <div className="chat-body">
          {error && <div className="alert">{error}</div>}
          {feedbackNotice && <div className="notice">{feedbackNotice}</div>}
          {activeSessionId ? (
            <MessageList
              messages={messages}
              isSending={isSending}
              onFeedback={sendFeedback}
              feedbackState={feedbackState}
              feedbackPendingId={feedbackPendingId}
            />
          ) : (
            <p className="muted">正在初始化新的对话...</p>
          )}
        </div>
        <MessageInput
          disabled={isSending}
          onSend={(content, options) => sendUserMessage(content, options)}
        />
      </main>
    </div>
  );
}

export default App;
