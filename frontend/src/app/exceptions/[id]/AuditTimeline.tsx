/* eslint-disable @typescript-eslint/no-explicit-any */
import React from 'react';

export default function AuditTimeline({ events }: { events: any[] }) {
  if (!events || events.length === 0) {
    return (
      <div className="bg-slate-50 border border-slate-200 rounded-lg p-6 text-center text-slate-500 text-sm">
        No audit events recorded for this exception.
      </div>
    );
  }

  const getEventIcon = (type: string) => {
    switch (type) {
      case 'exception_created':
        return (
          <div className="h-8 w-8 rounded-full bg-red-100 flex items-center justify-center ring-8 ring-white">
            <svg className="h-4 w-4 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
        );
      case 'impact_analyzed':
      case 'recovery_generated':
        return (
          <div className="h-8 w-8 rounded-full bg-indigo-100 flex items-center justify-center ring-8 ring-white">
            <svg className="h-4 w-4 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
        );
      case 'recovery_approved':
        return (
          <div className="h-8 w-8 rounded-full bg-green-100 flex items-center justify-center ring-8 ring-white">
            <svg className="h-4 w-4 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
        );
      default:
        return (
          <div className="h-8 w-8 rounded-full bg-slate-100 flex items-center justify-center ring-8 ring-white">
            <svg className="h-4 w-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        );
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-sm border border-slate-200 overflow-hidden mt-8">
      <div className="px-6 py-4 border-b border-slate-200">
        <h3 className="text-lg font-medium text-slate-900">Audit History & Timeline</h3>
      </div>
      <div className="p-6">
        <div className="flow-root">
          <ul className="-mb-8">
            {events.map((event, eventIdx) => (
              <li key={event.id}>
                <div className="relative pb-8">
                  {eventIdx !== events.length - 1 ? (
                    <span className="absolute top-4 left-4 -ml-px h-full w-0.5 bg-slate-200" aria-hidden="true"></span>
                  ) : null}
                  <div className="relative flex space-x-4">
                    <div>{getEventIcon(event.event_type)}</div>
                    <div className="flex min-w-0 flex-1 justify-between space-x-4 pt-1.5">
                      <div>
                        <p className="text-sm font-semibold text-slate-900">{event.title}</p>
                        <p className="text-sm text-slate-600 mt-1">{event.description}</p>
                        {event.metadata && Object.keys(event.metadata).length > 0 && (
                          <div className="mt-2 bg-slate-50 border border-slate-200 rounded p-2 text-xs text-slate-600">
                            {JSON.stringify(event.metadata, null, 2)}
                          </div>
                        )}
                      </div>
                      <div className="whitespace-nowrap text-right text-xs text-slate-500">
                        <div className="font-medium text-slate-700">{event.actor}</div>
                        <div>{new Date(event.timestamp).toLocaleString()}</div>
                        {event.new_status && event.new_status !== event.previous_status && (
                          <div className="mt-1 inline-flex items-center px-2 py-0.5 rounded text-[10px] font-medium bg-slate-100 text-slate-800">
                            → {event.new_status}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
