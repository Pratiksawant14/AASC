/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import {
  fetchAnalytics, fetchFinanceOverview, fetchDecisionPortfolio,
  fetchCashForecast, fetchCausalGraph,
} from '@/lib/api';

export default function WorkingCapitalPage() {
  const [analytics, setAnalytics] = useState<any>(null);
  const [finance, setFinance] = useState<any>(null);
  const [portfolio, setPortfolio] = useState<any>(null);
  const [forecast, setForecast] = useState<any>(null);
  const [causal, setCausal] = useState<any>(null);
  const [conservative, setConservative] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = (isConservative: boolean) => {
    setLoading(true);
    Promise.all([
      fetchAnalytics(),
      fetchFinanceOverview(),
      fetchDecisionPortfolio(isConservative),
      fetchCashForecast(),
      fetchCausalGraph(),
    ])
      .then(([a, f, p, fc, cg]) => {
        setAnalytics(a);
        setFinance(f);
        setPortfolio(p);
        setForecast(fc);
        setCausal(cg);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load(conservative);
  }, [conservative]);

  if (loading || !portfolio || !forecast) {
    return <div className="p-10 text-center text-[#B5AF9D]">Solving Joint Working Capital Portfolio...</div>;
  }

  return (
    <div className="space-y-6 pt-2">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-ink">Working Capital Optimization &amp; Decision Brief</h1>
          <p className="text-[#B5AF9D] text-sm mt-1">
            Joint MILP capital-allocation across Procurement, Sales, Receivables, Payables &amp; Warehouses.
          </p>
        </div>
        <button
          onClick={() => setConservative(!conservative)}
          className={`px-4 py-2 rounded-full text-xs font-semibold transition-colors ${
            conservative ? 'bg-amber-600 text-white' : 'bg-lavender text-[#5B4FD6]'
          }`}
        >
          {conservative ? 'Mode: Conservative Stress (P10 Inflows)' : 'Mode: Base Case (P50 Inflows)'}
        </button>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Investable Cash Above Reserve</div>
          <div className="text-2xl font-bold text-emerald-700 mt-1">₹{portfolio.investable_cash.toLocaleString()}</div>
          <div className="text-xs text-[#6B6657] mt-1">Bank ₹{portfolio.confirmed_cash.toLocaleString()} − Reserve ₹{portfolio.min_operating_reserve.toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Uncoordinated Dept. Demand</div>
          <div className="text-2xl font-bold text-red-600 mt-1">
            Breach ₹{portfolio.unconstrained_cash_breach.toLocaleString()}
          </div>
          <div className="text-xs text-[#6B6657] mt-1">If all departments act independently</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">MILP Joint Portfolio Value</div>
          <div className="text-2xl font-bold text-[#5B4FD6] mt-1">₹{portfolio.total_business_value.toLocaleString()}</div>
          <div className="text-xs text-emerald-700 mt-1">₹0 Cash Breach • Ending Cash ₹{portfolio.projected_ending_cash.toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#EAE2D0] p-5">
          <div className="text-xs text-[#B5AF9D] uppercase font-semibold">Dead Stock Locked Capital</div>
          <div className="text-2xl font-bold text-ink mt-1">₹{analytics.dead_stock_value.toLocaleString()}</div>
          <div className="text-xs text-[#6B6657] mt-1">Net Working Capital ₹{finance.working_capital.toLocaleString()}</div>
        </div>
      </div>

      {/* Selected Joint MILP Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-base font-bold text-ink">Recommended Capital-Feasible Actions ({portfolio.selected_actions.length})</h3>
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
              {portfolio.savepoint_verification?.feasible ? 'SAVEPOINT Verified' : 'Check Needed'}
            </span>
          </div>
          <div className="space-y-2.5">
            {portfolio.selected_actions.map((a: any) => (
              <div key={a.id} className="bg-[#FAF7EF] border border-[#EAE2D0] rounded-2xl p-3.5 flex justify-between items-center gap-3 text-sm">
                <div>
                  <span className="text-[11px] font-bold uppercase text-[#5B4FD6]">{a.department}</span>
                  <div className="font-medium text-ink">{a.title}</div>
                </div>
                <div className="text-right whitespace-nowrap">
                  <div className={`font-bold ${a.cash_impact >= 0 ? 'text-emerald-700' : 'text-amber-700'}`}>
                    {a.cash_impact >= 0 ? `+₹${a.cash_impact.toLocaleString()}` : `-₹${Math.abs(a.cash_impact).toLocaleString()}`}
                  </div>
                  <div className="text-xs text-[#B5AF9D]">Val: ₹{a.business_value.toLocaleString()}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 30-Day Rolling Cash Forecast */}
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-4">
          <h3 className="text-base font-bold text-ink">30-Day Probabilistic Cash Forecast</h3>
          <div className="space-y-3">
            {forecast.projections.map((p: any) => (
              <div key={p.horizon_days} className="border border-[#F2EDE1] rounded-2xl p-4 text-sm">
                <div className="flex justify-between font-semibold text-ink">
                  <span>{p.horizon_days}-Day Horizon</span>
                  <span className={p.reserve_shortfall_p10 > 0 ? 'text-red-600' : 'text-emerald-700'}>
                    P10 Ending: ₹{p.projected_cash_p10.toLocaleString()}
                  </span>
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs text-[#6B6657] mt-2">
                  <div>Base Inflows (P50): ₹{p.expected_inflows_p50.toLocaleString()}</div>
                  <div>Stress Inflows (P10): ₹{p.conservative_inflows_p10.toLocaleString()}</div>
                  <div>Outflows: ₹{p.committed_outflows.toLocaleString()}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Causal Cascade Links */}
      {causal?.links?.length > 0 && (
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-3">
          <h3 className="text-base font-bold text-ink">Causal Exception Cascade Links ({causal.links.length})</h3>
          <div className="space-y-2 text-sm">
            {causal.links.map((l: any) => (
              <div key={l.id} className="bg-[#FAF7EF] rounded-xl p-3 border border-[#F2EDE1] flex flex-col md:flex-row md:justify-between gap-2">
                <div>
                  <span className={`px-2 py-0.5 rounded text-[11px] font-semibold mr-2 ${
                    l.relationship_type === 'verified_causal' ? 'bg-lavender text-[#5B4FD6]' : 'bg-amber-100 text-amber-800'
                  }`}>
                    {l.relationship_type === 'verified_causal' ? 'Verified Causal' : 'Suspected Cash Correlation'}
                  </span>
                  <strong className="text-ink">{l.parent_title}</strong> → <span className="text-[#6B6657]">{l.child_title}</span>
                </div>
                <div className="text-xs text-[#B5AF9D]">{l.reason}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
