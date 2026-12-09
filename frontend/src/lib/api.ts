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

// --- Wholesale ERP APIs ---

export async function fetchMaterials() {
  const res = await apiFetch('/erp/materials');
  if (!res.ok) throw new Error('Failed to fetch materials');
  return res.json();
}

export async function fetchWarehousesData() {
  const res = await apiFetch('/erp/warehouses');
  if (!res.ok) throw new Error('Failed to fetch warehouses');
  return res.json();
}

export async function createStockTransfer(data: {
  material_id: string;
  from_warehouse_id: string;
  to_warehouse_id: string;
  quantity: number;
}) {
  const res = await apiFetch('/erp/warehouses/transfers', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to create stock transfer');
  }
  return res.json();
}

export async function fetchSalesOrders() {
  const res = await apiFetch('/erp/sales/orders');
  if (!res.ok) throw new Error('Failed to fetch sales orders');
  return res.json();
}

export async function createSalesOrder(data: {
  customer_id: string;
  warehouse_id: string;
  items: { material_id: string; quantity: number }[];
  discount_pct?: number;
}) {
  const res = await apiFetch('/erp/sales/orders', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to create sales order');
  }
  return res.json();
}

export async function fetchProcurementData() {
  const res = await apiFetch('/erp/procurement');
  if (!res.ok) throw new Error('Failed to fetch procurement data');
  return res.json();
}

export async function createPurchaseOrder(data: {
  supplier_id: string;
  material_id: string;
  quantity: number;
}) {
  const res = await apiFetch('/erp/procurement/orders', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to create purchase order');
  }
  return res.json();
}

export async function receiveGrn(data: {
  purchase_order_id: string;
  warehouse_id: string;
  received_qty: number;
}) {
  const res = await apiFetch('/erp/procurement/grn', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to record GRN');
  }
  return res.json();
}

export async function fetchCustomers() {
  const res = await apiFetch('/erp/customers');
  if (!res.ok) throw new Error('Failed to fetch customers');
  return res.json();
}

export async function fetchDeliveries() {
  const res = await apiFetch('/erp/logistics/deliveries');
  if (!res.ok) throw new Error('Failed to fetch deliveries');
  return res.json();
}

export async function updateDeliveryStatus(id: string, status: string) {
  const res = await apiFetch(`/erp/logistics/deliveries/${id}/status`, {
    method: 'POST',
    body: JSON.stringify({ status }),
  });
  if (!res.ok) throw new Error('Failed to update delivery status');
  return res.json();
}

export async function fetchFinanceOverview() {
  const res = await apiFetch('/erp/finance/overview');
  if (!res.ok) throw new Error('Failed to fetch finance overview');
  return res.json();
}

export async function payInvoice(invoiceId: string, amount: number) {
  const res = await apiFetch(`/erp/finance/invoices/${invoiceId}/pay`, {
    method: 'POST',
    body: JSON.stringify({ amount }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to record payment');
  }
  return res.json();
}

export async function fetchAnalytics() {
  const res = await apiFetch('/erp/analytics');
  if (!res.ok) throw new Error('Failed to fetch analytics');
  return res.json();
}

export async function fetchNotifications() {
  const res = await apiFetch('/erp/notifications');
  if (!res.ok) throw new Error('Failed to fetch notifications');
  return res.json();
}

export async function markNotificationRead(id: string) {
  const res = await apiFetch(`/erp/notifications/${id}/read`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to mark notification read');
  return res.json();
}

export async function fetchUsers() {
  const res = await apiFetch('/erp/users');
  if (!res.ok) throw new Error('Failed to fetch users');
  return res.json();
}

export async function fetchAuditLogs() {
  const res = await apiFetch('/erp/audit-logs');
  if (!res.ok) throw new Error('Failed to fetch audit logs');
  return res.json();
}

export async function runWatchdogScan() {
  const res = await apiFetch('/erp/watchdog/scan', { method: 'POST' });
  if (!res.ok) throw new Error('Failed to run watchdog scan');
  return res.json();
}

export async function createGeneralException(data: any) {
  const res = await apiFetch('/exceptions/register', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to register exception');
  }
  return res.json();
}

export async function fetchCausalGraph() {
  const res = await apiFetch('/erp/decision-intelligence/causal-graph');
  if (!res.ok) throw new Error('Failed to fetch causal graph');
  return res.json();
}

export async function fetchCashForecast() {
  const res = await apiFetch('/erp/finance/cash-forecast');
  if (!res.ok) throw new Error('Failed to fetch cash forecast');
  return res.json();
}

export async function fetchDecisionPortfolio(conservative: boolean = false) {
  const res = await apiFetch(`/erp/decision-intelligence/portfolio?conservative=${conservative}`);
  if (!res.ok) throw new Error('Failed to fetch decision portfolio');
  return res.json();
}

export async function fetchMe() {
  const res = await apiFetch('/auth/me');
  if (!res.ok) throw new Error('Failed to fetch current user');
  return res.json();
}
