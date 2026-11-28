'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import React from 'react';

const NAVIGATION = [
  {
    section: "OPERATIONS",
    items: [
      { name: "Overview", href: "/" },
      { name: "Exceptions", href: "/exceptions" },
      { name: "Suppliers", href: "/suppliers" },
      { name: "Inventory", href: "/inventory" },
      { name: "Warehouses", href: "/warehouses" },
      { name: "Purchase Orders", href: "/purchase-orders" },
    ]
  },
  {
    section: "INTELLIGENCE",
    items: [
      { name: "AI Insights", href: "/ai-insights" },
      { name: "Simulations", href: "/simulations" },
    ]
  },
  {
    section: "GOVERNANCE",
    items: [
      { name: "Approvals", href: "/approvals" },
      { name: "Audit Trail", href: "/audit-trail" },
    ]
  }
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 bg-slate-900 text-slate-300 flex-shrink-0 hidden md:flex flex-col h-full border-r border-slate-800">
      <div className="p-6">
        <h1 className="text-white text-xl font-bold tracking-tight">AI Supply Chain</h1>
        <p className="text-slate-500 text-xs mt-1 uppercase tracking-wider font-semibold">Orchestration</p>
      </div>
      
      <div className="flex-1 overflow-y-auto px-4 py-2 space-y-6">
        {NAVIGATION.map((group) => (
          <div key={group.section}>
            <h3 className="px-2 text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
              {group.section}
            </h3>
            <ul className="space-y-1">
              {group.items.map((item) => {
                const isActive = pathname === item.href || (item.href !== '/' && pathname.startsWith(item.href));
                return (
                  <li key={item.name}>
                    <Link 
                      href={item.href}
                      className={`block px-2 py-1.5 rounded-md text-sm transition-colors ${isActive ? 'bg-indigo-600 text-white font-medium' : 'hover:bg-slate-800 hover:text-white'}`}
                    >
                      {item.name}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>

      <div className="p-4 border-t border-slate-800 space-y-1">
        <Link href="/settings" className="block px-2 py-1.5 rounded-md text-sm hover:bg-slate-800 hover:text-white transition-colors">Settings</Link>
        <button className="w-full text-left px-2 py-1.5 rounded-md text-sm hover:bg-slate-800 hover:text-white transition-colors flex items-center gap-2">
          <div className="w-5 h-5 rounded-full bg-slate-700 flex items-center justify-center text-xs text-white">PS</div>
          Planner Profile
        </button>
      </div>
    </aside>
  );
}
