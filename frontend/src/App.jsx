/**
 * App.jsx
 * ────────
 * Root component. Routes between two views:
 *   /           → Customer chat widget  (company_id from URL param)
 *   /admin      → Admin dashboard
 *
 * The URL ?company_id=N makes the chat widget multi-tenant —
 * one frontend deployment serves all registered companies.
 */
import React, { useState, useEffect } from 'react';
import { Routes, Route, useSearchParams, useNavigate } from 'react-router-dom';
import ChatWindow from './components/ChatWindow';
import AdminPanel from './components/AdminPanel';
import LoginPage from './components/LoginPage';

// ── Customer Chat Route ─────────────────────────────────────────────────────

function CustomerRoute() {
  const [searchParams] = useSearchParams();
  const companyId = parseInt(
    searchParams.get('company_id') ||
    import.meta.env.VITE_DEFAULT_COMPANY_ID ||
    '1'
  );

  return <ChatWindow companyId={companyId} />;
}

// ── Admin Route ─────────────────────────────────────────────────────────────

function AdminRoute() {
  const [token, setToken] = useState(() => localStorage.getItem('admin_token'));
  const [companyId, setCompanyId] = useState(() => {
    const stored = localStorage.getItem('admin_company_id');
    return stored ? parseInt(stored) : null;
  });
  const [companyName, setCompanyName] = useState(
    () => localStorage.getItem('admin_company_name') || ''
  );

  function handleLogin(tok, id, name) {
    setToken(tok);
    setCompanyId(id);
    setCompanyName(name);
  }

  function handleLogout() {
    localStorage.removeItem('admin_token');
    localStorage.removeItem('admin_company_id');
    localStorage.removeItem('admin_company_name');
    setToken(null);
    setCompanyId(null);
    setCompanyName('');
  }

  if (!token) {
    return <LoginPage onLogin={handleLogin} />;
  }

  return (
    <AdminPanel
      token={token}
      companyId={companyId}
      companyName={companyName}
      onLogout={handleLogout}
    />
  );
}

// ── App Shell ───────────────────────────────────────────────────────────────

export default function App() {
  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Routes>
        <Route path="/"       element={<CustomerRoute />} />
        <Route path="/admin"  element={<AdminRoute />} />
        <Route path="/admin/*" element={<AdminRoute />} />
      </Routes>
    </div>
  );
}
