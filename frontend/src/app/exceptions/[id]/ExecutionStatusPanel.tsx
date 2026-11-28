/* eslint-disable @typescript-eslint/no-explicit-any */
import React from 'react';

export default function ExecutionStatusPanel({ exception }: { exception: any }) {
  const getStatusInfo = () => {
    switch(exception.status) {
      case 'Open':
        return {
          title: "Analysis Required",
          description: "This exception has been recorded and requires impact analysis to determine downstream risks.",
          color: "bg-blue-50 text-blue-800 border-blue-200",
          icon: (
            <svg className="h-5 w-5 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          )
        };
      case 'Under Review':
        return {
          title: "Under Review",
          description: "This exception is actively being investigated.",
          color: "bg-amber-50 text-amber-800 border-amber-200",
          icon: (
            <svg className="h-5 w-5 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          )
        };
      case 'Action Executed':
        return {
          title: "Recovery Strategy Approved",
          description: "A recovery option has been approved and recorded. Internal execution logic is monitoring the recovery.",
          color: "bg-green-50 text-green-800 border-green-200",
          icon: (
            <svg className="h-5 w-5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          )
        };
      default:
        return {
          title: "Status: " + exception.status,
          description: "No specific action guidance available.",
          color: "bg-slate-50 text-slate-800 border-slate-200",
          icon: (
            <svg className="h-5 w-5 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          )
        };
    }
  };

  const info = getStatusInfo();

  return (
    <div className={`border rounded-lg p-4 flex items-start gap-4 mb-6 ${info.color}`}>
      <div className="mt-0.5">{info.icon}</div>
      <div className="flex-1">
        <h3 className="text-sm font-semibold">{info.title}</h3>
        <p className="text-sm mt-1 opacity-90">{info.description}</p>
      </div>
      <div className="text-right text-xs opacity-80">
        <div>Last Updated</div>
        <div className="font-medium">{new Date(exception.updated_at).toLocaleString()}</div>
      </div>
    </div>
  );
}
