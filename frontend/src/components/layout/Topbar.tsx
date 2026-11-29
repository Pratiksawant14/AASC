"use client";

import React, { useEffect, useState } from 'react';
import Image from 'next/image';
import { useAuth } from '@/contexts/AuthContext';
import { useRouter } from 'next/navigation';
import { fetchMetrics } from '@/lib/api';

const AVATAR_BY_GENDER: Record<string, string> = {
  male: '/illustrations/avatar_male.png',
  female: '/illustrations/avatar_female.png',
};

export function Topbar() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [metrics, setMetrics] = useState<{ active_exceptions?: number; inventory_health?: number } | null>(null);

  useEffect(() => {
    fetchMetrics().then(setMetrics).catch(() => {});
  }, []);

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  return (
    <header className="h-20 bg-cream flex items-center justify-between px-8 flex-shrink-0">
      <div className="flex items-center gap-4 flex-1 max-w-md">
        <div className="flex items-center gap-2.5 text-[#B5AF9D] bg-white px-4 py-2.5 rounded-full border border-[#EAE2D0] text-sm w-full">
          <svg className="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <span>Search exceptions, suppliers, POs...</span>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {metrics && (
          <>
            <div className="hidden sm:flex items-center gap-2 bg-white border border-[#EAE2D0] rounded-full px-3.5 py-2 text-sm font-medium text-ink">
              <span className="w-2 h-2 rounded-full bg-red-400" />
              {metrics.active_exceptions} active
            </div>
            <div className="hidden sm:flex items-center gap-2 bg-white border border-[#EAE2D0] rounded-full px-3.5 py-2 text-sm font-medium text-ink">
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              {metrics.inventory_health}% healthy
            </div>
          </>
        )}

        {user && (
          <div className="flex items-center gap-3 pl-3">
            {user.gender && AVATAR_BY_GENDER[user.gender] ? (
              <Image
                src={AVATAR_BY_GENDER[user.gender]}
                alt={user.name}
                width={40}
                height={40}
                className="h-10 w-10 rounded-full object-cover border border-[#EAE2D0]"
              />
            ) : (
              <div className="h-10 w-10 rounded-full bg-lavender-dark flex items-center justify-center text-white font-bold text-sm">
                {user.name.charAt(0)}
              </div>
            )}
            <div className="hidden lg:block">
              <div className="text-sm font-semibold text-ink leading-tight">{user.name}</div>
              <button onClick={handleLogout} className="text-xs text-[#B5AF9D] hover:text-ink transition-colors">
                Log out
              </button>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}
