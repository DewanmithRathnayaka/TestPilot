import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FolderGit2,
  PlayCircle,
  CheckCircle2,
  XCircle,
  Upload,
  AlertTriangle,
  Eye,
  RefreshCw,
} from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { executionApi } from '../api/executionApi';
import { extractApiErrorMessage } from '../api/client';
import { DashboardSummaryResponse } from '../types';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboard = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await executionApi.getDashboardSummary();
      setData(res);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        description="Live overview of your Python projects, sandboxed test runs, and recent results."
        actions={
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={fetchDashboard} disabled={loading}>
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
            <Button onClick={() => navigate('/projects')}>
              <Upload className="w-4 h-4" />
              Upload / Create Project
            </Button>
          </div>
        }
      />

      {loading && <LoadingState message="Loading live dashboard statistics..." />}

      {!loading && error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3 text-rose-800">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
          <div>
            <h3 className="text-sm font-semibold">Failed to load dashboard</h3>
            <p className="text-xs text-rose-700 mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && data && (
        <>
          <section aria-label="Dashboard statistics">
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
              <StatCard
                title="Total Projects"
                value={data.total_projects}
                subtitle="Owned in SQLite"
                icon={<FolderGit2 className="w-5 h-5" />}
                accentClass="bg-indigo-50 text-indigo-600"
              />
              <StatCard
                title="Total Executions"
                value={data.total_executions}
                subtitle="Recorded test runs"
                icon={<PlayCircle className="w-5 h-5" />}
                accentClass="bg-sky-50 text-sky-600"
              />
              <StatCard
                title="Successful Executions"
                value={data.successful_executions}
                subtitle="All tests passed"
                icon={<CheckCircle2 className="w-5 h-5" />}
                accentClass="bg-emerald-50 text-emerald-600"
              />
              <StatCard
                title="With Failed Tests"
                value={data.executions_with_failed_tests}
                subtitle="Assertion or runner failures"
                icon={<XCircle className="w-5 h-5" />}
                accentClass="bg-rose-50 text-rose-600"
              />
            </div>
          </section>

          <section className="space-y-3" aria-label="Recent test executions">
            <h2 className="text-lg font-semibold text-slate-900">
              Recent Test Activity
            </h2>

            {data.recent_activity.length === 0 ? (
              <EmptyState
                title="No test executions yet"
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
                      {data.recent_activity.map((item) => (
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
        </>
      )}
    </div>
  );
};
