/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { fetchExceptions, runWatchdogScan } from '@/lib/api';
import { DataTable } from '@/components/ui/DataTable';

const TERMINAL_STATUSES = new Set(['Executed', 'Rejected', 'Cancelled', 'Failed']);

function statusClasses(status: string) {
  if (status === 'Pending Approval' || status === 'Analysis in Progress') return 'bg-amber-100 text-amber-800';
  if (status === 'Executed' || status === 'Simulated') return 'bg-green-100 text-green-800';
  if (status === 'Rejected' || status === 'Failed') return 'bg-red-100 text-red-800';
  return 'bg-[#F2EDE1] text-[#6B6657]';
}

export default function ExceptionsPage() {
  const [exceptions, setExceptions] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [scanMsg, setScanMsg] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    fetchExceptions()
      .then(setExceptions)
      .catch(() => setError('Unable to fetch exceptions data.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  const handleWatchdog = async () => {
    setScanning(true);
    setScanMsg(null);
    try {
      const res = await runWatchdogScan();
      setScanMsg(`Signal Watchdog scanned ERP (0 LLM tokens used): ${res.new_exceptions_detected} new exception(s) detected.`);
      load();
    } catch {
      setError('Watchdog scan failed.');
    } finally {
      setScanning(false);
    }
  };

  const columns = [
    {
      header: "ID",
      accessorKey: "id",
      cell: (item: any) => (
        <Link href={`/exceptions/${item.id}`} className="font-medium text-[#8D7FEC] hover:text-[#5B4FD6]">
          {item.id}
        </Link>
      )
    },
    { header: "Title", accessorKey: "title", cell: (item: any) => <span className="font-medium text-ink">{item.title}</span> },
    { header: "Supplier", accessorKey: "supplier_name" },
    {
      header: "Status",
      accessorKey: "status",
      cell: (item: any) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${statusClasses(item.status)}`}>
          {item.status}
        </span>
      )
    },
    {
      header: "Severity",
      accessorKey: "severity",
      cell: (item: any) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
          item.severity.toLowerCase() === 'high' ? 'bg-red-50 text-red-700 border border-red-200' :
          item.severity.toLowerCase() === 'medium' ? 'bg-amber-50 text-amber-700 border border-amber-200' : 'bg-[#FAF7EF] text-[#6B6657] border border-[#EAE2D0]'
        }`}>
          {item.severity}
        </span>
      )
    },
    { header: "Created", accessorKey: "created_at", cell: (item: any) => new Date(item.created_at).toLocaleDateString() },
  ];

  const activeCount = exceptions.filter((e: any) => !TERMINAL_STATUSES.has(e.status)).length;
  const criticalCount = exceptions.filter((e: any) => e.severity.toLowerCase() === 'high' || e.severity.toLowerCase() === 'critical').length;

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-ink">Exceptions &amp; Risks</h1>
          <p className="text-[#B5AF9D] mt-1">Manage auto-detected signals and resolve supply chain disruptions.</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleWatchdog}
            disabled={scanning}
            className="px-4 py-2.5 bg-lavender text-[#5B4FD6] text-sm font-semibold rounded-full hover:bg-[#E2DBFA] transition-colors disabled:opacity-50"
          >
            {scanning ? 'Scanning ERP...' : 'Run Signal Watchdog (0 LLM Cost)'}
          </button>
          <Link
            href="/exceptions/register"
            className="px-5 py-2.5 bg-ink text-white text-sm font-medium rounded-full hover:bg-black transition-colors"
          >
            Register Exception
          </Link>
        </div>
      </div>

      {scanMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-2xl text-sm">
          {scanMsg}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-[#EAE2D0]">
          <div className="text-sm font-medium text-[#B5AF9D]">Active Exceptions</div>
          <div className="mt-1 text-2xl font-semibold text-ink">{activeCount}</div>
        </div>
        <div className="bg-white p-5 rounded-2xl border border-[#EAE2D0]">
          <div className="text-sm font-medium text-[#B5AF9D]">Critical / High</div>
          <div className="mt-1 text-2xl font-semibold text-red-500">{criticalCount}</div>
        </div>
      </div>

      {loading ? (
        <div className="p-6 text-center text-[#B5AF9D]">Loading...</div>
      ) : error ? (
        <div className="bg-red-50 border border-red-200 text-red-600 p-4 rounded-2xl">{error}</div>
      ) : (
        <DataTable data={exceptions} columns={columns} keyExtractor={(item) => item.id} />
      )}
    </div>
  );
}
