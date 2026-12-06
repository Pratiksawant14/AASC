/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchUsers } from '@/lib/api';

export default function UsersPage() {
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchUsers().then(setUsers).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-center text-[#B5AF9D]">Loading Users &amp; Roles...</div>;

  return (
    <div className="space-y-6 pt-2">
      <div>
        <h1 className="text-2xl font-bold text-ink">Users &amp; Roles</h1>
        <p className="text-[#B5AF9D] text-sm mt-1">Authenticated ERP operators and governance roles.</p>
      </div>

      <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-[#FAF7EF] text-xs text-[#8D876F] uppercase border-b border-[#EAE2D0]">
            <tr>
              <th className="px-6 py-3.5">User ID</th>
              <th className="px-6 py-3.5">Name</th>
              <th className="px-6 py-3.5">Email</th>
              <th className="px-6 py-3.5">Role</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F2EDE1]">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-6 py-4 font-mono text-xs text-[#6B6657]">{u.id}</td>
                <td className="px-6 py-4 font-semibold text-ink">{u.name}</td>
                <td className="px-6 py-4 text-[#6B6657]">{u.email}</td>
                <td className="px-6 py-4">
                  <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-lavender text-[#5B4FD6]">{u.role}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
