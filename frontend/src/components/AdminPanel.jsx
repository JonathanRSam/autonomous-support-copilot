/**
 * components/AdminPanel.jsx
 * ──────────────────────────
 * Shell component for the admin dashboard.
 * Composes Sidebar + all tab views (overview, conversations, KB, analytics, settings).
 */
import React, { useState, useEffect } from 'react';
import Sidebar from './Sidebar';
import KnowledgeBaseUploader from './KnowledgeBaseUploader';
import AnalyticsDashboard from './AnalyticsDashboard';
import ConfigSettings from './ConfigSettings';
import { adminApi } from '../services/api';
import { MessageSquare, ExternalLink, RefreshCw } from 'lucide-react';

// ── Overview Tab ────────────────────────────────────────────────────────────

function OverviewTab({ token, companyId, companyName }) {
  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);

  function load() {
    setLoading(true);
    adminApi.getConversations(token)
      .then(d => setConversations(d.conversations || []))
      .catch(console.error)
      .finally(() => setLoading(false));
  }

  useEffect(() => { load(); }, [token]);

  const STATUS_BADGE = {
    active:    { cls: 'badge-info',    label: 'Active'    },
    resolved:  { cls: 'badge-success', label: 'Resolved'  },
    escalated: { cls: 'badge-warning', label: 'Escalated' },
  };

  return (
    <div style={{ padding: '28px', overflowY: 'auto', height: '100%' }}>
      <div style={{ maxWidth: '900px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px' }}>
          <div>
            <h2 style={{ fontSize: '20px', fontWeight: 700, marginBottom: '4px' }}>Welcome back, {companyName} 👋</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px' }}>
              Company ID: <code style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', background: 'var(--bg-elevated)', padding: '2px 6px', borderRadius: '4px' }}>{companyId}</code>
              <span style={{ marginLeft: '10px' }}>
                · Chat widget: <a href={`/?company_id=${companyId}`} target="_blank" rel="noreferrer"
                  style={{ color: 'var(--accent)', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                  Open <ExternalLink size={11} />
                </a>
              </span>
            </p>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={load}>
            <RefreshCw size={13} /> Refresh
          </button>
        </div>

        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 'var(--radius-lg)', overflow: 'hidden' }}>
          <div style={{ padding: '14px 20px', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <MessageSquare size={15} color="var(--accent)" />
            <span style={{ fontWeight: 600, fontSize: '13.5px' }}>Recent Conversations</span>
          </div>

          {loading ? (
            <div style={{ padding: '32px', textAlign: 'center' }}><div className="spinner" style={{ margin: '0 auto' }} /></div>
          ) : conversations.length === 0 ? (
            <div style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '13.5px' }}>
              No conversations yet. Share your chat widget to start receiving messages.
            </div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Session</th>
                    <th>Status</th>
                    <th>Messages</th>
                    <th>Customer</th>
                    <th>Started</th>
                  </tr>
                </thead>
                <tbody>
                  {conversations.map(c => {
                    const s = STATUS_BADGE[c.status] || STATUS_BADGE.active;
                    return (
                      <tr key={c.id}>
                        <td>
                          <code style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', color: 'var(--text-muted)' }}>
                            {c.session_id.slice(0, 12)}…
                          </code>
                        </td>
                        <td><span className={`badge ${s.cls}`}>{s.label}</span></td>
                        <td><span style={{ color: 'var(--text-secondary)' }}>{c.message_count}</span></td>
                        <td><span style={{ color: 'var(--text-secondary)', fontSize: '12.5px' }}>{c.customer_email || '—'}</span></td>
                        <td><span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{c.created_at ? new Date(c.created_at).toLocaleDateString() : '—'}</span></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ── AdminPanel Shell ────────────────────────────────────────────────────────

export default function AdminPanel({ token, companyId, companyName, onLogout }) {
  const [tab, setTab] = useState('overview');

  const renderTab = () => {
    switch (tab) {
      case 'overview':      return <OverviewTab token={token} companyId={companyId} companyName={companyName} />;
      case 'knowledge':     return <KnowledgeBaseUploader token={token} />;
      case 'analytics':     return <AnalyticsDashboard token={token} />;
      case 'settings':      return <ConfigSettings token={token} companyId={companyId} />;
      case 'conversations': return <OverviewTab token={token} companyId={companyId} companyName={companyName} />;
      default:              return null;
    }
  };

  return (
    <div style={{ display: 'flex', height: '100%', overflow: 'hidden' }}>
      <Sidebar
        activeTab={tab}
        onTabChange={setTab}
        companyName={companyName}
        onLogout={onLogout}
      />
      <main style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
        {renderTab()}
      </main>
    </div>
  );
}
