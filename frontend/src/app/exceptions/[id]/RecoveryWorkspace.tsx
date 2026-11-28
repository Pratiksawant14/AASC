/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useState } from 'react';
import { generateRecoveryOptions, approveRecoveryOption } from '@/lib/api';
import { useRouter } from 'next/navigation';

export default function RecoveryWorkspace({ exceptionId, exceptionStatus }: { exceptionId: string, exceptionStatus: string }) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [options, setOptions] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  
  const [selectedOption, setSelectedOption] = useState<any | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [approving, setApproving] = useState(false);

  // If already executed, show a summary state instead
  if (exceptionStatus === 'Action Executed') {
    return (
      <div className="mt-8 bg-green-50 border border-green-200 rounded-lg p-6 flex items-start gap-4">
        <svg className="h-6 w-6 text-green-600 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
        </svg>
        <div>
          <h3 className="text-sm font-semibold text-green-900">Recovery Action Executed</h3>
          <p className="text-sm text-green-700 mt-1">A recovery strategy has already been approved and recorded for this exception.</p>
        </div>
      </div>
    );
  }

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await generateRecoveryOptions(exceptionId);
      setOptions(res.options);
    } catch (err: unknown) {
      console.error(err);
      setError("Failed to generate recovery options.");
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async () => {
    if (!selectedOption) return;
    setApproving(true);
    try {
      await approveRecoveryOption(exceptionId, selectedOption.id, `Selected strategy: ${selectedOption.title}`);
      setShowModal(false);
      // Refresh the page to show the updated status
      router.refresh();
    } catch (err: unknown) {
      console.error(err);
      setError("Failed to approve the recovery option.");
      setApproving(false);
    }
  };

  return (
    <div className="mt-8 space-y-6">
      {/* Generate Options Trigger */}
      {options.length === 0 && !loading && (
        <div className="flex justify-end pt-4 border-t border-slate-200">
          <button 
            onClick={handleGenerate}
            className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-md hover:bg-slate-800 shadow-sm"
          >
            Generate Recovery Options
          </button>
        </div>
      )}

      {loading && (
        <div className="text-center py-10 border-t border-slate-200">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-slate-900 mx-auto mb-4"></div>
          <p className="text-slate-600 font-medium animate-pulse text-sm">Evaluating operational constraints & generating strategies...</p>
        </div>
      )}

      {error && <p className="text-red-600 text-sm mt-4 text-right">{error}</p>}

      {/* Comparison View */}
      {options.length > 0 && (
        <div className="pt-8 border-t border-slate-200">
          <h3 className="text-lg font-medium text-slate-900 mb-6">Compare Recovery Options</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {options.map((opt) => (
              <div 
                key={opt.id} 
                onClick={() => setSelectedOption(opt)}
                className={`relative bg-white rounded-lg border-2 p-6 cursor-pointer transition-all ${
                  selectedOption?.id === opt.id 
                    ? 'border-indigo-600 shadow-md ring-1 ring-indigo-600' 
                    : 'border-slate-200 hover:border-slate-300 shadow-sm'
                }`}
              >
                {selectedOption?.id === opt.id && (
                  <div className="absolute top-4 right-4 text-indigo-600">
                    <svg className="h-6 w-6" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                    </svg>
                  </div>
                )}
                <div className="mb-4 pr-8">
                  <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">{opt.strategy}</span>
                  <h4 className="text-lg font-semibold text-slate-900 mt-1">{opt.title}</h4>
                  <p className="text-sm text-slate-600 mt-2">{opt.description}</p>
                </div>
                
                <div className="space-y-3 mb-6">
                  <div className="flex justify-between items-center text-sm border-b border-slate-100 pb-2">
                    <span className="text-slate-500">Est. Recovery Time</span>
                    <span className="font-medium">{opt.estimated_recovery_time}</span>
                  </div>
                  <div className="flex justify-between items-center text-sm border-b border-slate-100 pb-2">
                    <span className="text-slate-500">Est. Cost</span>
                    <span className="font-medium text-red-600">{opt.estimated_cost}</span>
                  </div>
                  <div className="flex justify-between items-center text-sm border-b border-slate-100 pb-2">
                    <span className="text-slate-500">Feasibility</span>
                    <span className={`font-medium ${opt.feasibility === 'High' ? 'text-green-600' : 'text-amber-600'}`}>{opt.feasibility}</span>
                  </div>
                </div>

                <div className="text-sm">
                  <span className="block font-medium text-slate-700 mb-1">Required Actions:</span>
                  <ul className="list-disc list-inside text-slate-600 space-y-0.5">
                    {opt.required_actions.map((act: string, idx: number) => <li key={idx}>{act}</li>)}
                  </ul>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-8 flex justify-end">
            <button 
              disabled={!selectedOption}
              onClick={() => setShowModal(true)}
              className="px-6 py-2.5 bg-indigo-600 text-white font-medium rounded-md hover:bg-indigo-700 shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Review & Approve Selected
            </button>
          </div>
        </div>
      )}

      {/* Approval Modal */}
      {showModal && selectedOption && (
        <div className="fixed inset-0 z-50 overflow-y-auto flex items-center justify-center">
          <div className="fixed inset-0 bg-slate-900 bg-opacity-50 transition-opacity" onClick={() => !approving && setShowModal(false)}></div>
          
          <div className="relative bg-white rounded-lg shadow-xl w-full max-w-lg p-6 overflow-hidden">
            <div className="flex items-center gap-3 mb-4">
              <div className="bg-amber-100 p-2 rounded-full">
                <svg className="h-6 w-6 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <h3 className="text-lg font-bold text-slate-900">Confirm Recovery Approval</h3>
            </div>
            
            <p className="text-sm text-slate-600 mb-6">
              You are approving the execution of the following recovery strategy. This action will be recorded in the audit log and the exception status will be updated to <span className="font-semibold">Action Executed</span>.
            </p>

            <div className="bg-slate-50 border border-slate-200 rounded-md p-4 mb-6">
              <h4 className="font-semibold text-slate-900 text-sm mb-1">{selectedOption.title}</h4>
              <p className="text-xs text-slate-500 uppercase tracking-wider mb-3">{selectedOption.strategy}</p>
              
              <div className="space-y-2 text-sm">
                <div className="grid grid-cols-3"><span className="text-slate-500">Est. Cost:</span><span className="col-span-2 font-medium">{selectedOption.estimated_cost}</span></div>
                <div className="grid grid-cols-3"><span className="text-slate-500">Benefit:</span><span className="col-span-2">{selectedOption.expected_benefit}</span></div>
                <div className="grid grid-cols-3"><span className="text-slate-500">Risks:</span><span className="col-span-2 text-red-600">{selectedOption.risks}</span></div>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button 
                disabled={approving}
                onClick={() => setShowModal(false)}
                className="px-4 py-2 bg-white border border-slate-300 text-slate-700 font-medium rounded-md hover:bg-slate-50 text-sm"
              >
                Cancel
              </button>
              <button 
                disabled={approving}
                onClick={handleApprove}
                className="px-4 py-2 bg-indigo-600 text-white font-medium rounded-md hover:bg-indigo-700 text-sm disabled:opacity-50 flex items-center gap-2"
              >
                {approving && <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>}
                {approving ? 'Approving...' : 'Confirm & Approve'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
