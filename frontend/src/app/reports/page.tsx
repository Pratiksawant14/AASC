/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchAnalytics } from '@/lib/api';

export default function ReportsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics().then(setData).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Reports &amp; Analytics...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Reports &amp; Analytics</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Product profitability, margin per SKU, stock valuation, and collection performance.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Total Stock Valuation</div>
          <div className="text-2xl font-bold text-ink mt-1">₹{data.total_inventory_value.toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Total Billed (Incl. GST)</div>
          <div className="text-2xl font-bold text-[#5B4FD6] mt-1">₹{data.total_billed.toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Cash Collected</div>
          <div className="text-2xl font-bold text-emerald-700 mt-1">₹{data.collected.toLocaleString()}</div>
        </div>
      </div>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
            <tr>
              <th className="px-6 py-3.5">SKU</th>
              <th className="px-6 py-3.5">Product</th>
              <th className="px-6 py-3.5">Category</th>
              <th className="px-6 py-3.5">Stock Units</th>
              <th className="px-6 py-3.5">Stock Value</th>
              <th className="px-6 py-3.5">Margin %</th>
              <th className="px-6 py-3.5">Movement</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F2EDE1]">
            {data.sku_metrics.map((s: any) => (
              <tr key={s.sku}>
                <td className="px-6 py-4 font-mono text-xs">{s.sku}</td>
                <td className="px-6 py-4 font-semibold text-ink">{s.name}</td>
                <td className="px-6 py-4 text-[#6B6657]">{s.category} ({s.brand})</td>
                <td className="px-6 py-4">{s.stock_units}</td>
                <td className="px-6 py-4 font-medium">₹{s.stock_value.toLocaleString()}</td>
                <td className="px-6 py-4 text-emerald-700 font-semibold">{s.margin_pct}%</td>
                <td className="px-6 py-4">
                  <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${s.is_dead_stock ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'}`}>
                    {s.is_dead_stock ? 'Dead Stock' : 'Active'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
