/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchCustomers } from '@/lib/api';

export default function CustomersPage() {
  const [customers, setCustomers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchCustomers().then(setCustomers).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Customers (CRM)...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Customer Management (CRM)</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Registered electronics retailers, GSTIN profiles, credit limits, and payment terms.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {customers.map((c) => {
          const util = c.credit_limit > 0 ? Math.round((c.outstanding_balance / c.credit_limit) * 100) : 0;
          return (
            <div key={c.id} className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-4">
              <div className="flex justify-between items-start">
                <div>
                  <div className="text-xs font-mono text-[#B5AF9D]">{c.id} • GSTIN {c.gstin}</div>
                  <h3 className="text-lg font-bold text-ink mt-0.5">{c.name}</h3>
                  <p className="text-xs text-[#6B6657]">{c.city} • {c.contact_email} • {c.phone}</p>
                </div>
                <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                  c.segment === 'High-Value' ? 'bg-lavender text-[#5B4FD6]' :
                  c.segment === 'Risky' ? 'bg-red-100 text-red-700' : 'bg-[#F2EDE1] text-[#6B6657]'
                }`}>{c.segment}</span>
              </div>

              <div className="grid grid-cols-3 gap-3 bg-[#FAF7EF] rounded-2xl p-3 text-xs">
                <div><div className="text-[#B5AF9D]">Credit Limit</div><div className="font-bold text-ink mt-0.5">₹{c.credit_limit.toLocaleString()}</div></div>
                <div><div className="text-[#B5AF9D]">Outstanding</div><div className="font-bold text-amber-700 mt-0.5">₹{c.outstanding_balance.toLocaleString()}</div></div>
                <div><div className="text-[#B5AF9D]">Terms</div><div className="font-bold text-ink mt-0.5">{c.payment_terms_days} Days</div></div>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-[#6B6657]">Credit Utilization</span>
                  <span className="font-semibold text-ink">{util}%</span>
                </div>
                <div className="w-full bg-[#F2EDE1] rounded-full h-2">
                  <div className={`h-2 rounded-full ${util >= 80 ? 'bg-red-500' : 'bg-[#8D7FEC]'}`} style={{ width: `${Math.min(100, util)}%` }} />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
