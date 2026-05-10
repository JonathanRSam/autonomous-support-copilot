/**
 * components/ChatWindow.jsx
 * ──────────────────────────
 * Customer-facing chat interface.
 * Fixes: suggested prompt buttons correctly call sendMessage,
 * escalated conversations show a clear banner without looping.
 */
import React, { useState, useEffect, useRef } from 'react';
import { Send, RotateCcw, Zap, AlertTriangle } from 'lucide-react';
import MessageBubble from './MessageBubble';
import { useChat } from '../hooks/useChat';

function TypingIndicator() {
  return (
    <div style={{ display: 'flex', gap: '10px', marginBottom: '14px', alignItems: 'flex-start' }}>
      <div style={{
        width: '32px', height: '32px', flexShrink: 0,
        background: 'linear-gradient(135deg, var(--accent), #8B5CF6)',
        borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
      }}>
        <Zap size={14} color="#fff" />
      </div>
      <div style={{
        background: 'var(--bubble-ai)', border: '1px solid var(--border)',
        borderRadius: '4px 16px 16px 16px', padding: '14px 18px',
        display: 'flex', gap: '5px', alignItems: 'center',
      }}>
        {[0, 1, 2].map(i => (
          <div key={i} style={{
            width: '7px', height: '7px', borderRadius: '50%',
            background: 'var(--text-muted)',
            animation: `pulse-dot 1.4s ease-in-out ${i * 0.16}s infinite`,
          }} />
        ))}
      </div>
    </div>
  );
}

const SUGGESTED_PROMPTS = [
  'How do I reset my password?',
  'Upgrade my plan',
  'API integration help',
  'Billing question',
];

export default function ChatWindow({ companyId }) {
  const {
    messages, isLoading, error, isEscalated,
    bottomRef, sendMessage, submitFeedback, resetSession,
  } = useChat(companyId);

  const [inputText, setInputText] = useState('');
  const [botConfig, setBotConfig] = useState(null);
  const textareaRef = useRef(null);

  // Load public bot branding (no auth required)
  useEffect(() => {
    const base = import.meta.env.VITE_API_URL || '';
    fetch(`${base}/api/admin/widget-config/${companyId}`)
      .then(r => r.ok ? r.json() : null)
      .then(data => { if (data) setBotConfig(data); })
      .catch(() => {});
  }, [companyId]);

  const botName = botConfig?.bot_name || 'Support';
  const welcomeMsg = botConfig?.welcome_message || "Hi! I'm here to help. What can I assist you with today?";
  const accentColor = botConfig?.primary_color || '#6366F1';

  function handleSend() {
    const text = inputText.trim();
    if (!text || isLoading) return;
    setInputText('');
    textareaRef.current?.focus();
    sendMessage(text);
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  function handleSuggestedPrompt(prompt) {
    if (isLoading || isEscalated) return;
    sendMessage(prompt);
  }

  const showSuggestions = messages.length === 0 && !isLoading;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: 'var(--bg-base)' }}>

      {/* ── Header ──────────────────────────────────────────────────────────── */}
      <div style={{
        padding: '14px 18px',
        background: 'var(--bg-surface)',
        borderBottom: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '11px' }}>
          <div style={{
            width: '38px', height: '38px',
            background: `linear-gradient(135deg, ${accentColor}, #8B5CF6)`,
            borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: `0 0 16px ${accentColor}55`,
          }}>
            <Zap size={16} color="#fff" />
          </div>
          <div>
            <div style={{ fontWeight: 600, fontSize: '14.5px', color: 'var(--text-primary)' }}>
              {botName}
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '12px' }}>
              {isEscalated ? (
                <span style={{ color: 'var(--warning)' }}>⚡ Handoff to human agent</span>
              ) : (
                <>
                  <span style={{ width: '7px', height: '7px', background: 'var(--success)', borderRadius: '50%', display: 'inline-block' }} />
                  <span style={{ color: 'var(--success)' }}>Online</span>
                </>
              )}
            </div>
          </div>
        </div>

        <button
          onClick={resetSession}
          className="btn btn-ghost btn-sm btn-icon"
          title="Start new conversation"
        >
          <RotateCcw size={14} />
        </button>
      </div>

      {/* ── Messages ─────────────────────────────────────────────────────────── */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 16px', display: 'flex', flexDirection: 'column' }}>

        {/* Welcome bubble */}
        {messages.length === 0 && (
          <div className="fade-in" style={{ display: 'flex', gap: '10px', marginBottom: '18px', alignItems: 'flex-start' }}>
            <div style={{
              width: '32px', height: '32px', flexShrink: 0,
              background: `linear-gradient(135deg, ${accentColor}, #8B5CF6)`,
              borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <Zap size={14} color="#fff" />
            </div>
            <div style={{
              background: 'var(--bubble-ai)', border: '1px solid var(--border)',
              borderRadius: '4px 16px 16px 16px', padding: '12px 16px',
              fontSize: '13.5px', color: 'var(--text-primary)', lineHeight: '1.6',
              maxWidth: '78%',
            }}>
              {welcomeMsg}
            </div>
          </div>
        )}

        {/* Message thread */}
        {messages.map(msg => (
          <MessageBubble
            key={`${msg.id}-${msg.role}`}
            message={msg}
            onFeedback={submitFeedback}
            botName={botName}
          />
        ))}

        {isLoading && <TypingIndicator />}

        {/* Error banner */}
        {error && (
          <div style={{
            background: 'var(--danger-dim)', border: '1px solid rgba(239,68,68,0.3)',
            borderRadius: 'var(--radius-sm)', padding: '10px 14px',
            fontSize: '13px', color: 'var(--danger)', marginBottom: '10px',
            display: 'flex', alignItems: 'center', gap: '8px',
          }}>
            <AlertTriangle size={14} />
            {error}
          </div>
        )}

        {/* Escalated persistent banner */}
        {isEscalated && (
          <div style={{
            textAlign: 'center', padding: '14px 20px', marginTop: '8px',
            background: 'var(--warning-dim)', borderRadius: 'var(--radius)',
            border: '1px solid rgba(245,158,11,0.3)',
            fontSize: '12.5px', color: 'var(--warning)',
          }}>
            🤝 You've been connected to a human agent. We'll follow up with you shortly.
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* ── Input bar ────────────────────────────────────────────────────────── */}
      <div style={{
        padding: '10px 14px',
        background: 'var(--bg-surface)',
        borderTop: '1px solid var(--border)',
        flexShrink: 0,
      }}>
        {/* Suggested prompts */}
        {showSuggestions && (
          <div style={{ display: 'flex', gap: '7px', flexWrap: 'wrap', marginBottom: '10px' }}>
            {SUGGESTED_PROMPTS.map(prompt => (
              <button
                key={prompt}
                onClick={() => handleSuggestedPrompt(prompt)}
                style={{
                  background: 'var(--bg-elevated)', border: '1px solid var(--border)',
                  borderRadius: '99px', padding: '5px 12px',
                  fontSize: '12px', color: 'var(--text-secondary)', cursor: 'pointer',
                  transition: 'all 0.15s',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.borderColor = accentColor;
                  e.currentTarget.style.color = 'var(--text-primary)';
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.borderColor = 'var(--border)';
                  e.currentTarget.style.color = 'var(--text-secondary)';
                }}
              >
                {prompt}
              </button>
            ))}
          </div>
        )}

        <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-end' }}>
          <textarea
            ref={textareaRef}
            className="input"
            value={inputText}
            onChange={e => setInputText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              isEscalated
                ? 'A support agent will reach out to you shortly…'
                : 'Type your message… (Enter to send)'
            }
            disabled={isLoading || isEscalated}
            rows={1}
            style={{
              resize: 'none', flex: 1, minHeight: '42px', maxHeight: '120px',
              lineHeight: '1.5', paddingTop: '10px', paddingBottom: '10px',
              fontSize: '13.5px', overflowY: 'auto',
            }}
            onInput={e => {
              e.target.style.height = 'auto';
              e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
            }}
          />
          <button
            onClick={handleSend}
            disabled={!inputText.trim() || isLoading || isEscalated}
            style={{
              width: '42px', height: '42px', flexShrink: 0,
              background: inputText.trim() && !isLoading && !isEscalated
                ? accentColor
                : 'var(--bg-elevated)',
              border: 'none', borderRadius: 'var(--radius-sm)', cursor: 'pointer',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              transition: 'all 0.2s',
            }}
          >
            {isLoading
              ? <div className="spinner" style={{ width: '16px', height: '16px' }} />
              : <Send size={16} color={inputText.trim() && !isEscalated ? '#fff' : 'var(--text-muted)'} />
            }
          </button>
        </div>

        <div style={{ textAlign: 'center', marginTop: '6px', fontSize: '10.5px', color: 'var(--text-muted)' }}>
          Powered by AI · Responses may not always be accurate
        </div>
      </div>
    </div>
  );
}
