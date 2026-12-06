/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchMetrics, fetchActivity } from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import Link from 'next/link';
import Image from 'next/image';

function ArrowIcon() {
  return (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" d="M17 8l4 4m0 0l-4 4m4-4H3" />
    </svg>
  );
}

function ActivityIcon({ type }: { type: string }) {
  const paths: Record<string, string> = {
    exception_created: "M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z",
    impact_analyzed: "M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z",
    recovery_generated: "M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z",
    recovery_approved: "M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
    recovery_rejected: "M6 18L18 6M6 6l12 12",
    execution_simulated: "M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
  };
  const path = paths[type] || "M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z";
  return (
    <div className="w-9 h-9 rounded-xl bg-ink flex items-center justify-center flex-shrink-0">
      <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" strokeWidth={1.8} viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" d={path} />
      </svg>
    </div>
  );
}

export default function OverviewPage() {
  const { user } = useAuth();
  const [metrics, setMetrics] = useState<any>(null);
  const [activity, setActivity] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([fetchMetrics(), fetchActivity()])
      .then(([m, a]) => {
        setMetrics(m);
        setActivity(a);
      })
      .catch(() => setError('Unable to connect to the backend data service.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="pt-12 text-center text-[#B5AF9D]">Loading...</div>;
  }
  if (error) {
    return (
      <div className="mt-6 bg-red-50 border border-red-200 text-red-600 p-4 rounded-2xl">
        {error} Ensure the backend is running on port 8000.
      </div>
    );
  }

  const firstName = user?.name?.split(' ')[0] || 'there';

  return (
    <div className="space-y-6 pt-2">
      {/* Hero + module cards row */}
      <div className="grid grid-cols-1 lg:grid-cols-[1.3fr_2fr] gap-5">
        <div className="relative bg-cream-dark rounded-3xl p-8 flex flex-col justify-between min-h-[220px] overflow-hidden">
          <svg className="absolute top-4 right-6 w-20 h-20 opacity-40" viewBox="0 0 80 80" fill="none">
            <path d="M8 40c10 0 10-24 20-24s10 24 20 24 10-24 20-24" stroke="#F5B82E" strokeWidth="2.5" strokeLinecap="round" />
          </svg>
          <div className="relative">
            <p className="text-sm text-[#8D876F] font-medium mb-2">Hello, {firstName}!</p>
            <h1 className="text-3xl font-bold text-ink leading-tight">
              {metrics.active_exceptions} exception{metrics.active_exceptions === 1 ? '' : 's'} need{metrics.active_exceptions === 1 ? 's' : ''} your attention
            </h1>
          </div>
          <Link
            href="/exceptions"
            className="mt-6 inline-flex items-center gap-2 bg-ink text-white font-medium text-sm px-5 py-3 rounded-full w-fit hover:bg-black transition-colors"
          >
            View Exceptions
            <ArrowIcon />
          </Link>
        </div>

        <div className="grid grid-cols-3 gap-5">
          <div className="relative rounded-3xl overflow-hidden min-h-[220px] p-6" style={{ backgroundColor: '#FBC009' }}>
            <div className="relative z-10">
              <span className="text-xs font-bold text-ink/60">01</span>
              <div className="mt-2">
                <div className="text-3xl font-bold text-ink">{metrics.active_exceptions}</div>
                <div className="text-sm font-semibold text-ink/80">Active Exceptions</div>
              </div>
            </div>
            <div className="absolute bottom-0 right-0 w-44 h-44">
              <Image src="/illustrations/exceptions_tight.png" alt="" fill sizes="176px" className="object-contain object-bottom" />
            </div>
          </div>
          <div className="relative rounded-3xl overflow-hidden min-h-[220px] p-6" style={{ backgroundColor: '#916DE3' }}>
            <div className="relative z-10">
              <span className="text-xs font-bold text-white/60">02</span>
              <div className="mt-2">
                <div className="text-3xl font-bold text-white">{metrics.inventory_health}%</div>
                <div className="text-sm font-semibold text-white/85">Inventory Health</div>
              </div>
            </div>
            <div className="absolute bottom-0 right-0 w-44 h-44">
              <Image src="/illustrations/inventory_tight.png" alt="" fill sizes="176px" className="object-contain object-bottom" />
            </div>
          </div>
          <div className="relative rounded-3xl overflow-hidden min-h-[220px] p-6" style={{ backgroundColor: '#1A191B' }}>
            <div className="relative z-10">
              <span className="text-xs font-bold text-white/50">03</span>
              <div className="mt-2">
                <div className="text-3xl font-bold text-white">{metrics.total_suppliers}</div>
                <div className="text-sm font-semibold text-white/80">Total Suppliers</div>
              </div>
            </div>
            <div className="absolute bottom-0 right-0 w-44 h-44">
              <Image src="/illustrations/suppliers_tight.png" alt="" fill sizes="176px" className="object-contain object-bottom" />
            </div>
          </div>
        </div>
      </div>

      {/* Wholesale ERP Business Overview Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Link href="/sales" className="bg-white rounded-2xl border border-[#EAE2D0] p-5 hover:border-[#8D7FEC] transition-colors">
          <div className="text-xs font-semibold text-[#B5AF9D] uppercase">Sales Revenue</div>
          <div className="text-2xl font-bold text-ink mt-1">₹{Number(metrics.sales_revenue || 0).toLocaleString()}</div>
          <div className="text-xs text-[#6B6657] mt-1">{metrics.pending_orders || 0} pending • {metrics.delivered_orders || 0} delivered</div>
        </Link>
        <Link href="/finance" className="bg-white rounded-2xl border border-[#EAE2D0] p-5 hover:border-[#8D7FEC] transition-colors">
          <div className="text-xs font-semibold text-[#B5AF9D] uppercase">Cash Balance</div>
          <div className="text-2xl font-bold text-emerald-700 mt-1">₹{Number(metrics.cash_balance || 0).toLocaleString()}</div>
          <div className="text-xs text-[#6B6657] mt-1">Operating bank liquidity</div>
        </Link>
        <Link href="/receivables" className="bg-white rounded-2xl border border-[#EAE2D0] p-5 hover:border-[#8D7FEC] transition-colors">
          <div className="text-xs font-semibold text-[#B5AF9D] uppercase">Receivables / Payables</div>
          <div className="text-lg font-bold text-ink mt-1">AR ₹{Number(metrics.receivables || 0).toLocaleString()}</div>
          <div className="text-xs text-amber-700 mt-1">AP ₹{Number(metrics.payables || 0).toLocaleString()}</div>
        </Link>
        <Link href="/inventory" className="bg-white rounded-2xl border border-[#EAE2D0] p-5 hover:border-[#8D7FEC] transition-colors">
          <div className="text-xs font-semibold text-[#B5AF9D] uppercase">Inventory Value</div>
          <div className="text-2xl font-bold text-ink mt-1">₹{Number(metrics.stock_value || 0).toLocaleString()}</div>
          <div className="text-xs text-red-600 mt-1">{metrics.low_stock_count || 0} low/critical SKUs • {metrics.unread_notifications || 0} alerts</div>
        </Link>
      </div>

      {/* Activity + attention panel */}
      <div className="grid grid-cols-1 lg:grid-cols-[2fr_1.1fr] gap-5">
        <div className="relative rounded-3xl border border-[#EAE2D0] p-7 overflow-hidden" style={{ backgroundColor: '#FDF6E6' }}>
          <Image src="/illustrations/warehouse_banner.png" alt="" fill sizes="(max-width: 1024px) 100vw, 60vw" className="object-cover object-right" />
          <div className="absolute inset-0 bg-gradient-to-r from-[#FDF6E6] via-[#FDF6E6]/95 to-[#FDF6E6]/40" />

          <div className="relative z-10">
            <div className="mb-5">
              <p className="text-xs text-[#8D876F] font-semibold uppercase tracking-wider mb-1">Live feed</p>
              <h2 className="text-lg font-bold text-ink">Recent Supply Chain Activity</h2>
            </div>

            {activity.length === 0 ? (
              <div className="py-10 text-center text-[#B5AF9D] text-sm">No recent activity.</div>
            ) : (
              <ul className="space-y-1">
                {activity.map((act: any) => (
                  <li key={act.id}>
                    <Link
                      href={act.exception_id ? `/exceptions/${act.exception_id}` : '#'}
                      className="flex items-start gap-4 py-3 px-2 -mx-2 rounded-xl hover:bg-white/70 transition-colors"
                    >
                      <ActivityIcon type={act.type} />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-ink">{act.description}</p>
                        <p className="text-xs text-[#B5AF9D] mt-0.5">
                          {new Date(act.timestamp).toLocaleString()}
                        </p>
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        <div className="bg-cream-dark rounded-3xl border border-[#EAE2D0] p-7">
          <div className="flex items-center justify-between mb-5">
            <h2 className="text-lg font-bold text-ink">System</h2>
            <Link href="/exceptions" className="text-xs font-semibold text-[#8D7FEC] hover:text-[#5B4FD6]">See all</Link>
          </div>

          <div className="space-y-3">
            <div className="bg-[#FAF7EF] rounded-2xl p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Image src="/illustrations/nav_suppliers.png" alt="" width={36} height={36} className="rounded-xl flex-shrink-0" />
                <div>
                  <div className="text-xs text-[#B5AF9D] font-medium mb-0.5">Suppliers</div>
                  <div className="text-sm font-semibold text-ink">{metrics.total_suppliers} active</div>
                </div>
              </div>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-700 text-xs font-semibold">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" /> Healthy
              </span>
            </div>
            <div className="bg-[#FAF7EF] rounded-2xl p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Image src="/illustrations/nav_inventory.png" alt="" width={36} height={36} className="rounded-xl flex-shrink-0" />
                <div>
                  <div className="text-xs text-[#B5AF9D] font-medium mb-0.5">Inventory</div>
                  <div className="text-sm font-semibold text-ink">{metrics.inventory_health}% healthy</div>
                </div>
              </div>
              <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold ${
                metrics.inventory_health >= 80 ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'
              }`}>
                <span className={`w-1.5 h-1.5 rounded-full ${metrics.inventory_health >= 80 ? 'bg-emerald-500' : 'bg-amber-500'}`} />
                {metrics.inventory_health >= 80 ? 'Healthy' : 'Watch'}
              </span>
            </div>
            <div className="bg-[#FAF7EF] rounded-2xl p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Image src="/illustrations/nav_exceptions.png" alt="" width={36} height={36} className="rounded-xl flex-shrink-0" />
                <div>
                  <div className="text-xs text-[#B5AF9D] font-medium mb-0.5">Exceptions</div>
                  <div className="text-sm font-semibold text-ink">{metrics.active_exceptions} active</div>
                </div>
              </div>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-red-100 text-red-700 text-xs font-semibold">
                <span className="w-1.5 h-1.5 rounded-full bg-red-500" /> Review
              </span>
            </div>
          </div>

          <Link
            href="/exceptions/register"
            className="mt-5 flex items-center justify-center gap-2 bg-mustard text-ink font-semibold text-sm px-5 py-3 rounded-full hover:bg-mustard-dark transition-colors"
          >
            Register New Exception
          </Link>
        </div>
      </div>
    </div>
  );
}
