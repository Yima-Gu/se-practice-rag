import { ChangeEvent, FormEvent, useState } from "react";

interface Props {
  disabled: boolean;
  onSend: (
    content: string,
    options: { temperature?: number; topK?: number; maxTokens?: number }
  ) => void | Promise<void>;
}

export function MessageInput({ disabled, onSend }: Props) {
  const [content, setContent] = useState("");
  const [temperature, setTemperature] = useState(0.3);
  const [topK, setTopK] = useState(3);
  const [maxTokens, setMaxTokens] = useState<number | "">(512);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!content.trim()) {
      return;
    }
    const result = onSend(content, {
      temperature,
      topK,
      maxTokens: typeof maxTokens === "number" ? maxTokens : undefined
    });
    void Promise.resolve(result).catch((error) => {
      console.error(error);
    });
    setContent("");
  };

  return (
    <form className="message-input" onSubmit={handleSubmit}>
      <textarea
        value={content}
        onChange={(event: ChangeEvent<HTMLTextAreaElement>) => setContent(event.target.value)}
        placeholder="请输入你的问题..."
        rows={3}
        disabled={disabled}
      />
      <div className="input-actions">
        <button
          type="button"
          className="ghost"
          onClick={() => setShowAdvanced((prev: boolean) => !prev)}
        >
          {showAdvanced ? "隐藏高级选项" : "显示高级选项"}
        </button>
        <button type="submit" className="primary" disabled={disabled}>
          发送
        </button>
      </div>
      {showAdvanced && (
        <div className="advanced-panel">
          <label>
            Temperature
            <input
              type="number"
              step="0.1"
              min="0"
              max="1"
              value={temperature}
              onChange={(event: ChangeEvent<HTMLInputElement>) =>
                setTemperature(Number(event.target.value))
              }
            />
          </label>
          <label>
            topK
            <input
              type="number"
              min="1"
              max="10"
              value={topK}
              onChange={(event: ChangeEvent<HTMLInputElement>) => setTopK(Number(event.target.value))}
            />
          </label>
          <label>
            maxTokens
            <input
              type="number"
              min="64"
              max="4096"
              value={maxTokens}
              onChange={(event: ChangeEvent<HTMLInputElement>) => {
                const value = event.target.value;
                setMaxTokens(value ? Number(value) : "");
              }}
            />
          </label>
        </div>
      )}
    </form>
  );
}
