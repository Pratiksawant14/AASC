'use client';

import Link from 'next/link';
import Image from 'next/image';
import { usePathname } from 'next/navigation';
import React from 'react';

function Icon({ path, className }: { path: string; className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round">
      <path d={path} />
    </svg>
  );
}

const ICONS = {
  overview: "M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6",
  exceptions: "M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z",
  suppliers: "M3.75 21v-7.5a3 3 0 013-3h10.5a3 3 0 013 3V21M3.75 10.5V6.75A2.25 2.25 0 016 4.5h12a2.25 2.25 0 012.25 2.25v3.75M8.25 21v-4.5a1.5 1.5 0 011.5-1.5h4.5a1.5 1.5 0 011.5 1.5V21",
  inventory: "M20.25 7.5l-8.25 4.5-8.25-4.5m16.5 0l-8.25 4.5m8.25-4.5v9l-8.25 4.5m0-13.5L3.75 7.5m8.25 4.5v9m0-9L3.75 7.5m0 0v9l8.25 4.5",
  warehouses: "M2.25 12l8.954-8.955c.44-.439 1.152-.439 1.591 0L21.75 12M4.5 9.75v10.125c0 .621.504 1.125 1.125 1.125H9.75v-4.875c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125V21h4.125c.621 0 1.125-.504 1.125-1.125V9.75",
  po: "M9 12h6m-6 3h6m-7.5 6.75h9a2.25 2.25 0 002.25-2.25V6.75a2.25 2.25 0 00-2.25-2.25H9.568c-.596 0-1.167.237-1.59.659L4.659 8.48A2.25 2.25 0 004 10.07v9.68a2.25 2.25 0 002.25 2.25z",
  insights: "M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09zM18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 00-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 002.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 002.456 2.456L21.75 6l-1.035.259a3.375 3.375 0 00-2.456 2.456z",
  simulations: "M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75z",
  approvals: "M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
  audit: "M12 7.5h1.5m-1.5 3h1.5m-7.5 3h7.5m-7.5 3h7.5m3-9v12a2.25 2.25 0 01-2.25 2.25H6.75A2.25 2.25 0 014.5 19.5V4.5A2.25 2.25 0 016.75 2.25h7.5l4.5 4.5z",
  settings: "M9.594 3.94c.09-.542.56-.94 1.11-.94h2.593c.55 0 1.02.398 1.11.94l.213 1.281c.063.374.313.686.645.87.074.04.147.083.22.127.325.196.72.257 1.075.124l1.217-.456a1.125 1.125 0 011.37.49l1.296 2.247a1.125 1.125 0 01-.26 1.431l-1.003.827c-.293.24-.438.613-.431.992a6.759 6.759 0 010 .255c-.007.378.138.75.43.99l1.005.828c.424.35.534.955.26 1.43l-1.298 2.247a1.125 1.125 0 01-1.369.491l-1.217-.456c-.355-.133-.75-.072-1.076.124a6.57 6.57 0 01-.22.128c-.331.183-.581.495-.644.869l-.213 1.28c-.09.543-.56.941-1.11.941h-2.594c-.55 0-1.02-.398-1.11-.94l-.213-1.281c-.062-.374-.312-.686-.644-.87a6.52 6.52 0 01-.22-.127c-.325-.196-.72-.257-1.076-.124l-1.217.456a1.125 1.125 0 01-1.369-.49l-1.297-2.247a1.125 1.125 0 01.26-1.431l1.004-.827c.292-.24.437-.613.43-.992a6.932 6.932 0 010-.255c.007-.378-.138-.75-.43-.99l-1.004-.828a1.125 1.125 0 01-.26-1.43l1.297-2.247a1.125 1.125 0 011.37-.491l1.216.456c.356.133.751.072 1.076-.124.072-.044.146-.087.22-.128.332-.183.582-.495.644-.869l.214-1.28z",
};

const NAVIGATION = [
  {
    section: "Operations",
    items: [
      { name: "Overview", href: "/", icon: ICONS.overview },
      { name: "Exceptions", href: "/exceptions", image: "/illustrations/nav_exceptions.png" },
      { name: "Suppliers", href: "/suppliers", image: "/illustrations/nav_suppliers.png" },
      { name: "Inventory", href: "/inventory", image: "/illustrations/nav_inventory.png" },
      { name: "Warehouses", href: "/warehouses", icon: ICONS.warehouses },
      { name: "Purchase Orders", href: "/purchase-orders", icon: ICONS.po },
    ]
  },
  {
    section: "Intelligence",
    items: [
      { name: "AI Insights", href: "/ai-insights", icon: ICONS.insights },
      { name: "Simulations", href: "/simulations", icon: ICONS.simulations },
    ]
  },
  {
    section: "Governance",
    items: [
      { name: "Approvals", href: "/approvals", icon: ICONS.approvals },
      { name: "Audit Trail", href: "/audit-trail", icon: ICONS.audit },
    ]
  }
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 bg-cream flex-shrink-0 hidden md:flex flex-col h-full border-r border-[#EAE2D0]">
      <div className="px-6 pt-7 pb-6">
        <h1 className="text-ink text-xl font-bold tracking-tight">AASC</h1>
        <p className="text-[#A39E8E] text-xs mt-0.5 font-medium">Supply Chain AI</p>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-2 space-y-7">
        {NAVIGATION.map((group) => (
          <div key={group.section}>
            <h3 className="px-3 text-[11px] font-semibold text-[#B5AF9D] uppercase tracking-wider mb-2">
              {group.section}
            </h3>
            <ul className="space-y-1">
              {group.items.map((item) => {
                const isActive = pathname === item.href || (item.href !== '/' && pathname.startsWith(item.href));
                return (
                  <li key={item.name}>
                    <Link
                      href={item.href}
                      className={`flex items-center gap-3 px-3 py-2 rounded-xl text-sm transition-colors ${
                        isActive
                          ? 'bg-lavender text-[#5B4FD6] font-semibold'
                          : 'text-[#6B6657] hover:bg-[#EFE8D8] hover:text-ink'
                      }`}
                    >
                      {item.image ? (
                        <Image src={item.image} alt="" width={20} height={20} className="rounded-md flex-shrink-0" />
                      ) : (
                        <Icon path={item.icon!} className={`w-[18px] h-[18px] flex-shrink-0 ${isActive ? 'text-[#8D7FEC]' : 'text-[#B5AF9D]'}`} />
                      )}
                      {item.name}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>

      <div className="p-4 border-t border-[#EAE2D0] space-y-1">
        <Link href="/settings" className="flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-[#6B6657] hover:bg-[#EFE8D8] hover:text-ink transition-colors">
          <Icon path={ICONS.settings} className="w-[18px] h-[18px] text-[#B5AF9D]" />
          Settings
        </Link>
      </div>
    </aside>
  );
}
