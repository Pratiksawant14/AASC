/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import {
  fetchProcurementData, createPurchaseOrder, receiveGrn,
  fetchSuppliers, fetchMaterials, fetchWarehousesData,
} from '@/lib/api';

export default function ProcurementPage() {
  const [data, setData] = useState<any>(null);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [materials, setMaterials] = useState<any[]>([]);
  const [warehouses, setWarehouses] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [supplierId, setSupplierId] = useState('');
  const [materialId, setMaterialId] = useState('');
  const [qty, setQty] = useState('25');
  const [grnWh, setGrnWh] = useState('WH-MUM');

  const load = () => {
    setLoading(true);
    Promise.all([fetchProcurementData(), fetchSuppliers(), fetchMaterials(), fetchWarehousesData()])
      .then(([p, s, m, w]) => {
        setData(p);
        setSuppliers(s);
        setMaterials(m);
        setWarehouses(w.warehouses || []);
      })
      .catch(() => setError('Failed to load procurement data.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  const handleCreatePO = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const res = await createPurchaseOrder({ supplier_id: supplierId, material_id: materialId, quantity: Number(qty) });
      setMessage(`Purchase Order ${res.id} created (₹${Number(res.total_amount).toLocaleString()}).`);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleReceiveGRN = async (po: any) => {
    setError(null);
    setMessage(null);
    try {
      const res = await receiveGrn({ purchase_order_id: po.id, warehouse_id: grnWh, received_qty: po.quantity });
      setMessage(`GRN ${res.grn_id} recorded for ${po.id}. Warehouse stock & Accounts Payable updated.`);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Procurement...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Procurement Management</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Purchase orders, reorder alerts, and Goods Receipt Notes (GRN).</p>
      </div>

      {error && <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-2xl text-sm">{error}</div>}
      {message && <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl text-sm">{message}</div>}

      {data?.reorder_alerts?.length > 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-3xl p-5">
          <h3 className="text-sm font-bold text-amber-900 mb-2">Reorder Alerts ({data.reorder_alerts.length})</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.reorder_alerts.map((a: any) => (
              <div key={a.inventory_id} className="bg-white rounded-xl p-3 border border-amber-200 flex justify-between items-center text-sm">
                <div>
                  <div className="font-semibold text-ink">{a.material_name}</div>
                  <div className="text-xs text-[#6B6657]">{a.warehouse_name} • Available: {a.available_stock} / Reorder: {a.reorder_point}</div>
                </div>
                <button
                  onClick={() => { setMaterialId(a.material_id); setQty('30'); }}
                  className="px-3 py-1.5 bg-amber-600 text-white rounded-lg text-xs font-semibold hover:bg-amber-700"
                >
                  Prepare PO
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <form onSubmit={handleCreatePO} className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-4">
        <h3 className="text-base font-semibold text-ink">Create Purchase Order</h3>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <select required value={supplierId} onChange={(e) => setSupplierId(e.target.value)} className="border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
            <option value="">Select supplier</option>
            {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select required value={materialId} onChange={(e) => setMaterialId(e.target.value)} className="border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
            <option value="">Select electronics SKU</option>
            {materials.map((m) => <option key={m.id} value={m.id}>{m.name} (Cost: ₹{m.unit_cost.toLocaleString()})</option>)}
          </select>
          <input required type="number" min="1" value={qty} onChange={(e) => setQty(e.target.value)} className="border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm" placeholder="Quantity" />
          <button type="submit" className="bg-ink text-white rounded-xl px-4 py-2 text-sm font-semibold hover:bg-black">
            Place Purchase Order
          </button>
        </div>
      </form>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <div className="px-6 py-4 border-b border-[#EAE2D0] flex justify-between items-center">
          <h3 className="font-semibold text-ink">Purchase Orders</h3>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-[#6B6657]">GRN Target Warehouse:</span>
            <select value={grnWh} onChange={(e) => setGrnWh(e.target.value)} className="border border-[#EAE2D0] rounded-lg px-2 py-1">
              {warehouses.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
            </select>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
              <tr>
                <th className="px-6 py-3">PO ID</th>
                <th className="px-6 py-3">Supplier</th>
                <th className="px-6 py-3">Product</th>
                <th className="px-6 py-3">Qty</th>
                <th className="px-6 py-3">Amount</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3">GRN Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F2EDE1]">
              {data?.purchase_orders?.map((po: any) => (
                <tr key={po.id}>
                  <td className="px-6 py-4 font-semibold text-ink">{po.id}</td>
                  <td className="px-6 py-4">{po.supplier_name}</td>
                  <td className="px-6 py-4 text-[#6B6657]">{po.material_name}</td>
                  <td className="px-6 py-4">{po.quantity}</td>
                  <td className="px-6 py-4 font-medium">₹{po.total_amount.toLocaleString()}</td>
                  <td className="px-6 py-4">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${
                      po.status === 'Received' ? 'bg-emerald-100 text-emerald-700' :
                      po.status === 'Delayed' ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-800'
                    }`}>{po.status}</span>
                  </td>
                  <td className="px-6 py-4">
                    {po.status !== 'Received' ? (
                      <button onClick={() => handleReceiveGRN(po)} className="px-3 py-1 bg-[#8D7FEC] text-white rounded-lg text-xs font-medium hover:bg-[#5B4FD6]">
                        Record GRN
                      </button>
                    ) : <span className="text-xs text-[#B5AF9D]">Received</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {data?.grns?.length > 0 && (
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6">
          <h3 className="font-semibold text-ink mb-3">Recent Goods Receipt Notes (GRN)</h3>
          <div className="space-y-2 text-sm">
            {data.grns.map((g: any) => (
              <div key={g.id} className="flex justify-between bg-[#FAF7EF] px-4 py-2.5 rounded-xl">
                <span><strong>{g.id}</strong> — {g.purchase_order_id} → {g.warehouse_name}</span>
                <span className="text-[#6B6657]">{g.received_qty} units • {new Date(g.received_at).toLocaleDateString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
