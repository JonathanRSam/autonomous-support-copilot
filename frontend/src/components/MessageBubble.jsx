/**
 * components/MessageBubble.jsx
 * ────────────────────────────
 * Renders a single chat message. AI messages show:
 *  - Markdown-rendered content
 *  - Intent badge
 *  - Source references (knowledge-base articles used)
 *  - Thumbs up/down feedback buttons
 *  - Escalation banner if the message triggered escalation
 */
import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { ThumbsUp, ThumbsDown, AlertTriangle, BookOpen, ChevronDown, ChevronUp, Zap } from 'lucide-react';

const INTENT_LABELS = {
  billing:            { label: 'Billing',           color: 'badge-warning' },
  technical_support:  { label: 'Technical',         color: 'badge-info' },
  account_management: { label: 'Account',           color: 'badge-accent' },
  general_inquiry:    { label: 'General',           color: 'badge-neutral' },
  complaint:          { label: 'Complaint',         color: 'badge-danger' },
  feature_request:    { label: 'Feature Request',   color: 'badge-success' },
  escalation_request: { label: 'Escalation',        color: 'badge-danger' },
};

function formatTime(iso) {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
}

export default function MessageBubble({ message, onFeedback, botName = 'AI' }) {
  const [showSources, setShowSources] = useState(false);
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '14px' }}>
        <div style={{
          maxWidth: '72%',
          background: 'var(--bubble-user)',
          borderRadius: '16px 16px 4px 16px',
          padding: '11px 16px',
          color: '#fff',
          fontSize: '13.5px',
          lineHeight: '1.6',
          boxShadow: '0 2px 8px rgba(99,102,241,0.3)',
        }}>
          <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{message.content}</p>
          <div style={{ marginTop: '5px', textAlign: 'right', fontSize: '11px', opacity: 0.7 }}>
            {formatTime(message.timestamp)}
          </div>
        </div>
      </div>
    );
  }

  // ── AI message ─────────────────────────────────────────────────────────────
  const intentInfo = INTENT_LABELS[message.intent] || null;

  return (
    <div className="fade-in-up" style={{ display: 'flex', gap: '10px', marginBottom: '18px', alignItems: 'flex-start' }}>
      {/* Avatar */}
      <div style={{
        width: '32px', height: '32px', flexShrink: 0,
        background: 'linear-gradient(135deg, var(--accent), #8B5CF6)',
        borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: '13px', fontWeight: 700, color: '#fff',
      }}>
        <Zap size={14} />
      </div>

      <div style={{ maxWidth: '78%', minWidth: 0 }}>
        {/* Header row */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '7px' }}>
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
            {botName}
          </span>
          {intentInfo && (
            <span className={`badge ${intentInfo.color}`} style={{ fontSize: '10.5px', padding: '2px 7px' }}>
              {intentInfo.label}
            </span>
          )}
          {message.ragUsed && (
            <span style={{ fontSize: '10.5px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '3px' }}>
              <BookOpen size={10} /> KB
            </span>
          )}
        </div>

        {/* Escalation banner */}
        {message.escalated && (
          <div style={{
            display: 'flex', alignItems: 'flex-start', gap: '8px',
            background: 'var(--warning-dim)', border: '1px solid rgba(245,158,11,0.3)',
            borderRadius: 'var(--radius-sm)', padding: '10px 12px', marginBottom: '10px',
            fontSize: '12px', color: 'var(--warning)',
          }}>
            <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: '1px' }} />
            <span>This conversation has been escalated to a human agent.</span>
          </div>
        )}

        {/* Content */}
        <div style={{
          background: 'var(--bubble-ai)', border: '1px solid var(--border)',
          borderRadius: '4px 16px 16px 16px', padding: '12px 16px',
          fontSize: '13.5px', lineHeight: '1.7', color: 'var(--text-primary)',
        }}>
          <ReactMarkdown
            components={{
              p: ({ children }) => <p style={{ margin: '0 0 8px' }}>{children}</p>,
              ul: ({ children }) => <ul style={{ paddingLeft: '18px', margin: '6px 0' }}>{children}</ul>,
              ol: ({ children }) => <ol style={{ paddingLeft: '18px', margin: '6px 0' }}>{children}</ol>,
              li: ({ children }) => <li style={{ marginBottom: '3px' }}>{children}</li>,
              strong: ({ children }) => <strong style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{children}</strong>,
              code: ({ children }) => (
                <code style={{
                  fontFamily: 'var(--font-mono)', fontSize: '12px',
                  background: 'var(--bg-elevated)', padding: '1px 5px',
                  borderRadius: '4px', color: 'var(--text-accent)',
                }}>
                  {children}
                </code>
              ),
              a: ({ href, children }) => (
                <a href={href} target="_blank" rel="noopener noreferrer"
                   style={{ color: 'var(--accent)', textDecoration: 'underline' }}>
                  {children}
                </a>
              ),
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>

        {/* Sources */}
        {message.sources && message.sources.length > 0 && (
          <div style={{ marginTop: '8px' }}>
            <button
              onClick={() => setShowSources(!showSources)}
              style={{
                display: 'flex', alignItems: 'center', gap: '5px',
                background: 'none', border: 'none', cursor: 'pointer',
                color: 'var(--text-muted)', fontSize: '11.5px', padding: '2px 0',
              }}
            >
              <BookOpen size={11} />
              {message.sources.length} source{message.sources.length > 1 ? 's' : ''}
              {showSources ? <ChevronUp size={11} /> : <ChevronDown size={11} />}
            </button>

            {showSources && (
              <div style={{ marginTop: '6px', display: 'flex', flexDirection: 'column', gap: '5px' }}>
                {message.sources.map((src, i) => (
                  <div key={i} style={{
                    background: 'var(--bg-elevated)', border: '1px solid var(--border)',
                    borderRadius: 'var(--radius-sm)', padding: '8px 10px', fontSize: '11.5px',
                  }}>
                    <div style={{ fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '3px' }}>
                      📄 {src.filename}
                    </div>
                    <div style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>
                      "{src.snippet}"
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Footer: time + feedback */}
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          marginTop: '8px',
        }}>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            {formatTime(message.timestamp)}
          </span>

          {!message.feedbackGiven && !message.escalated && (
            <div style={{ display: 'flex', gap: '4px' }}>
              <button
                onClick={() => onFeedback(message.id, 'positive')}
                title="Helpful"
                style={{
                  background: 'none', border: 'none', cursor: 'pointer',
                  color: 'var(--text-muted)', padding: '4px', borderRadius: '6px',
                  transition: 'all 0.15s',
                }}
                onMouseEnter={e => { e.currentTarget.style.color = 'var(--success)'; e.currentTarget.style.background = 'var(--success-dim)'; }}
                onMouseLeave={e => { e.currentTarget.style.color = 'var(--text-muted)'; e.currentTarget.style.background = 'none'; }}
              >
                <ThumbsUp size={13} />
              </button>
              <button
                onClick={() => onFeedback(message.id, 'negative')}
                title="Not helpful"
                style={{
                  background: 'none', border: 'none', cursor: 'pointer',
                  color: 'var(--text-muted)', padding: '4px', borderRadius: '6px',
                  transition: 'all 0.15s',
                }}
                onMouseEnter={e => { e.currentTarget.style.color = 'var(--danger)'; e.currentTarget.style.background = 'var(--danger-dim)'; }}
                onMouseLeave={e => { e.currentTarget.style.color = 'var(--text-muted)'; e.currentTarget.style.background = 'none'; }}
              >
                <ThumbsDown size={13} />
              </button>
            </div>
          )}

          {message.feedbackGiven && (
            <span style={{ fontSize: '11px', color: message.feedbackRating === 'positive' ? 'var(--success)' : 'var(--danger)' }}>
              {message.feedbackRating === 'positive' ? '✓ Helpful' : '✗ Not helpful'}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
