/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchAnalytics, fetchFinanceOverview } from '@/lib/api';

export default function WorkingCapitalPage() {
  const [analytics, setAnalytics] = useState<any>(null);
  const [finance, setFinance] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([fetchAnalytics(), fetchFinanceOverview()])
      .then(([a, f]) => { setAnalytics(a); setFinance(f); })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Working Capital Optimization...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Working Capital Optimization</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Identify tied-up capital in dead stock, overdue receivables, and inventory buffers.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Net Working Capital</div>
          <div className="text-3xl font-bold text-ink mt-2">₹{finance.working_capital.toLocaleString()}</div>
          <p className="text-xs text-[#6B6657] mt-2">Cash + Receivables minus Payables</p>
        </div>
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Capital Locked in Dead Stock</div>
          <div className="text-3xl font-bold text-red-600 mt-2">₹{analytics.dead_stock_value.toLocaleString()}</div>
          <p className="text-xs text-[#6B6657] mt-2">Non-moving SKUs eligible for promotional clearance</p>
        </div>
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Receivable Collection Rate</div>
          <div className="text-3xl font-bold text-[#5B4FD6] mt-2">
            {analytics.total_billed > 0 ? Math.round((analytics.collected / analytics.total_billed) * 100) : 0}%
          </div>
          <p className="text-xs text-[#6B6657] mt-2">Collected vs total billed wholesale invoices</p>
        </div>
      </div>
    </div>
  );
}
