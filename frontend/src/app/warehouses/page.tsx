/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchWarehousesData, createStockTransfer, fetchMaterials } from '@/lib/api';

export default function WarehousesPage() {
  const [data, setData] = useState<any>(null);
  const [materials, setMaterials] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const [materialId, setMaterialId] = useState('');
  const [fromWh, setFromWh] = useState('');
  const [toWh, setToWh] = useState('');
  const [qty, setQty] = useState('10');

  const load = () => {
    setLoading(true);
    Promise.all([fetchWarehousesData(), fetchMaterials()])
      .then(([w, m]) => { setData(w); setMaterials(m); })
      .catch(() => setError('Failed to load warehouse data.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  const handleTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const res = await createStockTransfer({
        material_id: materialId, from_warehouse_id: fromWh, to_warehouse_id: toWh, quantity: Number(qty),
      });
      setMsg(`Stock Transfer ${res.id} completed and inventory updated.`);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Warehouses...</div>;

  const warehouses = data?.warehouses || [];

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Warehouse Management</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Physical hub locations, rack/bin placement, batch tracking, and inter-warehouse transfers.</p>
      </div>

      {error && <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-2xl text-sm">{error}</div>}
      {msg && <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl text-sm">{msg}</div>}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {warehouses.map((w: any) => (
          <div key={w.id} className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-4">
            <div>
              <div className="text-xs font-mono text-[#B5AF9D]">{w.id}</div>
              <h3 className="text-lg font-bold text-ink">{w.name}</h3>
              <p className="text-xs text-[#6B6657]">{w.location}</p>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center bg-[#FAF7EF] rounded-2xl p-3 text-xs">
              <div><div className="font-bold text-ink text-base">{w.total_units}</div><div className="text-[#B5AF9D]">Total Units</div></div>
              <div><div className="font-bold text-amber-700 text-base">{w.reserved_units}</div><div className="text-[#B5AF9D]">Reserved</div></div>
              <div><div className="font-bold text-ink text-base">₹{(w.stock_value / 100000).toFixed(1)}L</div><div className="text-[#B5AF9D]">Value</div></div>
            </div>
            <div className="space-y-2">
              {w.bins.map((b: any) => (
                <div key={b.inventory_id} className="text-xs border border-[#F2EDE1] rounded-xl p-2.5 flex justify-between items-center">
                  <div>
                    <div className="font-semibold text-ink">{b.material_name}</div>
                    <div className="text-[#B5AF9D]">Bin {b.rack_bin} • Batch {b.batch_number}</div>
                  </div>
                  <div className="text-right">
                    <div className="font-semibold text-ink">{b.available_stock} avail</div>
                    <div className="text-[#B5AF9D]">{b.current_stock} on hand</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={handleTransfer} className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-4">
        <h3 className="text-base font-semibold text-ink">Inter-Warehouse Stock Transfer</h3>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          <select required value={materialId} onChange={(e) => setMaterialId(e.target.value)} className="border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
            <option value="">Select SKU</option>
            {materials.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
          <select required value={fromWh} onChange={(e) => setFromWh(e.target.value)} className="border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
            <option value="">From Warehouse</option>
            {warehouses.map((w: any) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
          <select required value={toWh} onChange={(e) => setToWh(e.target.value)} className="border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
            <option value="">To Warehouse</option>
            {warehouses.map((w: any) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
          <input required type="number" min="1" value={qty} onChange={(e) => setQty(e.target.value)} className="border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm" />
          <button type="submit" className="bg-ink text-white rounded-xl px-4 py-2 text-sm font-semibold hover:bg-black">
            Execute Transfer
          </button>
        </div>
      </form>

      {data?.transfers?.length > 0 && (
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6">
          <h3 className="font-semibold text-ink mb-3">Stock Transfer History</h3>
          <div className="space-y-2 text-sm">
            {data.transfers.map((t: any) => (
              <div key={t.id} className="flex justify-between bg-[#FAF7EF] px-4 py-2.5 rounded-xl">
                <span>
                  <strong>{t.id}</strong> — {t.quantity}× {t.material_name} ({t.from_warehouse} → {t.to_warehouse})
                  {t.reference_exception_id && <span className="ml-2 text-xs text-[#5B4FD6] font-semibold">[Via {t.reference_exception_id}]</span>}
                </span>
                <span className="text-emerald-700 font-medium">{t.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
