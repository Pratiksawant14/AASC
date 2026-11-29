/* eslint-disable @typescript-eslint/no-explicit-any */
export const API_BASE = 'http://localhost:8000/api';

function authHeaders(): Record<string, string> {
  if (typeof window === 'undefined') return {};
  const token = localStorage.getItem('auth_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function apiFetch(path: string, options: RequestInit = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    cache: 'no-store',
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...authHeaders(),
      ...options.headers,
    },
  });
  return res;
}

export async function fetchMetrics() {
  const res = await apiFetch('/dashboard/metrics');
  if (!res.ok) throw new Error('Failed to fetch metrics');
  return res.json();
}

export async function fetchActivity() {
  const res = await apiFetch('/dashboard/activity');
  if (!res.ok) throw new Error('Failed to fetch activity');
  return res.json();
}

export async function fetchSuppliers() {
  const res = await apiFetch('/supply-chain/suppliers');
  if (!res.ok) throw new Error('Failed to fetch suppliers');
  return res.json();
}

export async function fetchInventory() {
  const res = await apiFetch('/supply-chain/inventory');
  if (!res.ok) throw new Error('Failed to fetch inventory');
  return res.json();
}

export async function fetchExceptions() {
  const res = await apiFetch('/exceptions');
  if (!res.ok) throw new Error('Failed to fetch exceptions');
  return res.json();
}

export async function fetchException(id: string) {
  const res = await apiFetch(`/exceptions/${id}`);
  if (!res.ok) throw new Error('Failed to fetch exception');
  return res.json();
}

export async function createSupplierDelayException(data: any) {
  const res = await apiFetch('/exceptions/supplier-delay', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to create exception');
  return res.json();
}

export async function fetchExceptionContext(id: string) {
  const res = await apiFetch(`/exceptions/${id}/context`);
  if (!res.ok) throw new Error('Failed to fetch context');
  return res.json();
}

export async function fetchImpactAnalysis(id: string) {
  const res = await apiFetch(`/exceptions/${id}/impact-analysis`);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error('Failed to fetch impact analysis');
  return res.json();
}

export async function analyzeExceptionImpact(id: string) {
  const res = await apiFetch(`/exceptions/${id}/analyze-impact`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to analyze impact');
  return res.json();
}

export async function generateRecoveryOptions(id: string) {
  const res = await apiFetch(`/exceptions/${id}/recovery-options`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to generate options');
  return res.json();
}

export async function approveRecoveryOption(id: string, optionId: string, decisionSummary?: string) {
  const res = await apiFetch(`/exceptions/${id}/approve-recovery`, {
    method: 'POST',
    body: JSON.stringify({ option_id: optionId, decision_summary: decisionSummary }),
  });
  if (!res.ok) throw new Error('Failed to approve recovery option');
  return res.json();
}

export async function rejectRecoveryOption(id: string, rejectionReason: string) {
  const res = await apiFetch(`/exceptions/${id}/reject-recovery`, {
    method: 'POST',
    body: JSON.stringify({ rejection_reason: rejectionReason }),
  });
  if (!res.ok) throw new Error('Failed to reject recovery option');
  return res.json();
}

export async function fetchAuditHistory(id: string) {
  const res = await apiFetch(`/exceptions/${id}/audit-history`);
  if (!res.ok) throw new Error('Failed to fetch audit history');
  return res.json();
}

export async function fetchAgentExecutionTrace(id: string) {
  const res = await apiFetch(`/exceptions/${id}/agent-trace`);
  if (!res.ok) throw new Error('Failed to fetch agent execution trace');
  return res.json();
}

export async function fetchMe() {
  const res = await apiFetch('/auth/me');
  if (!res.ok) throw new Error('Failed to fetch current user');
  return res.json();
}
