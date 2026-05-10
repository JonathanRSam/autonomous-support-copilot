/**
 * hooks/useChat.js
 * ────────────────
 * Custom React hook that encapsulates all chat logic:
 *   - Session management (UUID persisted in sessionStorage)
 *   - Message state
 *   - Sending messages and handling streaming-like UX
 *   - Submitting feedback
 *   - Loading history on mount
 */
import { useState, useEffect, useCallback, useRef } from 'react';
import { v4 as uuidv4 } from 'uuid';
import { chatApi } from '../services/api';

export function useChat(companyId) {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isEscalated, setIsEscalated] = useState(false);
  const [sessionId] = useState(() => {
    // Persist session ID across page reloads within the same tab
    const key = `copilot_session_${companyId}`;
    const existing = sessionStorage.getItem(key);
    if (existing) return existing;
    const newId = uuidv4();
    sessionStorage.setItem(key, newId);
    return newId;
  });

  const bottomRef = useRef(null);

  // ── Load history on mount ──────────────────────────────────────────────
  useEffect(() => {
    if (!companyId) return;
    chatApi.getHistory(sessionId)
      .then((history) => {
        if (history.length > 0) {
          setMessages(history.map((m) => ({
            id: m.id || uuidv4(),
            role: m.role,
            content: m.content,
            intent: m.intent,
            timestamp: m.created_at,
            feedbackGiven: false,
          })));
        }
      })
      .catch(() => {}); // Silent fail — fresh session is fine
  }, [sessionId, companyId]);

  // ── Auto-scroll ────────────────────────────────────────────────────────
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  // ── Send message ───────────────────────────────────────────────────────
  const sendMessage = useCallback(async (text) => {
    if (!text.trim() || isLoading) return;
    setError(null);

    // Optimistically add user message
    const userMsg = {
      id: uuidv4(),
      role: 'user',
      content: text.trim(),
      timestamp: new Date().toISOString(),
      feedbackGiven: false,
    };
    setMessages((prev) => [...prev, userMsg]);
    setIsLoading(true);

    try {
      const data = await chatApi.sendMessage(sessionId, companyId, text.trim());

      const aiMsg = {
        id: data.message_id,
        role: 'assistant',
        content: data.response,
        intent: data.intent,
        intentConfidence: data.intent_confidence,
        sentiment: data.sentiment,
        escalated: data.escalated,
        escalationReason: data.escalation_reason,
        sources: data.sources || [],
        ragUsed: data.rag_used,
        timestamp: new Date().toISOString(),
        feedbackGiven: false,
      };

      setMessages((prev) => [...prev, aiMsg]);

      if (data.escalated) setIsEscalated(true);
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, companyId, isLoading]);

  // ── Submit feedback ────────────────────────────────────────────────────
  const submitFeedback = useCallback(async (messageId, rating) => {
    try {
      await chatApi.submitFeedback(sessionId, messageId, rating);
      // Mark the message as having received feedback
      setMessages((prev) =>
        prev.map((m) =>
          m.id === messageId ? { ...m, feedbackGiven: true, feedbackRating: rating } : m
        )
      );
    } catch (err) {
      console.error('Feedback error:', err);
    }
  }, [sessionId]);

  // ── Reset session ──────────────────────────────────────────────────────
  const resetSession = useCallback(() => {
    const key = `copilot_session_${companyId}`;
    const newId = uuidv4();
    sessionStorage.setItem(key, newId);
    setMessages([]);
    setIsEscalated(false);
    setError(null);
  }, [companyId]);

  return {
    messages,
    isLoading,
    error,
    isEscalated,
    sessionId,
    bottomRef,
    sendMessage,
    submitFeedback,
    resetSession,
  };
}
