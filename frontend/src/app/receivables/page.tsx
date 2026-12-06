/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchFinanceOverview, payInvoice } from '@/lib/api';

export default function ReceivablesPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    fetchFinanceOverview().then(setData).finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  const collect = async (inv: any) => {
    setMsg(null);
    await payInvoice(inv.id, inv.balance_due);
    setMsg(`Collected ₹${inv.balance_due.toLocaleString()} on ${inv.invoice_number}. Cash & customer credit limit updated.`);
    load();
  };

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Receivables...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Accounts Receivable</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Customer GST invoices, outstanding dues, and payment collection.</p>
      </div>

      {msg && <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl text-sm">{msg}</div>}

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
              <tr>
                <th className="px-6 py-3.5">Invoice #</th>
                <th className="px-6 py-3.5">Customer</th>
                <th className="px-6 py-3.5">Total</th>
                <th className="px-6 py-3.5">Paid</th>
                <th className="px-6 py-3.5">Balance Due</th>
                <th className="px-6 py-3.5">Status</th>
                <th className="px-6 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F2EDE1]">
              {data?.invoices?.map((inv: any) => (
                <tr key={inv.id}>
                  <td className="px-6 py-4 font-semibold text-ink">{inv.invoice_number}</td>
                  <td className="px-6 py-4">{inv.customer_name}</td>
                  <td className="px-6 py-4">₹{inv.total_amount.toLocaleString()}</td>
                  <td className="px-6 py-4 text-emerald-700">₹{inv.paid_amount.toLocaleString()}</td>
                  <td className="px-6 py-4 font-semibold text-ink">₹{inv.balance_due.toLocaleString()}</td>
                  <td className="px-6 py-4">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${
                      inv.status === 'Paid' ? 'bg-emerald-100 text-emerald-700' :
                      inv.status === 'Partial' ? 'bg-amber-100 text-amber-800' : 'bg-red-100 text-red-700'
                    }`}>{inv.status}</span>
                  </td>
                  <td className="px-6 py-4">
                    {inv.balance_due > 0 ? (
                      <button onClick={() => collect(inv)} className="px-3 py-1 bg-ink text-white rounded-lg text-xs font-medium hover:bg-black">
                        Collect Full Payment
                      </button>
                    ) : <span className="text-xs text-[#B5AF9D]">Settled</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
