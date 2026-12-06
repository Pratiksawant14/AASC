/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { createGeneralException, fetchSuppliers } from '@/lib/api';
import Link from 'next/link';

export default function RegisterExceptionPage() {
  const router = useRouter();
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [formData, setFormData] = useState({
    title: '',
    type: 'Supplier Delay',
    supplier_id: '',
    purchase_order_id: '',
    delay_days: '0',
    severity: 'Medium',
    priority: 'P2',
    reason: '',
    description: ''
  });

  useEffect(() => {
    fetchSuppliers().then(setSuppliers).catch(console.error);
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const payload = {
        ...formData,
        supplier_id: formData.supplier_id || null,
        purchase_order_id: formData.purchase_order_id || null,
        delay_days: parseInt(formData.delay_days || '0', 10)
      };
      const res = await createGeneralException(payload);
      router.push(`/exceptions/${res.id}`);
    } catch (err: any) {
      setError(err?.message || "Failed to create exception. Please ensure the backend is running and try again.");
      setLoading(false);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    setFormData(prev => ({ ...prev, [e.target.name]: e.target.value }));
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-2 text-sm text-[#B5AF9D] mb-4">
        <Link href="/exceptions" className="hover:text-[#5B4FD6]">Exceptions</Link>
        <span>/</span>
        <span className="text-ink">Register Supplier Delay</span>
      </div>

      <div>
        <h1 className="text-2xl font-bold text-ink">Register Supplier Delay</h1>
        <p className="text-[#B5AF9D] mt-1">Record a new supply chain disruption for analysis.</p>
      </div>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          {error && <div className="p-4 bg-red-50 text-red-600 border border-red-200 rounded-xl text-sm">{error}</div>}

          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-ink uppercase tracking-wider border-b border-[#F2EDE1] pb-2">Core Details</h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Exception Type *</label>
                <select name="type" value={formData.type} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF]">
                  <option value="Supplier Delay">Supplier Delay</option>
                  <option value="Warehouse Stockout">Warehouse Stockout</option>
                  <option value="Customer Credit Risk">Customer Credit Risk</option>
                  <option value="Dead Stock Lockup">Dead Stock Lockup</option>
                  <option value="Logistics Delay">Logistics Delay</option>
                  <option value="Other">Other Operational Issue</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Exception Title *</label>
                <input required name="title" value={formData.title} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF]" placeholder="e.g., Samsung QLED TV Stockout at Mumbai Hub" />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Supplier {formData.type === 'Supplier Delay' ? '*' : '(Optional)'}</label>
                <select required={formData.type === 'Supplier Delay'} name="supplier_id" value={formData.supplier_id} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent">
                  <option value="">Select a supplier</option>
                  {suppliers.map((s: any) => (
                    <option key={s.id} value={s.id}>{s.name} ({s.id})</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Purchase Order ID {formData.type === 'Supplier Delay' ? '*' : '(Optional)'}</label>
                <input required={formData.type === 'Supplier Delay'} name="purchase_order_id" value={formData.purchase_order_id} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent" placeholder="e.g., PO-5921" />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Delay Duration (Days) *</label>
                <input required type="number" min="1" name="delay_days" value={formData.delay_days} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent" placeholder="e.g., 7" />
              </div>
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Primary Reason *</label>
                <select required name="reason" value={formData.reason} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent">
                  <option value="">Select a reason</option>
                  <option value="Component shortage">Component shortage</option>
                  <option value="Logistics/Transport delay">Logistics/Transport delay</option>
                  <option value="Customs issue">Customs issue</option>
                  <option value="Production capacity">Production capacity issue</option>
                  <option value="Other">Other</option>
                </select>
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-ink uppercase tracking-wider border-b border-[#F2EDE1] pb-2">Classification</h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Severity</label>
                <select name="severity" value={formData.severity} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent">
                  <option value="Low">Low</option>
                  <option value="Medium">Medium</option>
                  <option value="High">High</option>
                  <option value="Critical">Critical</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-ink mb-1">Priority</label>
                <select name="priority" value={formData.priority} onChange={handleChange} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent">
                  <option value="P1">P1 - Urgent</option>
                  <option value="P2">P2 - High</option>
                  <option value="P3">P3 - Normal</option>
                  <option value="P4">P4 - Low</option>
                </select>
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-ink uppercase tracking-wider border-b border-[#F2EDE1] pb-2">Additional Information</h3>
            <div>
              <label className="block text-sm font-medium text-ink mb-1">Notes / Description</label>
              <textarea name="description" value={formData.description} onChange={handleChange} rows={4} className="w-full border border-[#EAE2D0] rounded-xl px-3.5 py-2.5 text-sm bg-[#FAF7EF] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent" placeholder="Add any relevant context here..." />
            </div>
          </div>

          <div className="pt-4 flex justify-end gap-3 border-t border-[#EAE2D0]">
            <Link href="/exceptions" className="px-4 py-2 border border-[#EAE2D0] text-ink font-medium rounded-full hover:bg-[#FAF7EF] text-sm transition-colors">
              Cancel
            </Link>
            <button disabled={loading} type="submit" className="px-5 py-2.5 bg-ink text-white font-semibold rounded-full hover:bg-black text-sm disabled:opacity-50 transition-colors">
              {loading ? 'Submitting...' : 'Register Exception'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
