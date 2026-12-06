/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchFinanceOverview } from '@/lib/api';
import Link from 'next/link';

export default function FinancePage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchFinanceOverview().then(setData).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Finance Management...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Finance Management</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Cash flow, working capital, receivables, payables, and operating liquidity.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Bank Cash Balance</div>
          <div className="text-2xl font-bold text-emerald-700 mt-1">₹{data.cash_balance.toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Net Working Capital</div>
          <div className="text-2xl font-bold text-ink mt-1">₹{data.working_capital.toLocaleString()}</div>
        </div>
        <Link href="/receivables" className="bg-white rounded-2xl border border-[#EAE2D0] p-5 hover:border-[#8D7FEC]">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Accounts Receivable</div>
          <div className="text-2xl font-bold text-[#5B4FD6] mt-1">₹{data.total_receivables.toLocaleString()}</div>
        </Link>
        <Link href="/payables" className="bg-white rounded-2xl border border-[#EAE2D0] p-5 hover:border-[#8D7FEC]">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Accounts Payable</div>
          <div className="text-2xl font-bold text-amber-700 mt-1">₹{data.total_payables.toLocaleString()}</div>
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-[#FAF7EF] rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#8D876F] uppercase font-semibold">Billed Revenue (Excl. GST)</div>
          <div className="text-xl font-bold text-ink mt-1">₹{data.total_revenue.toLocaleString()}</div>
        </div>
        <div className="bg-[#FAF7EF] rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#8D876F] uppercase font-semibold">Output GST Liability</div>
          <div className="text-xl font-bold text-ink mt-1">₹{data.total_gst.toLocaleString()}</div>
        </div>
        <div className="bg-[#FAF7EF] rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#8D876F] uppercase font-semibold">Operating Expenses</div>
          <div className="text-xl font-bold text-ink mt-1">₹{data.total_expenses.toLocaleString()}</div>
        </div>
      </div>
    </div>
  );
}
