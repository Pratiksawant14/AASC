/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchInventory } from '@/lib/api';

export default function ForecastingPage() {
  const [inventory, setInventory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchInventory().then(setInventory).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Demand Forecasting...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Demand &amp; Stock Runway Forecasting</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Projected stock coverage and reorder risk across electronics warehouse nodes.</p>
      </div>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
            <tr>
              <th className="px-6 py-3.5">Product</th>
              <th className="px-6 py-3.5">Warehouse</th>
              <th className="px-6 py-3.5">Available</th>
              <th className="px-6 py-3.5">Incoming</th>
              <th className="px-6 py-3.5">Reorder Point</th>
              <th className="px-6 py-3.5">Projected Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F2EDE1]">
            {inventory.map((i) => {
              const needsReorder = i.available_stock < i.reorder_point;
              return (
                <tr key={i.id}>
                  <td className="px-6 py-4 font-semibold text-ink">{i.name}</td>
                  <td className="px-6 py-4 text-[#6B6657]">{i.warehouse}</td>
                  <td className="px-6 py-4 font-medium">{i.available_stock}</td>
                  <td className="px-6 py-4 text-[#5B4FD6]">{i.incoming_stock}</td>
                  <td className="px-6 py-4">{i.reorder_point}</td>
                  <td className="px-6 py-4">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${needsReorder ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'}`}>
                      {needsReorder ? 'Replenishment Required' : 'Adequate Buffer'}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
