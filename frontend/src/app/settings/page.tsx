"use client";

import React from 'react';

export default function SettingsPage() {
  return (
    <div className="space-y-6 pt-2 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-ink">ERP &amp; Governance Settings</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Company configuration, GST defaults, and AI orchestration governance rules.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-3">
          <h3 className="font-semibold text-ink">Company &amp; Tax Configuration</h3>
          <div className="text-sm space-y-2 text-[#6B6657]">
            <div className="flex justify-between"><span>Legal Entity</span><span className="font-medium text-ink">Apex ElectroWholesale Pvt. Ltd.</span></div>
            <div className="flex justify-between"><span>Currency</span><span className="font-medium text-ink">INR (₹)</span></div>
            <div className="flex justify-between"><span>Default Electronics GST</span><span className="font-medium text-ink">18% / 28%</span></div>
            <div className="flex justify-between"><span>Standard Credit Terms</span><span className="font-medium text-ink">15 / 30 / 45 Days</span></div>
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-[#EAE2D0] p-6 space-y-3">
          <h3 className="font-semibold text-ink">AI Orchestration Governance</h3>
          <div className="text-sm space-y-2 text-[#6B6657]">
            <div className="flex justify-between"><span>Numeric Calculation Engine</span><span className="font-medium text-emerald-700">Deterministic Python</span></div>
            <div className="flex justify-between"><span>Human Approval Gate</span><span className="font-medium text-emerald-700">Strictly Enforced (HTTP 409)</span></div>
            <div className="flex justify-between"><span>Unsupervised Auto-Approval</span><span className="font-medium text-ink">Disabled</span></div>
            <div className="flex justify-between"><span>External ERP Write Mode</span><span className="font-medium text-[#5B4FD6]">Internal Sync + Simulated</span></div>
          </div>
        </div>
      </div>
    </div>
  );
}
