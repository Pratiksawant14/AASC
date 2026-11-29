/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchSuppliers } from '@/lib/api';
import { DataTable } from '@/components/ui/DataTable';

export default function SuppliersPage() {
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSuppliers()
      .then(setSuppliers)
      .catch(() => setError('Unable to fetch suppliers data.'))
      .finally(() => setLoading(false));
  }, []);

  const columns = [
    { header: "ID", accessorKey: "id" },
    { header: "Supplier Name", accessorKey: "name", cell: (item: any) => <span className="font-medium text-slate-900">{item.name}</span> },
    { header: "Region", accessorKey: "region" },
    {
      header: "Status",
      accessorKey: "status",
      cell: (item: any) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
          item.status === 'Active' ? 'bg-green-100 text-green-800' :
          item.status === 'Warning' ? 'bg-amber-100 text-amber-800' : 'bg-red-100 text-red-800'
        }`}>
          {item.status}
        </span>
      )
    },
    { header: "Lead Time (Days)", accessorKey: "lead_time_days" },
    { header: "Reliability Score", accessorKey: "reliability_score" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Suppliers</h1>
        <p className="text-slate-500 mt-1">Manage network suppliers and performance metrics.</p>
      </div>

      {loading ? (
        <div className="p-6 text-center text-slate-500">Loading...</div>
      ) : error ? (
        <div className="bg-red-50 border border-red-200 text-red-600 p-4 rounded-md">{error}</div>
      ) : (
        <DataTable data={suppliers} columns={columns} keyExtractor={(item) => item.id} />
      )}
    </div>
  );
}
