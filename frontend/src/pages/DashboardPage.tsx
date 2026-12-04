import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, AlertTriangle, Eye, RefreshCw } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { AnalyticsDateFilter } from '../components/dashboard/AnalyticsDateFilter';
import { AnalyticsSummary } from '../components/dashboard/AnalyticsSummary';
import { ExecutionTrendChart } from '../components/dashboard/ExecutionTrendChart';
import { TestDistributionChart } from '../components/dashboard/TestDistributionChart';
import { ProjectActivityTable } from '../components/dashboard/ProjectActivityTable';
import { executionApi } from '../api/executionApi';
import { extractApiErrorMessage } from '../api/client';
import {
  AnalyticsRange,
  DashboardAnalyticsResponse,
  DashboardSummaryResponse,
} from '../types';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [dateRange, setDateRange] = useState<AnalyticsRange>('7d');
  const [analytics, setAnalytics] = useState<DashboardAnalyticsResponse | null>(null);
  const [recentSummary, setRecentSummary] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboardData = useCallback(async (selectedRange: AnalyticsRange) => {
    setLoading(true);
    setError(null);
    try {
      const [analyticsRes, summaryRes] = await Promise.all([
        executionApi.getDashboardAnalytics(selectedRange),
        executionApi.getDashboardSummary(),
      ]);
      setAnalytics(analyticsRes);
      setRecentSummary(summaryRes);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData(dateRange);
  }, [dateRange, fetchDashboardData]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard & Analytics"
        description="Real-time SQLite analytics for your Python projects, test outcomes, and execution trends."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <AnalyticsDateFilter
              value={dateRange}
              onChange={setDateRange}
              disabled={loading}
            />
            <Button
              variant="outline"
              size="sm"
              onClick={() => fetchDashboardData(dateRange)}
              disabled={loading}
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
            <Button onClick={() => navigate('/projects')}>
              <Upload className="w-4 h-4" />
              Upload Project
            </Button>
          </div>
        }
      />

      {loading && <LoadingState message="Loading live dashboard analytics..." />}

      {!loading && error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3 text-rose-800">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
          <div>
            <h3 className="text-sm font-semibold">Failed to load dashboard analytics</h3>
            <p className="text-xs text-rose-700 mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && analytics && (
        <>
          {/* 5 KPI Summary Cards */}
          <AnalyticsSummary summary={analytics.summary} dateRange={dateRange} />

          {/* Charts Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <ExecutionTrendChart data={analytics.execution_trends} />
            <TestDistributionChart data={analytics.test_distribution} />
          </div>

          {/* Per-Project Activity Breakdown */}
          <ProjectActivityTable projects={analytics.project_activity} />

          {/* Recent 5 Executions */}
          {recentSummary && (
            <section className="space-y-3" aria-label="Recent test executions">
              <h2 className="text-lg font-semibold text-slate-900">
                Recent Test Activity
              </h2>

              {recentSummary.recent_activity.length === 0 ? (
                <EmptyState
                  title="No recent test executions"
                  description="Upload a Python project ZIP archive and run Pytest to see live execution activity here."
                  action={
                    <Button size="sm" onClick={() => navigate('/projects')}>
                      Go to My Projects
                    </Button>
                  }
                />
              ) : (
                <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-sm">
                      <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                        <tr>
                          <th className="px-4 py-3">Project Name</th>
                          <th className="px-4 py-3">Execution Date</th>
                          <th className="px-4 py-3">Total</th>
                          <th className="px-4 py-3">Passed</th>
                          <th className="px-4 py-3">Failed</th>
                          <th className="px-4 py-3">Status</th>
                          <th className="px-4 py-3 text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {recentSummary.recent_activity.map((item) => (
                          <tr
                            key={item.execution_id}
                            className="hover:bg-slate-50/80 transition-colors"
                          >
                            <td className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap">
                              {item.project_name}
                            </td>
                            <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                              {new Date(item.created_at).toLocaleString()}
                            </td>
                            <td className="px-4 py-3 text-slate-700">{item.total_tests}</td>
                            <td className="px-4 py-3 text-emerald-700 font-medium">
                              {item.passed}
                            </td>
                            <td className="px-4 py-3 text-rose-600 font-medium">
                              {item.failed}
                            </td>
                            <td className="px-4 py-3 whitespace-nowrap">
                              <StatusBadge status={item.status} />
                            </td>
                            <td className="px-4 py-3 text-right whitespace-nowrap">
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() =>
                                  navigate(
                                    `/projects/${item.project_id}/executions/${item.execution_id}`
                                  )
                                }
                              >
                                <Eye className="w-3.5 h-3.5" />
                                View
                              </Button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
};
