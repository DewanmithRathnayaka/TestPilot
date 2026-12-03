import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, AlertTriangle, RefreshCw } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { executionApi } from '../api/executionApi';
import { extractApiErrorMessage } from '../api/client';
import { UserExecutionHistoryResponse } from '../types';

type ExecutionFilter = 'all' | 'passed' | 'failed' | 'timed_out';

export const ExecutionsPage: React.FC = () => {
  const navigate = useNavigate();
  const [filter, setFilter] = useState<ExecutionFilter>('all');
  const [page, setPage] = useState<number>(1);
  const [data, setData] = useState<UserExecutionHistoryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadExecutions = async (targetPage: number, targetFilter: ExecutionFilter) => {
    setLoading(true);
    setError(null);
    try {
      const res = await executionApi.listUserExecutions(targetPage, 10, targetFilter);
      setData(res);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadExecutions(page, filter);
  }, [page, filter]);

  const handleFilterChange = (next: ExecutionFilter) => {
    setFilter(next);
    setPage(1);
  };

  const filterButtons: { key: ExecutionFilter; label: string }[] = [
    { key: 'all', label: 'All' },
    { key: 'passed', label: 'Passed' },
    { key: 'failed', label: 'Failed' },
    { key: 'timed_out', label: 'Timed out' },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Test Executions"
        description="Newest-first execution history across all your projects in SQLite."
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={() => loadExecutions(page, filter)}
            disabled={loading}
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        }
      />

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-2">
        {filterButtons.map((btn) => (
          <button
            key={btn.key}
            onClick={() => handleFilterChange(btn.key)}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
              filter === btn.key
                ? 'bg-indigo-600 text-white border-indigo-600'
                : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-100'
            }`}
          >
            {btn.label}
          </button>
        ))}
      </div>

      {loading && <LoadingState message="Loading execution history..." />}

      {!loading && error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3 text-rose-800">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
          <div>
            <h3 className="text-sm font-semibold">Failed to load execution history</h3>
            <p className="text-xs text-rose-700 mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && data && data.items.length === 0 && (
        <EmptyState
          title="No executions found"
          description={
            filter === 'all'
              ? 'Run tests on any uploaded project to record execution history.'
              : 'No executions match this status filter.'
          }
          action={
            filter !== 'all' ? (
              <Button variant="outline" size="sm" onClick={() => handleFilterChange('all')}>
                Show All Executions
              </Button>
            ) : (
              <Button size="sm" onClick={() => navigate('/projects')}>
                Go to My Projects
              </Button>
            )
          }
        />
      )}

      {!loading && !error && data && data.items.length > 0 && (
        <>
          <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Exec ID</th>
                    <th className="px-4 py-3">Project Name</th>
                    <th className="px-4 py-3">Execution Date</th>
                    <th className="px-4 py-3">Total</th>
                    <th className="px-4 py-3">Passed</th>
                    <th className="px-4 py-3">Failed</th>
                    <th className="px-4 py-3">Skipped</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.items.map((exec) => (
                    <tr
                      key={exec.execution_id}
                      className="hover:bg-slate-50/80 transition-colors"
                    >
                      <td className="px-4 py-3 font-mono text-xs text-slate-500 whitespace-nowrap">
                        #{exec.execution_id}
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap">
                        {exec.project_name}
                      </td>
                      <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                        {new Date(exec.created_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-slate-700">{exec.summary.total}</td>
                      <td className="px-4 py-3 text-emerald-700 font-medium">
                        {exec.summary.passed}
                      </td>
                      <td className="px-4 py-3 text-rose-600 font-medium">
                        {exec.summary.failed}
                      </td>
                      <td className="px-4 py-3 text-amber-600 font-medium">
                        {exec.summary.skipped}
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <StatusBadge status={exec.status} />
                      </td>
                      <td className="px-4 py-3 text-right whitespace-nowrap">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() =>
                            navigate(
                              `/projects/${exec.project_id}/executions/${exec.execution_id}`
                            )
                          }
                        >
                          <Eye className="w-3.5 h-3.5" />
                          View Details
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {data.total_pages > 1 && (
            <div className="flex items-center justify-between">
              <Button
                variant="outline"
                size="sm"
                disabled={data.page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                ◀ Previous
              </Button>
              <span className="text-xs text-slate-500">
                Page {data.page} of {data.total_pages} ({data.total} total)
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={data.page >= data.total_pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next ▶
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  );
};
