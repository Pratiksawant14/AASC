/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useState, useEffect } from 'react';
import { generateRecoveryOptions, approveRecoveryOption, rejectRecoveryOption } from '@/lib/api';
import { useRouter } from 'next/navigation';

const SETTLED_STATUSES = new Set(['Approved', 'Execution Prepared', 'Simulated', 'Executed', 'Rejected']);

function formatCost(cost: number | null) {
  if (cost === null || cost === undefined) return 'Unknown — no cost data available';
  return `$${cost.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
}

export default function RecoveryWorkspace({ exceptionId, exceptionStatus, onChanged }: { exceptionId: string; exceptionStatus: string; onChanged?: () => void }) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [options, setOptions] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [selectedOption, setSelectedOption] = useState<any | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [approving, setApproving] = useState(false);

  const [showRejectModal, setShowRejectModal] = useState(false);
  const [rejectionReason, setRejectionReason] = useState('');
  const [rejecting, setRejecting] = useState(false);

  useEffect(() => {
    if (exceptionStatus !== 'Analysis in Progress' && exceptionStatus !== 'Failed') {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setLoading(true);
      generateRecoveryOptions(exceptionId)
        .then((res) => setOptions(res.options || []))
        .catch(() => setError('Failed to load recovery options.'))
        .finally(() => setLoading(false));
    }
  }, [exceptionId, exceptionStatus]);

  if (SETTLED_STATUSES.has(exceptionStatus) && exceptionStatus !== 'Approved' && exceptionStatus !== 'Execution Prepared') {
    const isRejected = exceptionStatus === 'Rejected';
    return (
      <div className={`mt-8 border rounded-3xl p-6 flex items-start gap-4 ${isRejected ? 'bg-red-50 border-red-200' : 'bg-green-50 border-green-200'}`}>
        <svg className={`h-6 w-6 mt-0.5 ${isRejected ? 'text-red-600' : 'text-green-600'}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={isRejected ? 'M6 18L18 6M6 6l12 12' : 'M5 13l4 4L19 7'} />
        </svg>
        <div>
          <h3 className={`text-sm font-semibold ${isRejected ? 'text-red-900' : 'text-green-900'}`}>
            {isRejected ? 'Recovery Option Rejected' : `Recovery Action: ${exceptionStatus}`}
          </h3>
          <p className={`text-sm mt-1 ${isRejected ? 'text-red-700' : 'text-green-700'}`}>
            {isRejected
              ? 'A planner rejected the proposed recovery option for this exception.'
              : exceptionStatus === 'Executed'
                ? 'Recovery actions executed in the ERP and verified by the Signal Watchdog — the underlying threshold breach is now resolved.'
                : exceptionStatus === 'Simulated'
                  ? 'Recovery strategy approved and recorded. Check the Audit Timeline below for the Signal Watchdog post-execution verification.'
                  : 'A recovery strategy has been approved and recorded for this exception.'}
          </p>
        </div>
      </div>
    );
  }

  const handleApprove = async () => {
    if (!selectedOption) return;
    setApproving(true);
    try {
      await approveRecoveryOption(exceptionId, selectedOption.id, `Selected strategy: ${selectedOption.title}`);
      setShowModal(false);
      onChanged?.();
      router.refresh();
    } catch (err: unknown) {
      console.error(err);
      setError('Failed to approve the recovery option.');
      setApproving(false);
    }
  };

  const handleReject = async () => {
    if (!rejectionReason.trim()) return;
    setRejecting(true);
    try {
      await rejectRecoveryOption(exceptionId, rejectionReason);
      setShowRejectModal(false);
      onChanged?.();
      router.refresh();
    } catch (err: unknown) {
      console.error(err);
      setError('Failed to reject the recovery option.');
      setRejecting(false);
    }
  };

  return (
    <div className="mt-8 space-y-6">
      {loading && (
        <div className="text-center py-10 border-t border-[#EAE2D0]">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-ink mx-auto mb-4"></div>
          <p className="text-[#6B6657] font-medium animate-pulse text-sm">Loading computed recovery options...</p>
        </div>
      )}

      {error && <p className="text-red-600 text-sm mt-4 text-right">{error}</p>}

      {!loading && options.length === 0 && (
        <div className="bg-[#FAF7EF] border border-dashed border-[#EAE2D0] rounded-3xl p-6 text-center text-sm text-[#B5AF9D]">
          No feasible recovery options could be generated from available operational data.
        </div>
      )}

      {options.length > 0 && (
        <div className="pt-8 border-t border-[#EAE2D0]">
          <h3 className="text-lg font-medium text-ink mb-1">Compare Recovery Options</h3>
          <p className="text-xs text-[#B5AF9D] mb-6">
            Every number below is either read directly from operational data or computed by a deterministic rule —
            never invented by the AI. Fields marked &ldquo;unknown&rdquo; have no underlying data.
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {options.map((opt) => (
              <div
                key={opt.id}
                onClick={() => exceptionStatus === 'Pending Approval' && setSelectedOption(opt)}
                className={`relative bg-white rounded-3xl border-2 p-6 transition-all ${
                  exceptionStatus === 'Pending Approval' ? 'cursor-pointer' : 'cursor-default'
                } ${
                  selectedOption?.id === opt.id
                    ? 'border-[#8D7FEC] shadow-md ring-1 ring-[#8D7FEC]'
                    : 'border-[#EAE2D0] hover:border-[#EAE2D0] shadow-sm'
                }`}
              >
                {selectedOption?.id === opt.id && (
                  <div className="absolute top-4 right-4 text-[#8D7FEC]">
                    <svg className="h-6 w-6" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                    </svg>
                  </div>
                )}
                <div className="mb-4 pr-8">
                  <span className="text-xs font-bold text-[#B5AF9D] uppercase tracking-wider">{opt.strategy}</span>
                  <h4 className="text-lg font-semibold text-ink mt-1">{opt.title}</h4>
                  {opt.recommendation_explanation && (
                    <p className="text-sm text-[#6B6657] mt-2 leading-relaxed">{opt.recommendation_explanation}</p>
                  )}
                  {opt.trade_off_summary && (
                    <p className="text-xs text-[#5B4FD6] bg-lavender/30 rounded-lg px-2.5 py-1.5 mt-2">
                      <strong>Trade-off:</strong> {opt.trade_off_summary}
                    </p>
                  )}
                </div>

                <div className="space-y-3 mb-4">
                  <div className="flex justify-between items-center text-sm border-b border-[#F2EDE1] pb-2">
                    <span className="text-[#B5AF9D]">Est. Delivery</span>
                    <span className="font-medium">{opt.estimated_delivery_date ? new Date(opt.estimated_delivery_date).toLocaleDateString() : 'Unknown'}</span>
                  </div>
                  <div className="flex justify-between items-center text-sm border-b border-[#F2EDE1] pb-2">
                    <span className="text-[#B5AF9D]">Est. Cost</span>
                    <span className={`font-medium ${opt.estimated_cost ? 'text-red-600' : 'text-[#C9C3B3] italic'}`}>{formatCost(opt.estimated_cost)}</span>
                  </div>
                  <div className="flex justify-between items-center text-sm border-b border-[#F2EDE1] pb-2">
                    <span className="text-[#B5AF9D]">Feasibility</span>
                    <span className={`font-medium ${opt.feasibility === 'High' ? 'text-green-600' : 'text-amber-600'}`}>{opt.feasibility}</span>
                  </div>
                  {opt.required_quantity != null && (
                    <div className="flex justify-between items-center text-sm border-b border-[#F2EDE1] pb-2">
                      <span className="text-[#B5AF9D]">Quantity</span>
                      <span className="font-medium">{opt.required_quantity} units</span>
                    </div>
                  )}
                </div>

                <p className="text-sm text-ink mb-3">{opt.service_impact}</p>

                {opt.calculation_reference?.simulation?.steps_executed?.length > 0 && (
                  <div className="bg-lavender/40 border border-[#E2DBFA] rounded-xl p-3 mb-2 text-xs">
                    <div className="font-semibold text-[#5B4FD6] mb-1">
                      ERP Actions That Will Be Executed on Approval
                    </div>
                    <ul className="space-y-0.5 text-ink">
                      {opt.calculation_reference.simulation.steps_executed.map((s: string, i: number) => (
                        <li key={i}>{i + 1}. {s}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {opt.calculation_reference?.simulation?.state_diff?.length > 0 && (
                  <div className="bg-[#FAF7EF] border border-[#EAE2D0] rounded-xl p-3 mb-3 text-xs">
                    <div className="font-semibold text-ink mb-1">
                      Expected ERP Outcome (Before → After)
                    </div>
                    <ul className="space-y-0.5 text-[#6B6657]">
                      {opt.calculation_reference.simulation.state_diff.map((d: string, i: number) => (
                        <li key={i}>• {d}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {opt.assumptions?.length > 0 && (
                  <div className="text-xs mb-2">
                    <span className="block font-medium text-ink mb-1">Assumptions:</span>
                    <ul className="list-disc list-inside text-[#B5AF9D] space-y-0.5">
                      {opt.assumptions.map((a: string, idx: number) => <li key={idx}>{a}</li>)}
                    </ul>
                  </div>
                )}
                {opt.risks?.length > 0 && (
                  <div className="text-xs">
                    <span className="block font-medium text-ink mb-1">Risks:</span>
                    <ul className="list-disc list-inside text-amber-700 space-y-0.5">
                      {opt.risks.map((r: string, idx: number) => <li key={idx}>{r}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            ))}
          </div>

          {exceptionStatus === 'Pending Approval' && (
            <div className="mt-8 flex justify-end gap-3">
              <button
                onClick={() => setShowRejectModal(true)}
                className="px-4 py-2 bg-white border border-[#EAE2D0] text-ink font-medium rounded-xl hover:bg-[#FAF7EF] text-sm"
              >
                Reject All Options
              </button>
              <button
                disabled={!selectedOption}
                onClick={() => setShowModal(true)}
                className="px-6 py-2.5 bg-ink text-white font-medium rounded-xl hover:bg-black shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Review & Approve Selected
              </button>
            </div>
          )}
        </div>
      )}

      {/* Approval Modal */}
      {showModal && selectedOption && (
        <div className="fixed inset-0 z-50 overflow-y-auto flex items-center justify-center">
          <div className="fixed inset-0 bg-ink/50 transition-opacity" onClick={() => !approving && setShowModal(false)}></div>

          <div className="relative bg-white rounded-3xl shadow-xl w-full max-w-lg p-6 overflow-hidden">
            <div className="flex items-center gap-3 mb-4">
              <div className="bg-amber-100 p-2 rounded-full">
                <svg className="h-6 w-6 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <h3 className="text-lg font-bold text-ink">Confirm Recovery Approval</h3>
            </div>

            <p className="text-sm text-[#6B6657] mb-6">
              You are approving this recovery strategy. Since no live ERP integration is configured, this will be
              recorded as a <span className="font-semibold">simulated</span> execution, never a real external transaction.
            </p>

            <div className="bg-[#FAF7EF] border border-[#EAE2D0] rounded-xl p-4 mb-6">
              <h4 className="font-semibold text-ink text-sm mb-1">{selectedOption.title}</h4>
              <p className="text-xs text-[#B5AF9D] uppercase tracking-wider mb-3">{selectedOption.strategy}</p>

              <div className="space-y-2 text-sm">
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Est. Cost:</span><span className="col-span-2 font-medium">{formatCost(selectedOption.estimated_cost)}</span></div>
                <div className="grid grid-cols-3"><span className="text-[#B5AF9D]">Impact:</span><span className="col-span-2">{selectedOption.service_impact}</span></div>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button
                disabled={approving}
                onClick={() => setShowModal(false)}
                className="px-4 py-2 bg-white border border-[#EAE2D0] text-ink font-medium rounded-xl hover:bg-[#FAF7EF] text-sm"
              >
                Cancel
              </button>
              <button
                disabled={approving}
                onClick={handleApprove}
                className="px-4 py-2 bg-ink text-white font-medium rounded-xl hover:bg-black text-sm disabled:opacity-50 flex items-center gap-2"
              >
                {approving && <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>}
                {approving ? 'Approving...' : 'Confirm & Approve'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Rejection Modal */}
      {showRejectModal && (
        <div className="fixed inset-0 z-50 overflow-y-auto flex items-center justify-center">
          <div className="fixed inset-0 bg-ink/50 transition-opacity" onClick={() => !rejecting && setShowRejectModal(false)}></div>

          <div className="relative bg-white rounded-3xl shadow-xl w-full max-w-lg p-6 overflow-hidden">
            <h3 className="text-lg font-bold text-ink mb-4">Reject Recovery Options</h3>
            <p className="text-sm text-[#6B6657] mb-4">Explain why none of the proposed options are acceptable. This is recorded in the audit history.</p>
            <textarea
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              rows={3}
              className="w-full border border-[#EAE2D0] rounded-xl p-2 text-sm mb-6"
              placeholder="e.g. Reallocation would leave Frankfurt below safety stock for another customer commitment."
            />
            <div className="flex justify-end gap-3">
              <button
                disabled={rejecting}
                onClick={() => setShowRejectModal(false)}
                className="px-4 py-2 bg-white border border-[#EAE2D0] text-ink font-medium rounded-xl hover:bg-[#FAF7EF] text-sm"
              >
                Cancel
              </button>
              <button
                disabled={rejecting || !rejectionReason.trim()}
                onClick={handleReject}
                className="px-4 py-2 bg-red-600 text-white font-medium rounded-xl hover:bg-red-700 text-sm disabled:opacity-50"
              >
                {rejecting ? 'Rejecting...' : 'Confirm Rejection'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
