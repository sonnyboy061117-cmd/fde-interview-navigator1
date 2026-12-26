import type { AgentRun, CaseSummary, Confirmation, Health, Replay, TraceEvent, TriageResponse } from './types';

interface Envelope<T> {
  ok: boolean;
  data: T | null;
  error: { code: string; msg: string } | null;
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  });
  const body = await response.json() as Envelope<T>;
  if (!response.ok || !body.ok || body.data === null) {
    throw new Error(body.error?.msg || `请求失败（${response.status}）`);
  }
  return body.data;
}

export const api = {
  health: () => request<Health>('/api/health'),
  cases: () => request<CaseSummary[]>('/api/cases'),
  triage: (caseId: string, query: string) => request<TriageResponse>('/api/agent/triage', {
    method: 'POST',
    body: JSON.stringify({ case_id: caseId, query }),
  }),
  trace: (runId: string) => request<TraceEvent[]>(`/api/runs/${runId}`),
  replay: (runId: string) => request<Replay>(`/api/runs/${runId}/replay`, { method: 'POST' }),
  confirm: (runId: string, approved: boolean, reviewer: string, note: string) => request<Confirmation>('/api/confirmations', {
    method: 'POST',
    body: JSON.stringify({ run_id: runId, approved, reviewer, note }),
  }),
};

export type { AgentRun };
