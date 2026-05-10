/**
 * components/ConfigSettings.jsx
 * ──────────────────────────────
 * Bot persona + escalation rules + widget embed code.
 * Fixed: proper loading and error states — never spins forever.
 */
import React, { useState, useEffect } from 'react';
import { Save, Copy, CheckCircle, Bot, AlertOctagon, Code, AlertCircle } from 'lucide-react';
import { adminApi } from '../services/api';

function Section({ icon: Icon, title, children }) {
  return (
    <div className="card" style={{ marginBottom: '18px' }}>
      <div style={{
        display: 'flex', alignItems: 'center', gap: '9px',
        marginBottom: '18px', paddingBottom: '14px', borderBottom: '1px solid var(--border)',
      }}>
        <Icon size={15} color="var(--accent)" />
        <h3 style={{ fontSize: '14px', fontWeight: 600 }}>{title}</h3>
      </div>
      {children}
    </div>
  );
}

function Field({ label, hint, children }) {
  return (
    <div style={{ marginBottom: '16px' }}>
      <label>{label}</label>
      {children}
      {hint && <p style={{ marginTop: '4px', fontSize: '11.5px', color: 'var(--text-muted)' }}>{hint}</p>}
    </div>
  );
}

export default function ConfigSettings({ token, companyId }) {
  const [config, setConfig] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [snippet, setSnippet] = useState('');
  const [copied, setCopied] = useState(false);

  // Load config on mount
  useEffect(() => {
    if (!token) {
      setLoadError('Not authenticated. Please log out and log in again.');
      return;
    }
    adminApi.getConfig(token)
      .then(data => { setConfig(data); setLoadError(null); })
      .catch(err => setLoadError(err.message || 'Failed to load settings. Is the backend running?'));
  }, [token]);

  // Load embed snippet
  useEffect(() => {
    if (!token) return;
    const frontendUrl = window.location.origin;
    adminApi.getWidgetSnippet(token, frontendUrl)
      .then(d => setSnippet(d.snippet))
      .catch(() => {});
  }, [token]);

  function update(field, value) {
    setConfig(prev => ({ ...prev, [field]: value }));
  }

  async function handleSave() {
    setSaving(true); setSaveError(null); setSaved(false);
    try {
      await adminApi.updateConfig(token, {
        bot_name: config.bot_name,
        bot_personality: config.bot_personality,
        primary_color: config.primary_color,
        welcome_message: config.welcome_message,
        escalation_threshold: parseFloat(config.escalation_threshold),
        escalation_email: config.escalation_email || null,
        max_failed_attempts: parseInt(config.max_failed_attempts),
        escalation_message: config.escalation_message,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch (e) {
      setSaveError(e.message);
    } finally {
      setSaving(false);
    }
  }

  function copySnippet() {
    navigator.clipboard.writeText(snippet).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  // ── Loading state ─────────────────────────────────────────────────────────
  if (!config && !loadError) {
    return (
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        height: '100%', flexDirection: 'column', gap: '12px',
      }}>
        <div className="spinner" style={{ width: '28px', height: '28px' }} />
        <p style={{ color: 'var(--text-muted)', fontSize: '13.5px' }}>Loading settings…</p>
      </div>
    );
  }

  // ── Error state ───────────────────────────────────────────────────────────
  if (loadError) {
    return (
      <div style={{ padding: '28px' }}>
        <div style={{
          display: 'flex', alignItems: 'flex-start', gap: '10px',
          background: 'var(--danger-dim)', border: '1px solid rgba(239,68,68,0.3)',
          borderRadius: 'var(--radius)', padding: '16px', maxWidth: '500px',
        }}>
          <AlertCircle size={18} color="var(--danger)" style={{ flexShrink: 0, marginTop: '1px' }} />
          <div>
            <p style={{ fontWeight: 600, color: 'var(--danger)', marginBottom: '4px' }}>
              Could not load settings
            </p>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>{loadError}</p>
            <button
              className="btn btn-secondary btn-sm"
              style={{ marginTop: '12px' }}
              onClick={() => {
                setLoadError(null);
                adminApi.getConfig(token)
                  .then(data => setConfig(data))
                  .catch(err => setLoadError(err.message));
              }}
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ── Main form ─────────────────────────────────────────────────────────────
  return (
    <div style={{ padding: '28px', overflowY: 'auto', height: '100%' }}>
      <div style={{ maxWidth: '680px' }}>

        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px' }}>
          <div>
            <h2 style={{ fontSize: '20px', fontWeight: 700, marginBottom: '4px' }}>Bot Configuration</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px' }}>
              Customise your AI agent's persona and escalation behaviour.
            </p>
          </div>
          <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
            {saving
              ? <><div className="spinner" style={{ width: '14px', height: '14px' }} /> Saving…</>
              : saved
              ? <><CheckCircle size={14} /> Saved!</>
              : <><Save size={14} /> Save Changes</>
            }
          </button>
        </div>

        {saveError && (
          <div style={{
            background: 'var(--danger-dim)', border: '1px solid rgba(239,68,68,0.3)',
            borderRadius: 'var(--radius-sm)', padding: '10px 14px', marginBottom: '16px',
            fontSize: '13px', color: 'var(--danger)',
          }}>
            {saveError}
          </div>
        )}

        {/* Bot Persona */}
        <Section icon={Bot} title="Agent Persona">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
            <Field label="Agent Name" hint="Shown in the chat widget header">
              <input
                className="input"
                value={config.bot_name || ''}
                onChange={e => update('bot_name', e.target.value)}
                placeholder="e.g. Aria"
              />
            </Field>
            <Field label="Brand Colour" hint="Primary colour for the widget">
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <input
                  type="color"
                  value={config.primary_color || '#6366F1'}
                  onChange={e => update('primary_color', e.target.value)}
                  style={{ width: '42px', height: '38px', cursor: 'pointer', border: 'none', background: 'none', padding: 0 }}
                />
                <input
                  className="input"
                  value={config.primary_color || ''}
                  onChange={e => update('primary_color', e.target.value)}
                  placeholder="#6366F1"
                  style={{ fontFamily: 'var(--font-mono)', fontSize: '13px' }}
                />
              </div>
            </Field>
          </div>
          <Field label="Welcome Message" hint="First message customers see when opening the chat">
            <input
              className="input"
              value={config.welcome_message || ''}
              onChange={e => update('welcome_message', e.target.value)}
              placeholder="Hi! How can I help you today?"
            />
          </Field>
          <Field
            label="Personality & Instructions"
            hint="System prompt defining the agent's tone, style, and special rules"
          >
            <textarea
              className="textarea"
              rows={5}
              value={config.bot_personality || ''}
              onChange={e => update('bot_personality', e.target.value)}
              placeholder="You are a professional and empathetic support assistant for [Company]…"
            />
          </Field>
        </Section>

        {/* Escalation */}
        <Section icon={AlertOctagon} title="Escalation Rules">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
            <Field
              label="Confidence Threshold"
              hint={`After ${config.max_failed_attempts || 3} low-confidence responses in a row, escalate to human. Current: ${Math.round((config.escalation_threshold || 0.30) * 100)}%`}
            >
              <input
                type="range" min="0.1" max="0.8" step="0.05"
                value={config.escalation_threshold || 0.30}
                onChange={e => update('escalation_threshold', e.target.value)}
                style={{ width: '100%', marginTop: '8px', accentColor: 'var(--accent)' }}
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                <span>10% (rarely)</span>
                <span style={{ fontWeight: 700, color: 'var(--text-accent)' }}>
                  {Math.round((config.escalation_threshold || 0.30) * 100)}%
                </span>
                <span>80% (often)</span>
              </div>
            </Field>
            <Field label="Max Failed Attempts" hint="Number of low-confidence replies before escalating">
              <input
                className="input" type="number" min="1" max="10"
                value={config.max_failed_attempts || 3}
                onChange={e => update('max_failed_attempts', e.target.value)}
              />
            </Field>
          </div>
          <Field label="Escalation Email" hint="Optional — shown to customers when escalated">
            <input
              className="input" type="email"
              value={config.escalation_email || ''}
              onChange={e => update('escalation_email', e.target.value)}
              placeholder="support@yourcompany.com"
            />
          </Field>
          <Field label="Escalation Message" hint="What the bot says to the customer when handing off to a human">
            <textarea
              className="textarea" rows={3}
              value={config.escalation_message || ''}
              onChange={e => update('escalation_message', e.target.value)}
            />
          </Field>
        </Section>

        {/* Widget Embed */}
        <Section icon={Code} title="Embed Your Chat Widget">
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '12px' }}>
            Paste this HTML snippet into your website (before <code style={{ fontFamily: 'var(--font-mono)', background: 'var(--bg-elevated)', padding: '1px 5px', borderRadius: '4px' }}>&lt;/body&gt;</code>) to embed the chat widget.
          </p>
          <div style={{ position: 'relative' }}>
            <pre style={{
              fontFamily: 'var(--font-mono)', fontSize: '11.5px', color: 'var(--text-secondary)',
              background: 'var(--bg-elevated)', border: '1px solid var(--border)',
              borderRadius: 'var(--radius-sm)', padding: '14px 16px',
              overflowX: 'auto', whiteSpace: 'pre-wrap', wordBreak: 'break-all',
              lineHeight: 1.7, margin: 0,
            }}>
              {snippet || 'Loading embed code…'}
            </pre>
            <button
              onClick={copySnippet}
              className="btn btn-secondary btn-sm"
              style={{ position: 'absolute', top: '10px', right: '10px' }}
            >
              {copied ? <><CheckCircle size={12} /> Copied!</> : <><Copy size={12} /> Copy</>}
            </button>
          </div>
        </Section>
      </div>
    </div>
  );
}
