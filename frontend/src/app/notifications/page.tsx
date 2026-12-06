/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchNotifications, markNotificationRead } from '@/lib/api';

export default function NotificationsPage() {
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    fetchNotifications().then(setItems).finally(() => setLoading(false));
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  const markRead = async (id: string) => {
    await markNotificationRead(id);
    load();
  };

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Notifications...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Notifications &amp; Alerts</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Real-time operational alerts across Inventory, Finance, Procurement, and AI Risks.</p>
      </div>

      <div className="space-y-3">
        {items.map((n) => (
          <div key={n.id} className={`rounded-2xl border p-5 flex justify-between items-start gap-4 ${n.is_read ? 'bg-[#FAF7EF] border-[#EAE2D0] opacity-75' : 'bg-white border-[#EAE2D0]'}`}>
            <div>
              <div className="flex items-center gap-2">
                <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                  n.severity === 'Critical' ? 'bg-red-100 text-red-700' :
                  n.severity === 'Warning' ? 'bg-amber-100 text-amber-800' : 'bg-lavender text-[#5B4FD6]'
                }`}>{n.severity}</span>
                <span className="text-xs text-[#B5AF9D] font-medium">{n.module}</span>
                <span className="text-xs text-[#C9C3B3]">{new Date(n.created_at).toLocaleString()}</span>
              </div>
              <h3 className="font-semibold text-ink mt-1.5">{n.title}</h3>
              <p className="text-sm text-[#6B6657] mt-0.5">{n.message}</p>
            </div>
            {!n.is_read && (
              <button onClick={() => markRead(n.id)} className="px-3 py-1.5 bg-ink text-white rounded-lg text-xs font-medium hover:bg-black whitespace-nowrap">
                Mark Read
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
