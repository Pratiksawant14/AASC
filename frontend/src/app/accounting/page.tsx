/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchFinanceOverview } from '@/lib/api';

export default function AccountingPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchFinanceOverview().then(setData).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading General Ledger...</div>;

  const ledger = data?.ledger || [];
  const totalDebit = ledger.filter((l: any) => l.entry_type === 'Debit').reduce((s: number, l: any) => s + l.amount, 0);
  const totalCredit = ledger.filter((l: any) => l.entry_type === 'Credit').reduce((s: number, l: any) => s + l.amount, 0);

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Accounting &amp; General Ledger</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Double-entry journal records, GST accounts, and trial balance totals.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Total Debits</div>
          <div className="text-xl font-bold text-ink mt-1">₹{totalDebit.toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Total Credits</div>
          <div className="text-xl font-bold text-ink mt-1">₹{totalCredit.toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">GST Collected</div>
          <div className="text-xl font-bold text-[#5B4FD6] mt-1">₹{data.total_gst.toLocaleString()}</div>
        </div>
      </div>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
              <tr>
                <th className="px-6 py-3.5">Entry ID</th>
                <th className="px-6 py-3.5">Account</th>
                <th className="px-6 py-3.5">Reference</th>
                <th className="px-6 py-3.5">Description</th>
                <th className="px-6 py-3.5">Debit</th>
                <th className="px-6 py-3.5">Credit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F2EDE1]">
              {ledger.map((l: any) => (
                <tr key={l.id}>
                  <td className="px-6 py-3.5 font-mono text-xs text-[#6B6657]">{l.id}</td>
                  <td className="px-6 py-3.5 font-medium text-ink">{l.account_code} — {l.account_name}</td>
                  <td className="px-6 py-3.5 text-xs text-[#6B6657]">{l.reference_type} ({l.reference_id})</td>
                  <td className="px-6 py-3.5 text-[#6B6657]">{l.description}</td>
                  <td className="px-6 py-3.5 font-medium text-ink">{l.entry_type === 'Debit' ? `₹${l.amount.toLocaleString()}` : '—'}</td>
                  <td className="px-6 py-3.5 font-medium text-ink">{l.entry_type === 'Credit' ? `₹${l.amount.toLocaleString()}` : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
