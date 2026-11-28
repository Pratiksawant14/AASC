/* eslint-disable @typescript-eslint/no-explicit-any */
export const API_BASE = 'http://localhost:8000/api';

export async function fetchMetrics() {
  const res = await fetch(`${API_BASE}/dashboard/metrics`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch metrics');
  return res.json();
}

export async function fetchActivity() {
  const res = await fetch(`${API_BASE}/dashboard/activity`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch activity');
  return res.json();
}

export async function fetchSuppliers() {
  const res = await fetch(`${API_BASE}/supply-chain/suppliers`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch suppliers');
  return res.json();
}

export async function fetchInventory() {
  const res = await fetch(`${API_BASE}/supply-chain/inventory`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch inventory');
  return res.json();
}

export async function fetchExceptions() {
  const res = await fetch(`${API_BASE}/exceptions`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch exceptions');
  return res.json();
}

export async function fetchException(id: string) {
  const res = await fetch(`${API_BASE}/exceptions/${id}`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch exception');
  return res.json();
}

export async function createSupplierDelayException(data: any) {
  const res = await fetch(`${API_BASE}/exceptions/supplier-delay`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to create exception');
  return res.json();
}

export async function fetchExceptionContext(id: string) {
  const res = await fetch(`${API_BASE}/exceptions/${id}/context`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch context');
  return res.json();
}

export async function analyzeExceptionImpact(id: string) {
  const res = await fetch(`${API_BASE}/exceptions/${id}/analyze-impact`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  });
  if (!res.ok) throw new Error('Failed to analyze impact');
  return res.json();
}

export async function generateRecoveryOptions(id: string) {
  const res = await fetch(`${API_BASE}/exceptions/${id}/recovery-options`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  });
  if (!res.ok) throw new Error('Failed to generate options');
  return res.json();
}

export async function approveRecoveryOption(id: string, optionId: string, decisionSummary?: string) {
  const res = await fetch(`${API_BASE}/exceptions/${id}/approve-recovery`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ option_id: optionId, decision_summary: decisionSummary })
  });
  if (!res.ok) throw new Error('Failed to approve recovery option');
  return res.json();
}

export async function fetchAuditHistory(id: string) {
  const res = await fetch(`${API_BASE}/exceptions/${id}/audit-history`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch audit history');
  return res.json();
}
