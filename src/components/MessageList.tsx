/**
 * MessageList component - Displays chat messages with feedback buttons
 */

import React from 'react';
import { Message } from '../hooks/useChat';

interface MessageListProps {
  messages: Message[];
  onFeedback: (messageId: number, rating: 'thumbs_up' | 'thumbs_down') => void;
}

export const MessageList: React.FC<MessageListProps> = ({ messages, onFeedback }) => {
  return (
    <div className="message-list">
      {messages.map((message) => (
        <div
          key={message.id}
          className={`message message-${message.role}`}
          style={{
            marginBottom: '1rem',
            padding: '1rem',
            borderRadius: '8px',
            backgroundColor: message.role === 'user' ? '#e3f2fd' : '#f5f5f5',
          }}
        >
          <div className="message-header" style={{ marginBottom: '0.5rem' }}>
            <strong>{message.role === 'user' ? '用户' : 'AI助手'}</strong>
            <span style={{ marginLeft: '1rem', fontSize: '0.875rem', color: '#666' }}>
              {new Date(message.timestamp).toLocaleTimeString('zh-CN')}
            </span>
          </div>
          
          <div className="message-content" style={{ marginBottom: '0.5rem' }}>
            {message.content}
          </div>

          {/* Show feedback buttons only for assistant messages */}
          {message.role === 'assistant' && (
            <div className="message-feedback" style={{ display: 'flex', gap: '0.5rem' }}>
              <button
                onClick={() => onFeedback(message.id, 'thumbs_up')}
                disabled={message.feedback !== undefined}
                style={{
                  padding: '0.25rem 0.75rem',
                  border: '1px solid #ccc',
                  borderRadius: '4px',
                  backgroundColor: message.feedback === 'thumbs_up' ? '#4caf50' : '#fff',
                  color: message.feedback === 'thumbs_up' ? '#fff' : '#000',
                  cursor: message.feedback !== undefined ? 'not-allowed' : 'pointer',
                  opacity: message.feedback !== undefined ? 0.6 : 1,
                }}
                aria-label="Thumbs up"
              >
                👍
              </button>
              <button
                onClick={() => onFeedback(message.id, 'thumbs_down')}
                disabled={message.feedback !== undefined}
                style={{
                  padding: '0.25rem 0.75rem',
                  border: '1px solid #ccc',
                  borderRadius: '4px',
                  backgroundColor: message.feedback === 'thumbs_down' ? '#f44336' : '#fff',
                  color: message.feedback === 'thumbs_down' ? '#fff' : '#000',
                  cursor: message.feedback !== undefined ? 'not-allowed' : 'pointer',
                  opacity: message.feedback !== undefined ? 0.6 : 1,
                }}
                aria-label="Thumbs down"
              >
                👎
              </button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
};
