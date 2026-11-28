/* eslint-disable @typescript-eslint/no-explicit-any */
import React from 'react';
import { fetchSuppliers } from '@/lib/api';
import { DataTable } from '@/components/ui/DataTable';

export default async function SuppliersPage() {
  let suppliers = [];
  let error = null;

  try {
    suppliers = await fetchSuppliers();
  } catch (e) {
    error = "Unable to fetch suppliers data.";
  }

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
      
      {error ? (
        <div className="bg-red-50 border border-red-200 text-red-600 p-4 rounded-md">{error}</div>
      ) : (
        <DataTable data={suppliers} columns={columns} keyExtractor={(item) => item.id} />
      )}
    </div>
  );
}
