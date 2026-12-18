import type {
  BatchPredictionResponse,
  ChiSquareRow,
  CustomerInput,
  DashboardOverviewResponse,
  ModelPerformanceResponse,
  NumericalComparisonRow,
  PredictionResponse,
  PriorityMatrixRow,
  RetentionSimulationRequest,
  RetentionSimulationResponse,
  SegmentRow,
} from '../types/churn';

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) message = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail);
    } catch {
      // ignore non-json error
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; model_loaded: boolean }>('/api/health'),

  dashboardOverview: (filters: Record<string, string>) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v && v !== 'All') params.set(k, v);
    });
    const qs = params.toString();
    return request<DashboardOverviewResponse>(`/api/dashboard/overview${qs ? `?${qs}` : ''}`);
  },

  analyticsChurn: () =>
    request<{
      chi_square_tests: ChiSquareRow[];
      numerical_comparisons: NumericalComparisonRow[];
      insights: string[];
    }>('/api/analytics/churn'),

  analyticsSegments: () =>
    request<{
      segments: SegmentRow[];
      priority_matrix: PriorityMatrixRow[];
    }>('/api/analytics/segments'),

  analyticsRevenue: () =>
    request<{
      kpis: Record<string, number>;
      exposure_by_segment: SegmentRow[];
    }>('/api/analytics/revenue'),

  customers: (params: Record<string, string | number>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== '' && v !== 'All' && v !== undefined) qs.set(k, String(v));
    });
    return request<{
      total: number;
      page: number;
      page_size: number;
      total_pages: number;
      items: any[];
    }>(`/api/customers?${qs.toString()}`);
  },

  customerDetail: (id: string) => request<Record<string, any>>(`/api/customers/${encodeURIComponent(id)}`),

  predictSingle: (payload: CustomerInput) =>
    request<PredictionResponse>('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  predictBatch: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<BatchPredictionResponse>('/api/predict/batch', {
      method: 'POST',
      body: form,
    });
  },

  predictionHistory: () => request<any[]>('/api/predictions/history'),

  modelsPerformance: () => request<ModelPerformanceResponse>('/api/models/performance'),

  simulateRetention: (payload: RetentionSimulationRequest) =>
    request<RetentionSimulationResponse>('/api/retention/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  simulationHistory: () => request<any[]>('/api/retention/history'),
};
