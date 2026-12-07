const API_BASE = '/api';

export function getToken() {
  return localStorage.getItem('crypto_agent_token') || '';
}

export function setToken(token) {
  if (token) {
    localStorage.setItem('crypto_agent_token', token);
  } else {
    localStorage.removeItem('crypto_agent_token');
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  health: () => request('/health'),
  register: (payload) =>
    request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) =>
    request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/auth/me'),

  analyze: (query) =>
    request('/analyze', { method: 'POST', body: JSON.stringify({ query }) }),
  getReports: () => request('/reports'),
  getReport: (id) => request(`/reports/${id}`),
  deleteReport: (id) => request(`/reports/${id}`, { method: 'DELETE' }),

  getRagDocs: () => request('/rag/documents'),
  addRagDoc: (payload) =>
    request('/rag/documents', { method: 'POST', body: JSON.stringify(payload) }),
  uploadRagFile: (file, symbol) => {
    const form = new FormData();
    form.append('file', file);
    if (symbol) form.append('symbol', symbol);
    return request('/rag/upload', { method: 'POST', body: form });
  },
  deleteRagDoc: (id) => request(`/rag/documents/${id}`, { method: 'DELETE' }),
  askRag: (question, symbol) =>
    request('/rag/ask', {
      method: 'POST',
      body: JSON.stringify({ question, symbol: symbol || null }),
    }),
};
