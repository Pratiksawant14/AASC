/* eslint-disable @typescript-eslint/no-explicit-any */
import React from 'react';

const CheckIcon = (
  <svg className="h-5 w-5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);
const InfoIcon = (
  <svg className="h-5 w-5 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);
const WarnIcon = (
  <svg className="h-5 w-5 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
  </svg>
);
const ErrorIcon = (
  <svg className="h-5 w-5 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
  </svg>
);

const STATUS_INFO: Record<string, { title: string; description: string; color: string; icon: React.ReactNode }> = {
  'Draft': {
    title: 'Analysis Required',
    description: 'This exception has been registered and requires impact analysis to determine downstream risks.',
    color: 'bg-blue-50 text-blue-800 border-blue-200', icon: InfoIcon,
  },
  'Analysis in Progress': {
    title: 'Analysis in Progress',
    description: 'The multi-agent pipeline is computing impact and recovery options.',
    color: 'bg-amber-50 text-amber-800 border-amber-200', icon: WarnIcon,
  },
  'Recommendation Ready': {
    title: 'Recommendation Ready',
    description: 'Impact analysis is complete. No fully feasible recovery option was found — review available options manually.',
    color: 'bg-amber-50 text-amber-800 border-amber-200', icon: WarnIcon,
  },
  'Pending Approval': {
    title: 'Pending Approval',
    description: 'Recovery options have been generated and are awaiting a human decision.',
    color: 'bg-amber-50 text-amber-800 border-amber-200', icon: WarnIcon,
  },
  'Approved': {
    title: 'Approved',
    description: 'A recovery option has been approved by a planner. Execution is being prepared.',
    color: 'bg-green-50 text-green-800 border-green-200', icon: CheckIcon,
  },
  'Execution Prepared': {
    title: 'Execution Prepared',
    description: 'The approved action packet is ready. No live ERP integration exists, so this will be recorded as simulated.',
    color: 'bg-green-50 text-green-800 border-green-200', icon: CheckIcon,
  },
  'Simulated': {
    title: 'Execution Simulated',
    description: 'The approved recovery action has been recorded as a simulated execution — no real ERP transaction occurred.',
    color: 'bg-green-50 text-green-800 border-green-200', icon: CheckIcon,
  },
  'Executed': {
    title: 'Executed',
    description: 'This action was executed against a live external system.',
    color: 'bg-green-50 text-green-800 border-green-200', icon: CheckIcon,
  },
  'Rejected': {
    title: 'Rejected',
    description: 'The proposed recovery option was rejected by a planner.',
    color: 'bg-red-50 text-red-800 border-red-200', icon: ErrorIcon,
  },
  'Failed': {
    title: 'Failed',
    description: 'The analysis or execution pipeline failed. See the agent execution trace and audit history for details.',
    color: 'bg-red-50 text-red-800 border-red-200', icon: ErrorIcon,
  },
  'Cancelled': {
    title: 'Cancelled',
    description: 'This exception was cancelled.',
    color: 'bg-slate-50 text-slate-800 border-slate-200', icon: InfoIcon,
  },
};

export default function ExecutionStatusPanel({ exception }: { exception: any }) {
  const info = STATUS_INFO[exception.status] || {
    title: 'Status: ' + exception.status,
    description: 'No specific action guidance available.',
    color: 'bg-slate-50 text-slate-800 border-slate-200',
    icon: InfoIcon,
  };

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
