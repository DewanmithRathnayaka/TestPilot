import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, AlertTriangle, RefreshCw, Search, RotateCcw } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { executionApi } from '../api/executionApi';
import { extractApiErrorMessage } from '../api/client';
import { AnalyticsRange, UserExecutionHistoryResponse } from '../types';

type ExecutionFilter =
  | 'all'
  | 'completed'
  | 'failed_tests'
  | 'timed_out'
  | 'infrastructure_error';

export const ExecutionsPage: React.FC = () => {
  const navigate = useNavigate();
  const [filter, setFilter] = useState<ExecutionFilter>('all');
  const [searchInput, setSearchInput] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [dateRange, setDateRange] = useState<AnalyticsRange>('all');
  const [sortOrder, setSortOrder] = useState<'newest' | 'oldest'>('newest');
  const [page, setPage] = useState<number>(1);

  const [data, setData] = useState<UserExecutionHistoryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchInput.trim());
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const loadExecutions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await executionApi.listUserExecutions(
        page,
        10,
        filter,
        debouncedSearch,
        dateRange,
        sortOrder
      );
      setData(res);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page, filter, debouncedSearch, dateRange, sortOrder]);

  useEffect(() => {
    loadExecutions();
  }, [loadExecutions]);

  const hasActiveFilters =
    filter !== 'all' ||
    Boolean(searchInput.trim()) ||
    dateRange !== 'all' ||
    sortOrder !== 'newest';

  const resetFilters = () => {
    setFilter('all');
    setSearchInput('');
    setDebouncedSearch('');
    setDateRange('all');
    setSortOrder('newest');
    setPage(1);
  };

  const filterButtons: { key: ExecutionFilter; label: string }[] = [
    { key: 'all', label: 'All Statuses' },
    { key: 'completed', label: 'Completed (Clean)' },
    { key: 'failed_tests', label: 'Failed Tests' },
    { key: 'timed_out', label: 'Timed out' },
    { key: 'infrastructure_error', label: 'Infrastructure Error' },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Test Executions"
        description="Search, filter, and sort execution history across all your projects."
        actions={
          <Button variant="outline" size="sm" onClick={loadExecutions} disabled={loading}>
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        }
      />

      {/* Search, Date Range, Sort & Status Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-2xs space-y-3">
        <div className="flex flex-col lg:flex-row lg:items-center gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search by project name or execution ID (e.g. #42)..."
              className="w-full pl-9 pr-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={dateRange}
              onChange={(e) => {
                setDateRange(e.target.value as AnalyticsRange);
                setPage(1);
              }}
              aria-label="Filter executions by date range"
              className="px-3 py-2 border border-slate-300 rounded-lg text-xs font-medium bg-white text-slate-700"
            >
              <option value="all">All History</option>
              <option value="7d">Last 7 Days</option>
              <option value="30d">Last 30 Days</option>
            </select>

            <select
              value={sortOrder}
              onChange={(e) => {
                setSortOrder(e.target.value as 'newest' | 'oldest');
                setPage(1);
              }}
              aria-label="Sort executions"
              className="px-3 py-2 border border-slate-300 rounded-lg text-xs font-medium bg-white text-slate-700"
            >
              <option value="newest">Newest First</option>
              <option value="oldest">Oldest First</option>
            </select>

            {hasActiveFilters && (
              <Button variant="outline" size="sm" onClick={resetFilters}>
                <RotateCcw className="w-3.5 h-3.5" />
                Clear Filters
              </Button>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {filterButtons.map((btn) => (
            <button
              key={btn.key}
              onClick={() => {
                setFilter(btn.key);
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
                filter === btn.key
                  ? 'bg-indigo-600 text-white border-indigo-600'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-100'
              }`}
            >
              {btn.label}
            </button>
          ))}
        </div>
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
            hasActiveFilters
              ? 'No executions match your current search or filter settings.'
              : 'Run tests on any uploaded project to record execution history.'
          }
          action={
            hasActiveFilters ? (
              <Button variant="outline" size="sm" onClick={resetFilters}>
                Clear Filters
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
                      <td
                        onClick={() => navigate(`/projects/${exec.project_id}`)}
                        className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap hover:text-indigo-600 cursor-pointer"
                      >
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
