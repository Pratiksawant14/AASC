/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchDeliveries, updateDeliveryStatus } from '@/lib/api';

const NEXT_STATUS: Record<string, string> = {
  Packed: 'Dispatched',
  Dispatched: 'In Transit',
  'In Transit': 'Delivered',
};

export default function LogisticsPage() {
  const [deliveries, setDeliveries] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    fetchDeliveries()
      .then(setDeliveries)
      .catch(() => setError('Failed to load logistics deliveries.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  const advance = async (id: string, nextStatus: string) => {
    try {
      await updateDeliveryStatus(id, nextStatus);
      load();
    } catch {
      setError('Failed to update delivery status.');
    }
  };

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Logistics &amp; Distribution...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Logistics &amp; Distribution</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Delivery orders, fleet dispatch, route tracking, and Proof of Delivery (POD).</p>
      </div>

      {error && <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-2xl text-sm">{error}</div>}

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
              <tr>
                <th className="px-6 py-3.5">Delivery ID</th>
                <th className="px-6 py-3.5">Sales Order</th>
                <th className="px-6 py-3.5">Origin Hub</th>
                <th className="px-6 py-3.5">Route &amp; Vehicle</th>
                <th className="px-6 py-3.5">Freight</th>
                <th className="px-6 py-3.5">POD</th>
                <th className="px-6 py-3.5">Status</th>
                <th className="px-6 py-3.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F2EDE1]">
              {deliveries.map((d) => {
                const next = NEXT_STATUS[d.status];
                return (
                  <tr key={d.id}>
                    <td className="px-6 py-4 font-semibold text-ink">{d.id}</td>
                    <td className="px-6 py-4 font-medium text-[#5B4FD6]">{d.sales_order_id}</td>
                    <td className="px-6 py-4 text-[#6B6657]">{d.warehouse_name}</td>
                    <td className="px-6 py-4">
                      <div className="font-medium text-ink">{d.route}</div>
                      <div className="text-xs text-[#B5AF9D]">{d.vehicle_number} • {d.driver_name}</div>
                    </td>
                    <td className="px-6 py-4">₹{d.freight_cost.toLocaleString()}</td>
                    <td className="px-6 py-4">{d.pod_confirmed ? 'Confirmed' : 'Pending'}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${
                        d.status === 'Delivered' ? 'bg-emerald-100 text-emerald-700' :
                        d.status === 'In Transit' ? 'bg-blue-100 text-blue-800' : 'bg-amber-100 text-amber-800'
                      }`}>{d.status}</span>
                    </td>
                    <td className="px-6 py-4">
                      {next ? (
                        <button
                          onClick={() => advance(d.id, next)}
                          className="px-3 py-1 bg-ink text-white rounded-lg text-xs font-medium hover:bg-black"
                        >
                          Mark {next}
                        </button>
                      ) : <span className="text-xs text-[#B5AF9D]">Completed</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
