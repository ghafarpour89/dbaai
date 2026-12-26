export type UserRole = 'public' | 'product_team' | 'executive_only';
export type LlmMode = 'extractive_offline' | 'economy_api' | 'premium_api';

export interface CitationItem {
  chunk_id: string;
  doc_id: string;
  title: string;
  version: string;
  effective_date: string;
  section: string;
  chunk_type: string;
  source_type: 'PUBLIC_REAL' | 'SYNTHETIC';
  access_level: UserRole;
  quote: string;
  bm25_score: number;
  dense_score: number;
  rrf_score: number;
  evidence_confidence: number;
}

export interface AnalyticsPayload {
  operation: string;
  formula_fa: string;
  metrics: Record<string, unknown>;
  columns: { key: string; label: string }[];
  rows: Record<string, unknown>[];
  source_type: 'SYNTHETIC';
}

export interface MetricsPayload {
  latency_ms: number;
  provider: string;
  model_name: string;
  fallback_used: boolean;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: number;
  persian_quality_score: number;
  persian_quality_issues: string[];
  evidence_confidence: number;
}

export interface QueryResponse {
  query_id: string;
  query: string;
  user_role: UserRole;
  route: string;
  status: 'answered' | 'abstained' | 'rbac_denied';
  answer: string;
  source_types: string[];
  contains_synthetic: boolean;
  synthetic_disclaimer?: string | null;
  citations: CitationItem[];
  analytics?: AnalyticsPayload | null;
  metrics: MetricsPayload;
}

export interface HealthInfo {
  status: string;
  version: string;
  deployment_mode: string;
  documents_count: number;
  chunks_count: number;
  benchmark_funds_count: number;
  live_llm_configured: boolean;
}

export interface DocumentSummary {
  doc_id: string;
  title: string;
  version: string;
  effective_date: string;
  source_type: 'PUBLIC_REAL' | 'SYNTHETIC';
  access_level: UserRole;
  source_ref: string;
  chunk_count: number;
  chunks: { chunk_id: string; section: string; chunk_type: string; text: string }[];
}

export interface EvalRunMetrics {
  version_tag: string;
  llm_mode: string;
  n_questions: number;
  recall_at_5: number;
  mrr: number;
  citation_faithfulness_pct: number;
  numerical_accuracy_pct: number;
  abstention_accuracy_pct: number;
  rbac_leak_rate_pct: number;
  critical_error_rate_pct: number;
  persian_quality_avg: number;
  latency_p50_ms: number;
  latency_p95_ms: number;
  avg_tokens: number;
  total_cost_usd: number;
  category_pass_rate_pct: Record<string, number>;
  failure_counts: Record<string, number>;
}

export interface EvalSummaryResponse {
  available: boolean;
  locked_sha256_verified: boolean;
  locked_sha256: string;
  generated_at_utc?: string;
  n_locked_questions?: number;
  live_llm_status?: string;
  runs?: Record<string, EvalRunMetrics>;
}

export interface AuditLogItem {
  id: number;
  query_id: string;
  created_at: string;
  user_role: UserRole;
  query_text: string;
  route: string;
  status: string;
  provider: string;
  model_name: string;
  latency_ms: number;
  citations_count: number;
  persian_quality_score: number;
  hitl_status: string;
  hitl_error_category?: string | null;
  hitl_comment?: string | null;
  source_types: string[];
}
