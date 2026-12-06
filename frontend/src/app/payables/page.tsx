/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchFinanceOverview } from '@/lib/api';

export default function PayablesPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchFinanceOverview().then(setData).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Payables...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Accounts Payable</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Pending supplier payments and OEM credit terms.</p>
      </div>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
            <tr>
              <th className="px-6 py-3.5">Supplier ID</th>
              <th className="px-6 py-3.5">Supplier Name</th>
              <th className="px-6 py-3.5">Credit Terms</th>
              <th className="px-6 py-3.5">Outstanding Payable</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F2EDE1]">
            {data?.payables?.map((p: any) => (
              <tr key={p.supplier_id}>
                <td className="px-6 py-4 font-mono text-xs text-[#6B6657]">{p.supplier_id}</td>
                <td className="px-6 py-4 font-semibold text-ink">{p.supplier_name}</td>
                <td className="px-6 py-4">{p.payment_terms_days} days</td>
                <td className="px-6 py-4 font-semibold text-amber-700">₹{p.outstanding_payable.toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
