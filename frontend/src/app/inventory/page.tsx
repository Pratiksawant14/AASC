/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchInventory } from '@/lib/api';
import { DataTable } from '@/components/ui/DataTable';

export default function InventoryPage() {
  const [inventory, setInventory] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchInventory()
      .then(setInventory)
      .catch(() => setError('Unable to fetch inventory data.'))
      .finally(() => setLoading(false));
  }, []);

  const columns = [
    { header: "Product ID", accessorKey: "product_id" },
    { header: "Product Name", accessorKey: "name", cell: (item: any) => <span className="font-medium text-slate-900">{item.name}</span> },
    { header: "Warehouse", accessorKey: "warehouse" },
    { header: "Current Stock", accessorKey: "current_stock" },
    { header: "Reorder Point", accessorKey: "reorder_point" },
    {
      header: "Status",
      accessorKey: "status",
      cell: (item: any) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
          item.status === 'Healthy' ? 'bg-green-100 text-green-800' :
          item.status === 'Low Stock' ? 'bg-amber-100 text-amber-800' : 'bg-red-100 text-red-800'
        }`}>
          {item.status}
        </span>
      )
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Inventory</h1>
        <p className="text-slate-500 mt-1">Monitor global stock positions and storage nodes.</p>
      </div>

      {loading ? (
        <div className="p-6 text-center text-slate-500">Loading...</div>
      ) : error ? (
        <div className="bg-red-50 border border-red-200 text-red-600 p-4 rounded-md">{error}</div>
      ) : (
        <DataTable data={inventory} columns={columns} keyExtractor={(item) => item.id} />
      )}
    </div>
  );
}
