/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import {
  fetchSalesOrders, createSalesOrder, fetchCustomers,
  fetchWarehousesData, fetchMaterials,
} from '@/lib/api';

export default function SalesPage() {
  const [orders, setOrders] = useState<any[]>([]);
  const [customers, setCustomers] = useState<any[]>([]);
  const [warehouses, setWarehouses] = useState<any[]>([]);
  const [materials, setMaterials] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [customerId, setCustomerId] = useState('');
  const [warehouseId, setWarehouseId] = useState('');
  const [materialId, setMaterialId] = useState('');
  const [quantity, setQuantity] = useState('5');
  const [discountPct, setDiscountPct] = useState('0');

  const loadAll = () => {
    setLoading(true);
    Promise.all([fetchSalesOrders(), fetchCustomers(), fetchWarehousesData(), fetchMaterials()])
      .then(([o, c, w, m]) => {
        setOrders(o);
        setCustomers(c);
        setWarehouses(w.warehouses || []);
        setMaterials(m);
      })
      .catch(() => setError('Failed to load sales data.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadAll();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      const res = await createSalesOrder({
        customer_id: customerId,
        warehouse_id: warehouseId,
        items: [{ material_id: materialId, quantity: Number(quantity) }],
        discount_pct: Number(discountPct) || 0,
      });
      setSuccess(
        `Created ${res.sales_order_id} (₹${Number(res.total_amount).toLocaleString()}). ` +
        `Invoice ${res.invoice_number} & Delivery ${res.delivery_id} generated, inventory reserved, and ledger posted.`
      );
      setShowForm(false);
      loadAll();
    } catch (err: any) {
      setError(err.message || 'Failed to create sales order');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Sales Management...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-ink">Sales Management</h1>
          <p className="text-[#B5AF9D] text-sm mt-1">Wholesale orders, GST invoicing, credit-limit checks, and inventory reservation.</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-ink text-white text-sm font-medium rounded-xl hover:bg-black"
        >
          {showForm ? 'Close' : '+ New Sales Order'}
        </button>
      </div>

      {error && <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-2xl text-sm">{error}</div>}
      {success && <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl text-sm">{success}</div>}

      {showForm && (
        <form onSubmit={handleCreate} className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-4">
          <h3 className="text-base font-semibold text-ink">Create Wholesale Sales Order</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            <div>
              <label className="block text-xs font-medium text-[#6B6657] mb-1">Retailer Customer *</label>
              <select required value={customerId} onChange={(e) => setCustomerId(e.target.value)} className="w-full border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
                <option value="">Select customer</option>
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>{c.name} (Avail: ₹{c.available_credit.toLocaleString()})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-[#6B6657] mb-1">Fulfillment Warehouse *</label>
              <select required value={warehouseId} onChange={(e) => setWarehouseId(e.target.value)} className="w-full border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
                <option value="">Select warehouse</option>
                {warehouses.map((w) => (
                  <option key={w.id} value={w.id}>{w.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-[#6B6657] mb-1">Electronics SKU *</label>
              <select required value={materialId} onChange={(e) => setMaterialId(e.target.value)} className="w-full border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm">
                <option value="">Select product</option>
                {materials.map((m) => (
                  <option key={m.id} value={m.id}>{m.name} (₹{m.wholesale_price.toLocaleString()})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-[#6B6657] mb-1">Quantity *</label>
              <input required type="number" min="1" value={quantity} onChange={(e) => setQuantity(e.target.value)} className="w-full border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#6B6657] mb-1">Scheme Discount %</label>
              <input type="number" min="0" max="30" value={discountPct} onChange={(e) => setDiscountPct(e.target.value)} className="w-full border border-[#EAE2D0] rounded-xl px-3 py-2 text-sm" />
            </div>
          </div>
          <div className="flex justify-end">
            <button disabled={submitting} type="submit" className="px-5 py-2 bg-[#8D7FEC] text-white rounded-xl text-sm font-semibold hover:bg-[#5B4FD6] disabled:opacity-50">
              {submitting ? 'Processing ERP Order...' : 'Confirm & Generate Invoice'}
            </button>
          </div>
        </form>
      )}

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
              <tr>
                <th className="px-6 py-3.5">Order ID</th>
                <th className="px-6 py-3.5">Customer</th>
                <th className="px-6 py-3.5">Items</th>
                <th className="px-6 py-3.5">Warehouse</th>
                <th className="px-6 py-3.5">Subtotal + GST</th>
                <th className="px-6 py-3.5">Total</th>
                <th className="px-6 py-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F2EDE1]">
              {orders.map((o) => (
                <tr key={o.id} className="hover:bg-[#FAF7EF]/60">
                  <td className="px-6 py-4 font-semibold text-ink">{o.id}</td>
                  <td className="px-6 py-4">
                    <div className="font-medium text-ink">{o.customer_name}</div>
                    <div className="text-xs text-[#B5AF9D]">{o.payment_terms_days}-day credit</div>
                  </td>
                  <td className="px-6 py-4 text-xs text-[#6B6657]">
                    {o.items.map((it: any, i: number) => (
                      <div key={i}>{it.quantity}× {it.material_name}</div>
                    ))}
                  </td>
                  <td className="px-6 py-4 text-[#6B6657]">{o.warehouse_name}</td>
                  <td className="px-6 py-4 text-xs text-[#6B6657]">
                    ₹{o.subtotal.toLocaleString()} + ₹{o.gst_amount.toLocaleString()}
                  </td>
                  <td className="px-6 py-4 font-semibold text-ink">₹{o.total_amount.toLocaleString()}</td>
                  <td className="px-6 py-4">
                    <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-lavender text-[#5B4FD6]">
                      {o.status}
                    </span>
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
