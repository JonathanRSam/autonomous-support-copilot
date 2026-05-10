/**
 * components/AnalyticsDashboard.jsx
 * ───────────────────────────────────
 * Displays KPI cards, conversation volume line chart, intent distribution
 * pie chart, and top knowledge-base documents by feedback weight.
 */
import React, { useEffect, useState } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend, BarChart, Bar,
} from 'recharts';
import { analyticsApi } from '../services/api';
import { TrendingUp, MessageSquare, AlertTriangle, ThumbsUp, Database, CheckCircle } from 'lucide-react';

const INTENT_COLORS = {
  billing:            '#F59E0B',
  technical_support:  '#38BDF8',
  account_management: '#A78BFA',
  general_inquiry:    '#6B7280',
  complaint:          '#EF4444',
  feature_request:    '#10B981',
  escalation_request: '#F97316',
};
const DEFAULT_COLOR = '#6366F1';

function StatCard({ icon: Icon, label, value, sub, color = 'var(--accent)' }) {
  return (
    <div className="stat-card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div className="stat-label">{label}</div>
          <div className="stat-value">{value}</div>
          {sub && <div className="stat-sub" style={{ marginTop: '4px' }}>{sub}</div>}
        </div>
        <div style={{
          width: '36px', height: '36px', borderRadius: 'var(--radius-sm)',
          background: `${color}22`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
        }}>
          <Icon size={16} color={color} />
        </div>
      </div>
    </div>
  );
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: 'var(--bg-card)', border: '1px solid var(--border)',
      borderRadius: 'var(--radius-sm)', padding: '10px 14px', fontSize: '12.5px',
    }}>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '5px' }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color, margin: '2px 0' }}>
          {p.name}: <strong>{p.value}</strong>
        </p>
      ))}
    </div>
  );
};

export default function AnalyticsDashboard({ token }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsApi.getFull(token)
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [token]);

  if (loading) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
        <div style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>
          <div className="spinner" style={{ width: '32px', height: '32px', margin: '0 auto 12px' }} />
          Loading analytics…
        </div>
      </div>
    );
  }

  if (!data) return <div style={{ padding: '28px', color: 'var(--danger)' }}>Failed to load analytics.</div>;

  const { overview, intent_distribution, daily_volume, top_documents } = data;
  const resolutionPct = `${(overview.resolution_rate * 100).toFixed(1)}%`;
  const feedbackPct = `${(overview.positive_feedback_rate * 100).toFixed(1)}%`;

  return (
    <div style={{ padding: '28px', overflowY: 'auto', height: '100%' }}>
      <div style={{ maxWidth: '960px' }}>
        <h2 style={{ fontSize: '20px', fontWeight: 700, marginBottom: '6px' }}>Analytics</h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px', marginBottom: '24px' }}>
          Performance metrics and insights for your AI support agent.
        </p>

        {/* KPI Cards */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))', gap: '12px', marginBottom: '28px' }}>
          <StatCard icon={MessageSquare}   label="Conversations"    value={overview.total_conversations.toLocaleString()} color="var(--accent)" />
          <StatCard icon={CheckCircle}     label="Resolution Rate"  value={resolutionPct}   sub={`${overview.resolved_count} resolved`} color="var(--success)" />
          <StatCard icon={AlertTriangle}   label="Escalations"      value={overview.escalated_count.toLocaleString()} sub="to human agents" color="var(--warning)" />
          <StatCard icon={ThumbsUp}        label="Positive Feedback" value={feedbackPct}    sub="of rated responses" color="#A78BFA" />
          <StatCard icon={Database}        label="KB Chunks"         value={overview.knowledge_base_chunks.toLocaleString()} sub="indexed" color="var(--info)" />
          <StatCard icon={TrendingUp}      label="Avg Messages"      value={overview.avg_messages_per_session.toFixed(1)} sub="per session" color="#F59E0B" />
        </div>

        {/* Volume Chart */}
        <div className="card" style={{ marginBottom: '20px' }}>
          <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '18px' }}>
            Conversation Volume — Last 30 Days
          </h3>
          <ResponsiveContainer width="100%" height={210}>
            <LineChart data={daily_volume.slice(-30)} margin={{ top: 4, right: 8, bottom: 0, left: -20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
              <XAxis dataKey="date" tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
                tickFormatter={d => d.slice(5)} interval={4} />
              <YAxis tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
              <Tooltip content={<CustomTooltip />} />
              <Line type="monotone" dataKey="conversations" stroke="var(--accent)" strokeWidth={2}
                dot={false} name="Conversations" />
              <Line type="monotone" dataKey="escalations" stroke="var(--warning)" strokeWidth={2}
                dot={false} name="Escalations" strokeDasharray="4 2" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '20px' }}>
          {/* Intent Distribution */}
          <div className="card">
            <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '16px' }}>Intent Distribution</h3>
            {intent_distribution.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>No data yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={intent_distribution} dataKey="count" nameKey="intent"
                    cx="50%" cy="50%" outerRadius={75} paddingAngle={2}>
                    {intent_distribution.map((entry) => (
                      <Cell key={entry.intent} fill={INTENT_COLORS[entry.intent] || DEFAULT_COLOR} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(val, name) => [`${val} (${intent_distribution.find(i => i.intent === name)?.percentage}%)`, name.replace('_', ' ')]}
                    contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '12px' }}
                  />
                  <Legend
                    formatter={(v) => <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>{v.replace(/_/g, ' ')}</span>}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Top Documents */}
          <div className="card">
            <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '16px' }}>
              Knowledge Base Performance
              <span style={{ fontWeight: 400, color: 'var(--text-muted)', fontSize: '11.5px', marginLeft: '6px' }}>
                (by avg. feedback weight)
              </span>
            </h3>
            {top_documents.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>No feedback data yet.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {top_documents.slice(0, 5).map((doc, i) => (
                  <div key={doc.document_id}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <span style={{ fontSize: '12px', color: 'var(--text-secondary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '70%' }}>
                        {doc.filename}
                      </span>
                      <span style={{ fontSize: '11.5px', color: doc.avg_weight >= 1.0 ? 'var(--success)' : 'var(--warning)', fontWeight: 600 }}>
                        {doc.avg_weight.toFixed(2)}×
                      </span>
                    </div>
                    <div style={{ height: '5px', background: 'var(--bg-elevated)', borderRadius: '99px', overflow: 'hidden' }}>
                      <div style={{
                        height: '100%', borderRadius: '99px',
                        background: `linear-gradient(90deg, var(--accent), #8B5CF6)`,
                        width: `${Math.min(doc.avg_weight / 2 * 100, 100)}%`,
                        transition: 'width 0.5s ease',
                      }} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
