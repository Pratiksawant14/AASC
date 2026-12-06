/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchException, fetchExceptionContext, fetchAuditHistory } from '@/lib/api';
import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import ImpactAnalysis from './ImpactAnalysis';
import ExecutionStatusPanel from './ExecutionStatusPanel';
import AuditTimeline from './AuditTimeline';

export default function ExceptionDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const exceptionId = params.id;

  const [exception, setException] = useState<any>(null);
  const [context, setContext] = useState<any>(null);
  const [auditHistory, setAuditHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [notFoundError, setNotFoundError] = useState(false);

  const loadAll = React.useCallback(() => {
    if (!exceptionId) return;
    Promise.all([
      fetchException(exceptionId),
      fetchExceptionContext(exceptionId),
      fetchAuditHistory(exceptionId),
    ])
      .then(([exc, ctx, audit]) => {
        setException(exc);
        setContext(ctx);
        setAuditHistory(audit);
      })
      .catch(() => setNotFoundError(true))
      .finally(() => setLoading(false));
  }, [exceptionId]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  if (loading) {
    return <div className="p-10 text-center text-[#B5AF9D]">Loading exception...</div>;
  }
  if (notFoundError || !exception) {
    return (
      <div className="p-10 text-center">
        <p className="text-[#6B6657] mb-4">Exception not found.</p>
        <button onClick={() => router.push('/exceptions')} className="text-[#8D7FEC] hover:text-[#5B4FD6] font-medium">
          Back to Exceptions
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex items-center gap-2 text-sm text-[#B5AF9D] mb-4">
        <Link href="/exceptions" className="hover:text-[#8D7FEC]">Exceptions</Link>
        <span>/</span>
        <span className="text-ink">{exception.id}</span>
      </div>

      <ExecutionStatusPanel exception={exception} />

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <div className="border-b border-[#EAE2D0] p-6 flex justify-between items-start">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h1 className="text-2xl font-bold text-ink">{exception.title}</h1>
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-[#F2EDE1] text-[#6B6657]">
                {exception.status}
              </span>
            </div>
            <p className="text-[#B5AF9D]">ID: {exception.id} • Type: {exception.type}</p>
          </div>
          <div className="text-right">
            <div className="text-sm text-[#B5AF9D] mb-1">Severity / Priority</div>
            <div className="font-semibold text-ink">{exception.severity} • {exception.priority}</div>
          </div>
        </div>

        <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="space-y-6">
            <section>
              <h3 className="text-sm font-semibold text-ink uppercase tracking-wider mb-3">Disruption Details</h3>
              <div className="space-y-3 text-sm">
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Supplier:</span> <span className="col-span-2 font-medium">{exception.supplier_name} ({exception.supplier_id})</span></div>
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Purchase Order:</span> <span className="col-span-2 font-medium">{exception.purchase_order_id}</span></div>
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Reason:</span> <span className="col-span-2">{exception.reason}</span></div>
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Delay:</span> <span className="col-span-2 text-red-600 font-medium">{exception.delay_days} days</span></div>
                {exception.description && (
                  <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Notes:</span> <span className="col-span-2 text-ink">{exception.description}</span></div>
                )}
              </div>
            </section>
          </div>

          <div className="space-y-6">
            <section>
              <h3 className="text-sm font-semibold text-ink uppercase tracking-wider mb-3">Timeline</h3>
              <div className="space-y-3 text-sm">
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Reported on:</span> <span className="col-span-2">{new Date(exception.created_at).toLocaleString()}</span></div>
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Last Updated:</span> <span className="col-span-2">{new Date(exception.updated_at).toLocaleString()}</span></div>
              </div>
            </section>
          </div>
        </div>
      </div>

      <ImpactAnalysis exceptionId={exception.id} context={context} exceptionStatus={exception.status} onExceptionUpdated={loadAll} />

      <AuditTimeline events={auditHistory} />
    </div>
  );
}
