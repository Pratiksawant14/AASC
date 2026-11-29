/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState } from 'react';
import { fetchAgentExecutionTrace } from '@/lib/api';

function statusBadge(status: string) {
  const map: Record<string, string> = {
    Completed: 'bg-green-100 text-green-800',
    Running: 'bg-blue-100 text-blue-800',
    Failed: 'bg-red-100 text-red-800',
    Skipped: 'bg-[#F2EDE1] text-[#6B6657]',
    Waiting: 'bg-[#F2EDE1] text-[#B5AF9D]',
  };
  return map[status] || 'bg-[#F2EDE1] text-[#6B6657]';
}

export default function AgentExecutionTrace({ exceptionId, refreshKey }: { exceptionId: string; refreshKey?: number }) {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    fetchAgentExecutionTrace(exceptionId)
      .then(setLogs)
      .catch(() => setError('Unable to load agent execution trace.'))
      .finally(() => setLoading(false));
  }, [exceptionId, refreshKey]);

  if (loading) return <div className="p-6 text-center text-[#B5AF9D] text-sm">Loading agent execution trace...</div>;
  if (error) return <div className="bg-red-50 border border-red-200 text-red-600 p-4 rounded-xl text-sm">{error}</div>;
  if (logs.length === 0) {
    return (
      <div className="bg-[#FAF7EF] border border-[#EAE2D0] rounded-3xl p-6 text-center text-[#B5AF9D] text-sm">
        No agent runs yet. Run &ldquo;Analyze Impact&rdquo; to see the real multi-agent execution trace here.
      </div>
    );
  }

  return (
    <div className="bg-white rounded-3xl border border-[#EAE2D0] overflow-hidden">
      <div className="px-6 py-4 border-b border-[#EAE2D0]">
        <h3 className="text-lg font-medium text-ink">Agent Execution Trace</h3>
        <p className="text-xs text-[#B5AF9D] mt-1">
          Real execution records from the LangGraph orchestration run — not a simulated animation.
        </p>
      </div>
      <div className="p-6 space-y-3">
        {logs.map((log) => (
          <div key={log.id} className="border border-[#EAE2D0] rounded-xl p-4">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono text-[#C9C3B3]">#{log.execution_order}</span>
                  <span className="font-semibold text-ink text-sm">{log.agent_name}</span>
                  <span className={`px-2 py-0.5 rounded text-xs font-medium ${statusBadge(log.status)}`}>{log.status}</span>
                </div>
                {log.output_summary && (
                  <p className="text-sm text-[#6B6657] mt-2">{log.output_summary}</p>
                )}
                {log.error_details && (
                  <p className="text-sm text-red-600 mt-2 font-mono">{log.error_details}</p>
                )}
              </div>
              <div className="text-right text-xs text-[#B5AF9D] whitespace-nowrap">
                {log.duration_ms != null && <div>{log.duration_ms} ms</div>}
                {log.llm_provider && <div>{log.llm_provider} / {log.llm_model}</div>}
                {log.prompt_version && <div className="text-[#C9C3B3]">{log.prompt_version}</div>}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
