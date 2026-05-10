/**
 * services/api.js
 * ───────────────
 * All HTTP communication with the FastAPI backend lives here.
 * The base URL is read from the VITE_API_URL env variable so it
 * works locally (proxied by Vite) and in production (Railway URL).
 */

const BASE = import.meta.env.VITE_API_URL || '';

async function request(path, options = {}) {
  const url = `${BASE}${path}`;
  const headers = { 'Content-Type': 'application/json', ...options.headers };

  const res = await fetch(url, { ...options, headers });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }

  return res.json();
}

function authHeaders(token) {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

// ─────────────────────────────────────────────────────────────
// Chat API
// ─────────────────────────────────────────────────────────────
export const chatApi = {
  sendMessage: (sessionId, companyId, message, customerEmail = null) =>
    request('/api/chat/message', {
      method: 'POST',
      body: JSON.stringify({
        session_id: sessionId,
        company_id: companyId,
        message,
        customer_email: customerEmail,
      }),
    }),

  submitFeedback: (sessionId, messageId, rating, comment = null) =>
    request('/api/chat/feedback', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, message_id: messageId, rating, comment }),
    }),

  getHistory: (sessionId) =>
    request(`/api/chat/history/${sessionId}`),
};

// ─────────────────────────────────────────────────────────────
// Admin API
// ─────────────────────────────────────────────────────────────
export const adminApi = {
  register: (companyName, email, password) =>
    request('/api/admin/register', {
      method: 'POST',
      body: JSON.stringify({ company_name: companyName, email, password }),
    }),

  login: (email, password) =>
    request('/api/admin/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  getConfig: (token) =>
    request('/api/admin/config', { headers: authHeaders(token) }),

  updateConfig: (token, data) =>
    request('/api/admin/config', {
      method: 'PUT',
      headers: authHeaders(token),
      body: JSON.stringify(data),
    }),

  // File upload uses FormData, not JSON
  uploadDocument: async (token, file) => {
    const form = new FormData();
    form.append('file', file);
    const res = await fetch(`${BASE}/api/admin/documents`, {
      method: 'POST',
      headers: authHeaders(token),
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  },

  getDocuments: (token) =>
    request('/api/admin/documents', { headers: authHeaders(token) }),

  deleteDocument: (token, docId) =>
    request(`/api/admin/documents/${docId}`, {
      method: 'DELETE',
      headers: authHeaders(token),
    }),

  getConversations: (token, page = 1, statusFilter = null) => {
    const params = new URLSearchParams({ page, page_size: 20 });
    if (statusFilter) params.set('status_filter', statusFilter);
    return request(`/api/admin/conversations?${params}`, { headers: authHeaders(token) });
  },

  getConversationMessages: (token, convId) =>
    request(`/api/admin/conversations/${convId}/messages`, { headers: authHeaders(token) }),

  getWidgetSnippet: (token, frontendUrl) => {
    const params = new URLSearchParams({ frontend_url: frontendUrl });
    return request(`/api/admin/widget-snippet?${params}`, { headers: authHeaders(token) });
  },
};

// ─────────────────────────────────────────────────────────────
// Analytics API
// ─────────────────────────────────────────────────────────────
export const analyticsApi = {
  getFull: (token) =>
    request('/api/analytics/full', { headers: authHeaders(token) }),

  getOverview: (token) =>
    request('/api/analytics/overview', { headers: authHeaders(token) }),

  getVolume: (token, days = 30) =>
    request(`/api/analytics/volume?days=${days}`, { headers: authHeaders(token) }),

  getDocumentPerformance: (token) =>
    request('/api/analytics/documents', { headers: authHeaders(token) }),
};
