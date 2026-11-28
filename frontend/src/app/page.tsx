/* eslint-disable @typescript-eslint/no-explicit-any */
import React from 'react';
import { fetchMetrics, fetchActivity } from '@/lib/api';
import Link from 'next/link';

export default async function OverviewPage() {
  let metrics;
  let activity;
  let error = null;

  try {
    metrics = await fetchMetrics();
    activity = await fetchActivity();
  } catch (e) {
    error = "Unable to connect to the backend data service.";
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Operations Overview</h1>
          <p className="text-slate-500 mt-1">System health and high-level supply chain status</p>
        </div>
        <div className="flex gap-2">
          <button className="px-4 py-2 bg-white border border-slate-200 text-sm font-medium rounded-md text-slate-700 hover:bg-slate-50 shadow-sm">
            Export Report
          </button>
          <button className="px-4 py-2 bg-indigo-600 text-white text-sm font-medium rounded-md hover:bg-indigo-700 shadow-sm">
            New Exception
          </button>
        </div>
      </div>

      {error ? (
        <div className="bg-red-50 border border-red-200 text-red-600 p-4 rounded-md">
          {error} Ensure the backend is running on port 8000.
        </div>
      ) : (
        <>
          {/* Metric Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-200">
              <h3 className="text-sm font-medium text-slate-500 mb-1">Active Exceptions</h3>
              <p className="text-3xl font-bold text-slate-900">{metrics.active_exceptions}</p>
              <div className="mt-2 text-sm text-red-600 font-medium">
                Requires immediate attention
              </div>
            </div>
            <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-200">
              <h3 className="text-sm font-medium text-slate-500 mb-1">Total Suppliers</h3>
              <p className="text-3xl font-bold text-slate-900">{metrics.total_suppliers}</p>
              <div className="mt-2 text-sm text-slate-500 font-medium">
                Active in network
              </div>
            </div>
            <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-200">
              <h3 className="text-sm font-medium text-slate-500 mb-1">Inventory Health</h3>
              <p className="text-3xl font-bold text-slate-900">{metrics.inventory_health}%</p>
              <div className="mt-2 text-sm text-green-600 font-medium">
                Healthy stock levels
              </div>
            </div>
          </div>

          {/* Recent Activity */}
          <div className="bg-white rounded-lg shadow-sm border border-slate-200 overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200">
              <h3 className="text-lg font-medium text-slate-900">Recent Supply Chain Activity</h3>
            </div>
            <div className="p-0">
              {activity.length === 0 ? (
                <div className="p-6 text-center text-slate-500">No recent activity.</div>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {activity.map((act: any) => (
                    <li key={act.id} className="p-6 hover:bg-slate-50 transition-colors">
                      <div className="flex items-start gap-4">
                        <div className={`mt-1 w-2.5 h-2.5 rounded-full flex-shrink-0 ${
                          act.severity === 'high' ? 'bg-red-500' :
                          act.severity === 'medium' ? 'bg-amber-500' : 'bg-blue-500'
                        }`} />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-slate-900">
                            {act.description}
                          </p>
                          <p className="text-xs text-slate-500 mt-1">
                            {new Date(act.timestamp).toLocaleString()} • {act.type.toUpperCase()}
                          </p>
                        </div>
                        {act.type === 'exception' && (
                          <Link href={`/exceptions/${act.id}`} className="text-sm font-medium text-indigo-600 hover:text-indigo-800">
                            View details
                          </Link>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
