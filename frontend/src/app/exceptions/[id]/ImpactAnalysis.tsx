/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { analyzeExceptionImpact, fetchImpactAnalysis } from '@/lib/api';
import RecoveryWorkspace from './RecoveryWorkspace';
import AgentExecutionTrace from './AgentExecutionTrace';

import { useRouter } from 'next/navigation';

export default function ImpactAnalysis({ exceptionId, context, exceptionStatus, onExceptionUpdated }: { exceptionId: string; context: any; exceptionStatus: string; onExceptionUpdated?: () => void }) {
  const router = useRouter();
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checkedExisting, setCheckedExisting] = useState(false);
  const [traceKey, setTraceKey] = useState(0);

  useEffect(() => {
    fetchImpactAnalysis(exceptionId)
      .then((existing) => {
        if (existing) setAnalysis(existing);
      })
      .catch(() => {})
      .finally(() => setCheckedExisting(true));
  }, [exceptionId]);

  const handleAnalyze = async () => {
    setAnalyzing(true);
    setError(null);
    try {
      const result = await analyzeExceptionImpact(exceptionId);
      setAnalysis(result);
      setTraceKey((k) => k + 1);
      onExceptionUpdated?.();
      router.refresh();
    } catch (err: unknown) {
      console.error(err);
      setError('Impact analysis failed. The pipeline may have hit an LLM provider error — check the agent trace below for details.');
      setTraceKey((k) => k + 1);
    } finally {
      setAnalyzing(false);
    }
  };

  const inventory = context?.inventory ?? [];
  const purchaseOrder = context?.purchase_order ?? null;
  const material = context?.material ?? null;

  return (
    <div className="mt-8 space-y-6">
      {/* Affected Context Section */}
      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <div className="px-6 py-4 border-b border-[#EAE2D0]">
          <h3 className="text-lg font-medium text-ink">Affected Supply Chain Context</h3>
        </div>
        <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-4">
            <h4 className="text-sm font-semibold text-ink uppercase">Purchase Order</h4>
            {purchaseOrder ? (
              <div className="bg-[#FAF7EF] p-4 rounded-xl border border-[#F2EDE1] text-sm">
                <div className="flex justify-between mb-2">
                  <span className="text-[#B5AF9D]">PO Number:</span>
                  <span className="font-medium">{purchaseOrder.id}</span>
                </div>
                <div className="flex justify-between mb-2">
                  <span className="text-[#B5AF9D]">Material:</span>
                  <span>{material?.name || purchaseOrder.material_id || 'N/A'}</span>
                </div>
                <div className="flex justify-between mb-2">
                  <span className="text-[#B5AF9D]">Order Quantity:</span>
                  <span>{purchaseOrder.quantity ?? 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#B5AF9D]">Total Value:</span>
                  <span>${purchaseOrder.total_amount?.toLocaleString()}</span>
                </div>
              </div>
            ) : (
              <p className="text-sm text-[#B5AF9D] italic">No purchase order linked.</p>
            )}
          </div>

          <div className="space-y-4">
            <h4 className="text-sm font-semibold text-ink uppercase">Affected Inventory</h4>
            {inventory.length > 0 ? (
              inventory.map((inv: any, idx: number) => (
                <div key={idx} className="bg-[#FAF7EF] p-4 rounded-xl border border-[#F2EDE1] text-sm">
                  <div className="flex justify-between mb-2">
                    <span className="text-[#B5AF9D]">Warehouse:</span>
                    <span className="font-medium">{inv.warehouse}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#B5AF9D]">Current Stock:</span>
                    <span className={`${inv.current_stock < inv.reorder_point ? 'text-red-600 font-medium' : 'text-ink'}`}>
                      {inv.current_stock} (Reorder: {inv.reorder_point}) — {inv.status}
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <p className="text-sm text-[#B5AF9D] italic">No direct inventory impact identified.</p>
            )}
          </div>
        </div>
      </div>

      {/* AI Analysis Section */}
      <div className="bg-[#FAF7EF] border-2 border-dashed border-[#EAE2D0] rounded-3xl p-6">
        {checkedExisting && !analysis && !analyzing && (
          <div className="text-center py-6">
            <svg className="mx-auto h-12 w-12 text-[#C9C3B3] mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
            <h3 className="text-lg font-medium text-ink mb-2">AI Impact Analysis Workspace</h3>
            <p className="text-[#B5AF9D] max-w-xl mx-auto mb-6 text-sm">
              Runs the real multi-agent pipeline (Monitor → Context → Resolution agents, LangGraph-orchestrated) against
              the context above. Shortage figures are computed deterministically; the AI only explains them.
            </p>
            <button
              onClick={handleAnalyze}
              className="px-4 py-2 bg-ink text-white font-medium rounded-xl hover:bg-black shadow-sm"
            >
              Analyze Impact
            </button>
            {error && <p className="text-red-600 text-sm mt-4">{error}</p>}
          </div>
        )}

        {analyzing && (
          <div className="text-center py-10">
            <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-[#8D7FEC] mx-auto mb-4"></div>
            <p className="text-[#8D7FEC] font-medium animate-pulse">Running Monitor, Context, and Resolution agents...</p>
          </div>
        )}

        {analysis && !analyzing && (
          <div className="bg-white rounded-3xl border border-[#E2DBFA] shadow-sm overflow-hidden text-left">
            <div className="bg-lavender border-b border-[#E2DBFA] px-6 py-4 flex justify-between items-center">
              <div className="flex items-center gap-2">
                <svg className="h-5 w-5 text-[#8D7FEC]" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M13 6a3 3 0 11-6 0 3 3 0 016 0zM18 8a2 2 0 11-4 0 2 2 0 014 0zM14 15a4 4 0 00-8 0v3h8v-3zM6 8a2 2 0 11-4 0 2 2 0 014 0zM16 18v-3a5.972 5.972 0 00-.75-2.906A3.005 3.005 0 0119 15v3h-3zM4.75 12.094A5.973 5.973 0 004 15v3H1v-3a3 3 0 013.75-2.906z" />
                </svg>
                <h3 className="text-lg font-medium text-[#5B4FD6]">AI Impact Analysis</h3>
              </div>
              <span className={`px-2 py-1 text-xs font-bold rounded-xl ${
                analysis.risk_assessment === 'High' || analysis.risk_assessment === 'Critical' ? 'bg-red-100 text-red-800' : 'bg-amber-100 text-amber-800'
              }`}>
                Risk: {analysis.risk_assessment}
              </span>
            </div>

            <div className="p-6 space-y-6">
              <div>
                <h4 className="text-xs font-bold text-[#B5AF9D] uppercase tracking-wider mb-2">Executive Summary</h4>
                <p className="text-ink text-sm leading-relaxed">{analysis.executive_summary}</p>
              </div>

              {analysis.shortage_units != null && (
                <div>
                  <h4 className="text-xs font-bold text-[#B5AF9D] uppercase tracking-wider mb-2">Computed Shortage</h4>
                  <p className="text-ink text-sm leading-relaxed bg-amber-50 p-3 rounded border border-amber-100">
                    {analysis.shortage_units} units short — computed deterministically from inventory and PO data, not estimated by the AI.
                  </p>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-4 border-t border-[#F2EDE1]">
                <div>
                  <h4 className="text-xs font-bold text-[#B5AF9D] uppercase tracking-wider mb-2">Key Assumptions</h4>
                  <ul className="list-disc list-inside text-sm text-ink space-y-1">
                    {(analysis.key_assumptions || []).map((assump: string, idx: number) => (
                      <li key={idx}>{assump}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-[#B5AF9D] uppercase tracking-wider mb-2">Planner Attention Required</h4>
                  <ul className="list-disc list-inside text-sm text-[#5B4FD6] space-y-1 font-medium">
                    {(analysis.planner_attention_points || []).map((pt: string, idx: number) => (
                      <li key={idx}>{pt}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {analysis.missing_information?.length > 0 && (
                <div className="pt-4 border-t border-[#F2EDE1]">
                  <h4 className="text-xs font-bold text-[#B5AF9D] uppercase tracking-wider mb-2">Missing Information</h4>
                  <ul className="list-disc list-inside text-sm text-[#B5AF9D] space-y-1">
                    {analysis.missing_information.map((m: string, idx: number) => <li key={idx}>{m}</li>)}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <AgentExecutionTrace exceptionId={exceptionId} refreshKey={traceKey} />

      {analysis && !analyzing && (
        <RecoveryWorkspace
          exceptionId={exceptionId}
          exceptionStatus={exceptionStatus}
          onChanged={() => {
            setTraceKey((k) => k + 1);
            onExceptionUpdated?.();
          }}
        />
      )}
    </div>
  );
}
