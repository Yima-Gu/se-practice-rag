/**
 * Custom hook for managing chat functionality and feedback
 */

import { useState, useCallback } from 'react';

export interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  feedback?: 'thumbs_up' | 'thumbs_down';
}

interface UseChatReturn {
  messages: Message[];
  isLoading: boolean;
  error: string | null;
  sendMessage: (content: string) => Promise<void>;
  submitFeedback: (messageId: number, rating: 'thumbs_up' | 'thumbs_down') => Promise<void>;
}

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const useChat = (sessionId?: string): UseChatReturn => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = useCallback(async (content: string) => {
    if (!content.trim()) return;

    setIsLoading(true);
    setError(null);

    try {
      // Add user message immediately to UI
      // Use crypto.randomUUID() for better unique IDs, fallback to timestamp
      const messageId = typeof crypto !== 'undefined' && crypto.randomUUID 
        ? crypto.randomUUID() 
        : `temp-${Date.now()}-${Math.random()}`;
      
      const userMessage: Message = {
        id: Date.now(), // Server will provide actual ID
        role: 'user',
        content,
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, userMessage]);

      // Send to API
      const response = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          content,
          session_id: sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const assistantMessage: Message = await response.json();
      setMessages(prev => [...prev, assistantMessage]);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to send message';
      setError(errorMessage);
      console.error('Error sending message:', err);
    } finally {
      setIsLoading(false);
    }
  }, [sessionId]);

  const submitFeedback = useCallback(async (
    messageId: number,
    rating: 'thumbs_up' | 'thumbs_down'
  ) => {
    setError(null);

    try {
      // Update local message with feedback
      setMessages(prev =>
        prev.map(msg =>
          msg.id === messageId ? { ...msg, feedback: rating } : msg
        )
      );

      // Submit to API
      const response = await fetch(`${API_BASE_URL}/api/feedback`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message_id: messageId,
          rating,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();

      // If there's a follow-up message (for thumbs down), add it to messages
      if (data.follow_up_message) {
        setMessages(prev => [...prev, data.follow_up_message]);
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to submit feedback';
      setError(errorMessage);
      console.error('Error submitting feedback:', err);
      
      // Revert feedback on error
      setMessages(prev =>
        prev.map(msg =>
          msg.id === messageId ? { ...msg, feedback: undefined } : msg
        )
      );
    }
  }, []);

  return {
    messages,
    isLoading,
    error,
    sendMessage,
    submitFeedback,
  };
};
