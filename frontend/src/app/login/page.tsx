/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useRouter } from 'next/navigation';
import { API_BASE } from '@/lib/api';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please enter both email and password.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      });

      if (!res.ok) {
        throw new Error('Invalid credentials');
      }

      const data = await res.json();
      login(data.token, data.user);
      router.push('/');
    } catch (err: any) {
      setError(err.message || 'Login failed. Please try again.');
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-cream flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <h1 className="text-3xl font-bold text-ink tracking-tight">AASC</h1>
        <h2 className="mt-3 text-center text-sm font-medium text-[#B5AF9D]">
          Sign in to your supply chain workspace
        </h2>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-white py-8 px-8 sm:rounded-3xl border border-[#EAE2D0]">
          <form className="space-y-5" onSubmit={handleSubmit}>
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-ink mb-1.5">
                Email address
              </label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="appearance-none block w-full px-4 py-2.5 border border-[#EAE2D0] rounded-xl placeholder-[#C9C3B3] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent text-sm bg-[#FAF7EF]"
                placeholder="planner@aasc.com"
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-ink mb-1.5">
                Password
              </label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="appearance-none block w-full px-4 py-2.5 border border-[#EAE2D0] rounded-xl placeholder-[#C9C3B3] focus:outline-none focus:ring-2 focus:ring-[#8D7FEC] focus:border-transparent text-sm bg-[#FAF7EF]"
                placeholder="password"
              />
            </div>

            {error && (
              <div className="rounded-xl bg-red-50 p-3.5">
                <p className="text-sm font-medium text-red-700">{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full flex justify-center py-3 px-4 rounded-full text-sm font-semibold text-white bg-ink hover:bg-black transition-colors disabled:opacity-50"
            >
              {loading ? 'Signing in...' : 'Sign in'}
            </button>
          </form>

          <div className="mt-6 border-t border-[#EAE2D0] pt-6">
            <h3 className="text-xs font-semibold text-[#B5AF9D] uppercase tracking-wide mb-3 text-center">Test Accounts</h3>
            <div className="grid grid-cols-2 gap-4 text-xs text-center">
              <div className="bg-[#FAF7EF] rounded-xl p-3">
                <p className="font-bold text-ink">Planner Role</p>
                <p className="text-[#8D876F]">planner@aasc.com</p>
                <p className="text-[#C9C3B3]">password</p>
              </div>
              <div className="bg-[#FAF7EF] rounded-xl p-3">
                <p className="font-bold text-ink">Manager Role</p>
                <p className="text-[#8D876F]">manager@aasc.com</p>
                <p className="text-[#C9C3B3]">password</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
