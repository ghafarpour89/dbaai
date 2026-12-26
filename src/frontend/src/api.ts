import type {
  AuditLogItem,
  DocumentSummary,
  EvalSummaryResponse,
  HealthInfo,
  LlmMode,
  QueryResponse,
  UserRole,
} from './types';

async function apiJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!resp.ok) {
    let detail = `خطای HTTP ${resp.status}`;
    try {
      const err = await resp.json();
      if (err.detail) detail = err.detail;
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return resp.json() as Promise<T>;
}

export const api = {
  health: () => apiJson<HealthInfo>('/api/health'),
  query: (query: string, user_role: UserRole, llm_mode: LlmMode) =>
    apiJson<QueryResponse>('/api/query', {
      method: 'POST',
      body: JSON.stringify({ query, user_role, llm_mode, top_k: 5 }),
    }),
  documents: (role: UserRole) =>
    apiJson<{ role: UserRole; total_visible: number; total_corpus: number; documents: DocumentSummary[] }>(
      `/api/documents?role=${encodeURIComponent(role)}`
    ),
  benchmark: (role: UserRole) =>
    apiJson<{ table_id: string; source_type: string; disclaimer: string; rows: Record<string, unknown>[] }>(
      `/api/benchmark?role=${encodeURIComponent(role)}`
    ),
  feedback: (query_id: string, hitl_status: 'approved' | 'rejected', error_category?: string, comment?: string) =>
    apiJson<{ ok: boolean; query_id: string; hitl_status: string }>('/api/feedback', {
      method: 'POST',
      body: JSON.stringify({ query_id, hitl_status, error_category, comment }),
    }),
  auditLogs: (limit = 30) => apiJson<{ count: number; logs: AuditLogItem[] }>(`/api/audit-logs?limit=${limit}`),
  evalSummary: () => apiJson<EvalSummaryResponse>('/api/eval/summary'),
  submitUserEval: (payload: Record<string, unknown>) =>
    apiJson<{ ok: boolean; session_id: number }>('/api/user-eval', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listUserEvals: () => apiJson<{ count: number; sessions: Record<string, unknown>[] }>('/api/user-eval'),
};
