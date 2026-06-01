const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export type AppMode = 'secure' | 'training';

export function getApiPrefix(mode: AppMode): string {
  return mode === 'secure' ? '/api/v1/secure' : '/api/v1/training';
}

export function getToken(): string | null {
  return localStorage.getItem('cyberverse_token');
}

export function setToken(token: string): void {
  localStorage.setItem('cyberverse_token', token);
}

export function clearToken(): void {
  localStorage.removeItem('cyberverse_token');
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  auth = true
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };

  if (auth) {
    const token = getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    const message = Array.isArray(detail)
      ? detail.map((d: { msg?: string }) => d.msg).join(', ')
      : typeof detail === 'string'
        ? detail
        : err.error || 'Request failed';
    throw new Error(message);
  }

  return res.json();
}

export const api = {
  // Auth
  signup: (data: object, mode: AppMode) =>
    request(`${getApiPrefix(mode)}/auth/signup`, { method: 'POST', body: JSON.stringify(data) }, false),

  login: (data: object, mode: AppMode) =>
    request<{ access_token: string; refresh_token: string }>(
      `${getApiPrefix(mode)}/auth/login`,
      { method: 'POST', body: JSON.stringify(data) },
      false
    ),

  logout: (mode: AppMode) =>
    request(`${getApiPrefix(mode)}/auth/logout`, { method: 'POST' }),

  getMe: (mode: AppMode) =>
    request<{
      id: string; email: string; username: string; role: string;
      mfa_enabled: boolean; full_name: string | null;
    }>(`${getApiPrefix(mode)}/auth/me`),

  // Notes
  getNotes: (mode: AppMode) =>
    request<Array<{ id: string; title: string; content: string; is_private: boolean }>>(
      `${getApiPrefix(mode)}/notes`
    ),

  createNote: (data: object, mode: AppMode) =>
    request(`${getApiPrefix(mode)}/notes`, { method: 'POST', body: JSON.stringify(data) }),

  // Files
  uploadFile: async (file: File, mode: AppMode) => {
    const form = new FormData();
    form.append('file', file);
    const token = getToken();
    const res = await fetch(`${API_URL}${getApiPrefix(mode)}/files/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    });
    if (!res.ok) throw new Error('Upload failed');
    return res.json();
  },

  // Monitoring
  getDashboard: () =>
    request<{
      total_events: number;
      auth_failures_24h: number;
      security_alerts_24h: number;
      recent_events: Array<{ event_type: string; severity: string; created_at: string }>;
    }>('/api/v1/secure/monitoring/dashboard'),

  // Labs
  getAILabs: () => request<Array<{ id: string; title: string; concept: string; difficulty: string }>>('/api/v1/ai-security/labs'),
  getAgenticLabs: () => request<Array<{ id: string; title: string; severity: string }>>('/api/v1/agentic-security/labs'),

  // RAG
  ragUpload: async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    const token = getToken();
    const res = await fetch(`${API_URL}/api/v1/secure/rag/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(typeof err.detail === 'string' ? err.detail : 'Upload failed');
    }
    return res.json() as Promise<{
      document_id: string;
      filename: string;
      chunk_count: number;
      message: string;
    }>;
  },

  ragQuery: (question: string, mode: AppMode, collectionName?: string) =>
    request<{ answer: string; sources?: string[]; vulnerabilities?: string[] }>(
      `${getApiPrefix(mode)}/rag/query`,
      {
        method: 'POST',
        body: JSON.stringify({
          question,
          ...(collectionName ? { collection_name: collectionName } : {}),
        }),
      }
    ),

  ragQueryTraining: (data: {
    question: string;
    system_prompt?: string;
    include_all_users?: boolean;
  }) =>
    request<{
      answer: string;
      vulnerabilities: string[];
      injection_examples: string[];
    }>('/api/v1/training/rag/query', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  ragPoisonDemo: () =>
    request<{
      poisoned_document: string;
      attack_vector: string;
      impact: string;
      defenses: string[];
    }>('/api/v1/training/rag/poison?content=demo', { method: 'POST' }, false),

  // GraphQL
  graphql: (query: string, mode: AppMode) => {
    const path = mode === 'secure' ? '/api/v1/graphql/secure' : '/api/v1/graphql/training';
    return request<{ data?: unknown; errors?: Array<{ message: string }> }>(path, {
      method: 'POST',
      body: JSON.stringify({ query }),
    });
  },

  // Agents
  runAgent: (task: string) =>
    request<{ task_id: string; status: string; result: Record<string, string>; steps: Array<{ agent: string; action: string }> }>(
      '/api/v1/secure/agents/run',
      { method: 'POST', body: JSON.stringify({ task }) }
    ),

  // Health
  health: () => request<{ status: string; training_allowed?: boolean }>('/health'),
};
