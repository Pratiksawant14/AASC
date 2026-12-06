/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchAuditLogs } from '@/lib/api';
import Link from 'next/link';

export default function AuditTrailPage() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAuditLogs().then(setLogs).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Audit Logs...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Global Audit Logs</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Chronological provenance across Sales, Procurement, Warehouse, Finance, and AI Exceptions.</p>
      </div>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
            <tr>
              <th className="px-6 py-3.5">Timestamp</th>
              <th className="px-6 py-3.5">Actor</th>
              <th className="px-6 py-3.5">Event</th>
              <th className="px-6 py-3.5">Details</th>
              <th className="px-6 py-3.5">Reference</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F2EDE1]">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="px-6 py-3.5 text-xs text-[#B5AF9D] whitespace-nowrap">{new Date(l.timestamp).toLocaleString()}</td>
                <td className="px-6 py-3.5 font-medium text-ink">{l.actor}</td>
                <td className="px-6 py-3.5 font-semibold text-ink">{l.title}</td>
                <td className="px-6 py-3.5 text-[#6B6657]">{l.description}</td>
                <td className="px-6 py-3.5 text-xs">
                  {l.exception_id ? (
                    <Link href={`/exceptions/${l.exception_id}`} className="text-[#5B4FD6] font-semibold hover:underline">
                      {l.exception_id}
                    </Link>
                  ) : <span className="text-[#B5AF9D]">{l.event_type}</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
