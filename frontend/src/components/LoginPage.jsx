/**
 * components/LoginPage.jsx
 * ─────────────────────────
 * Admin authentication: login + register tabs.
 */
import React, { useState } from 'react';
import { Zap, Eye, EyeOff } from 'lucide-react';
import { adminApi } from '../services/api';

export default function LoginPage({ onLogin }) {
  const [mode, setMode] = useState('login');  // 'login' | 'register'
  const [form, setForm] = useState({ companyName: '', email: '', password: '' });
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  function set(k, v) { setForm(prev => ({ ...prev, [k]: v })); }

  async function handleSubmit() {
    setError(null);
    setLoading(true);
    try {
      const data = mode === 'login'
        ? await adminApi.login(form.email, form.password)
        : await adminApi.register(form.companyName, form.email, form.password);

      localStorage.setItem('admin_token', data.access_token);
      localStorage.setItem('admin_company_id', String(data.company_id));
      localStorage.setItem('admin_company_name', data.company_name);
      onLogin(data.access_token, data.company_id, data.company_name);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function handleKey(e) { if (e.key === 'Enter') handleSubmit(); }

  return (
    <div style={{
      height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'var(--bg-base)',
    }}>
      <div className="fade-in-up" style={{
        width: '100%', maxWidth: '420px', padding: '0 20px',
      }}>
        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: '32px' }}>
          <div style={{
            width: '52px', height: '52px', margin: '0 auto 14px',
            background: 'linear-gradient(135deg, var(--accent), #8B5CF6)',
            borderRadius: '14px', display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: 'var(--shadow-glow)',
          }}>
            <Zap size={24} color="#fff" />
          </div>
          <h1 style={{ fontSize: '22px', fontWeight: 700, marginBottom: '5px' }}>Support Copilot</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px' }}>Admin Dashboard</p>
        </div>

        {/* Card */}
        <div className="card" style={{ padding: '28px' }}>
          {/* Tabs */}
          <div style={{
            display: 'flex', background: 'var(--bg-elevated)',
            borderRadius: 'var(--radius-sm)', padding: '3px', marginBottom: '22px',
          }}>
            {['login', 'register'].map(m => (
              <button key={m} onClick={() => { setMode(m); setError(null); }}
                style={{
                  flex: 1, padding: '8px', border: 'none', cursor: 'pointer',
                  borderRadius: '6px', fontFamily: 'var(--font-ui)', fontSize: '13px', fontWeight: 500,
                  background: mode === m ? 'var(--bg-card)' : 'transparent',
                  color: mode === m ? 'var(--text-primary)' : 'var(--text-muted)',
                  transition: 'all 0.15s',
                  boxShadow: mode === m ? 'var(--shadow-sm)' : 'none',
                }}>
                {m === 'login' ? 'Sign In' : 'Register'}
              </button>
            ))}
          </div>

          {/* Form */}
          {mode === 'register' && (
            <div style={{ marginBottom: '14px' }}>
              <label>Company Name</label>
              <input className="input" value={form.companyName} onChange={e => set('companyName', e.target.value)}
                placeholder="Acme Corp" onKeyDown={handleKey} />
            </div>
          )}
          <div style={{ marginBottom: '14px' }}>
            <label>Email</label>
            <input className="input" type="email" value={form.email} onChange={e => set('email', e.target.value)}
              placeholder="admin@yourcompany.com" onKeyDown={handleKey} />
          </div>
          <div style={{ marginBottom: '20px' }}>
            <label>Password</label>
            <div style={{ position: 'relative' }}>
              <input className="input" type={showPw ? 'text' : 'password'} value={form.password}
                onChange={e => set('password', e.target.value)} placeholder="········" onKeyDown={handleKey}
                style={{ paddingRight: '42px' }} />
              <button onClick={() => setShowPw(!showPw)}
                style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}>
                {showPw ? <EyeOff size={15} /> : <Eye size={15} />}
              </button>
            </div>
          </div>

          {error && (
            <div style={{ background: 'var(--danger-dim)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: 'var(--radius-sm)', padding: '10px 12px', marginBottom: '14px', fontSize: '13px', color: 'var(--danger)' }}>
              {error}
            </div>
          )}

          <button className="btn btn-primary" style={{ width: '100%', padding: '12px' }} onClick={handleSubmit} disabled={loading}>
            {loading ? <><div className="spinner" style={{ width: '15px', height: '15px' }} /> {mode === 'login' ? 'Signing in…' : 'Creating account…'}</> : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>

          {/* Demo hint */}
          <div style={{ marginTop: '16px', padding: '12px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-sm)', fontSize: '12px', color: 'var(--text-muted)' }}>
            <strong style={{ color: 'var(--text-secondary)' }}>Demo credentials:</strong><br />
            admin@techflow.com / demo1234
          </div>
        </div>
      </div>
    </div>
  );
}
