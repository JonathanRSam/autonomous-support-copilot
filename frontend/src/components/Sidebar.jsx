/**
 * components/Sidebar.jsx
 * ───────────────────────
 * Left-hand admin navigation sidebar.
 */
import React from 'react';
import { LayoutDashboard, Database, Settings, BarChart3, MessageSquare, LogOut, Zap } from 'lucide-react';

const NAV = [
  { id: 'overview',      label: 'Overview',       icon: LayoutDashboard },
  { id: 'conversations', label: 'Conversations',  icon: MessageSquare },
  { id: 'knowledge',     label: 'Knowledge Base', icon: Database },
  { id: 'analytics',     label: 'Analytics',      icon: BarChart3 },
  { id: 'settings',      label: 'Settings',       icon: Settings },
];

export default function Sidebar({ activeTab, onTabChange, companyName, onLogout }) {
  return (
    <aside style={{
      width: '230px', flexShrink: 0, height: '100%',
      background: 'var(--bg-surface)',
      borderRight: '1px solid var(--border)',
      display: 'flex', flexDirection: 'column',
    }}>
      {/* Logo / Brand */}
      <div style={{
        padding: '22px 20px 18px',
        borderBottom: '1px solid var(--border)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '9px', marginBottom: '4px' }}>
          <div style={{
            width: '30px', height: '30px',
            background: 'linear-gradient(135deg, var(--accent), #8B5CF6)',
            borderRadius: '8px', display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <Zap size={14} color="#fff" />
          </div>
          <span style={{ fontWeight: 700, fontSize: '14.5px', color: 'var(--text-primary)' }}>
            Support Copilot
          </span>
        </div>
        <div style={{
          fontSize: '11.5px', color: 'var(--text-muted)',
          paddingLeft: '39px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
        }}>
          {companyName}
        </div>
      </div>

      {/* Navigation */}
      <nav style={{ flex: 1, padding: '10px 10px', display: 'flex', flexDirection: 'column', gap: '2px' }}>
        {NAV.map(({ id, label, icon: Icon }) => {
          const active = activeTab === id;
          return (
            <button
              key={id}
              onClick={() => onTabChange(id)}
              style={{
                display: 'flex', alignItems: 'center', gap: '10px',
                padding: '9px 12px', borderRadius: 'var(--radius-sm)',
                border: 'none', cursor: 'pointer', textAlign: 'left', width: '100%',
                background: active ? 'var(--accent-dim)' : 'transparent',
                color: active ? 'var(--text-accent)' : 'var(--text-secondary)',
                fontFamily: 'var(--font-ui)', fontSize: '13.5px', fontWeight: active ? 600 : 400,
                transition: 'all 0.15s',
              }}
              onMouseEnter={e => { if (!active) { e.currentTarget.style.background = 'var(--bg-hover)'; e.currentTarget.style.color = 'var(--text-primary)'; }}}
              onMouseLeave={e => { if (!active) { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-secondary)'; }}}
            >
              <Icon size={15} />
              {label}
            </button>
          );
        })}
      </nav>

      {/* Logout */}
      <div style={{ padding: '10px', borderTop: '1px solid var(--border)' }}>
        <button
          onClick={onLogout}
          style={{
            display: 'flex', alignItems: 'center', gap: '10px',
            padding: '9px 12px', borderRadius: 'var(--radius-sm)',
            border: 'none', cursor: 'pointer', width: '100%',
            background: 'transparent', color: 'var(--text-muted)',
            fontFamily: 'var(--font-ui)', fontSize: '13px',
            transition: 'all 0.15s',
          }}
          onMouseEnter={e => { e.currentTarget.style.background = 'var(--danger-dim)'; e.currentTarget.style.color = 'var(--danger)'; }}
          onMouseLeave={e => { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-muted)'; }}
        >
          <LogOut size={14} />
          Logout
        </button>
      </div>
    </aside>
  );
}
