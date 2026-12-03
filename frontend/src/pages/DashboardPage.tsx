import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FolderGit2,
  PlayCircle,
  CheckCircle2,
  XCircle,
  Upload,
  AlertTriangle,
  Eye,
} from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import {
  MOCK_DASHBOARD_STATS,
  MOCK_RECENT_ACTIVITY,
} from '../data/mockDashboard';

type ViewMode = 'normal' | 'loading' | 'empty' | 'error';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [viewMode, setViewMode] = useState<ViewMode>('normal');

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <PageHeader
        title="Welcome back to TestPilot"
        description="Automated Python testing inside hardened Docker sandboxes with structured reporting."
        actions={
          <Button onClick={() => navigate('/projects')}>
            <Upload className="w-4 h-4" />
            Upload / Create Project
          </Button>
        }
      />

      {/* Statistics Section (Day 15 Mock Placeholders) */}
      <section aria-label="Dashboard statistics">
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <StatCard
            title="Total Projects"
            value={MOCK_DASHBOARD_STATS.totalProjects}
            subtitle="Mock placeholder count"
            icon={<FolderGit2 className="w-5 h-5" />}
            accentClass="bg-indigo-50 text-indigo-600"
          />
          <StatCard
            title="Total Executions"
            value={MOCK_DASHBOARD_STATS.totalExecutions}
            subtitle="Mock placeholder count"
            icon={<PlayCircle className="w-5 h-5" />}
            accentClass="bg-sky-50 text-sky-600"
          />
          <StatCard
            title="Successful Executions"
            value={MOCK_DASHBOARD_STATS.successfulExecutions}
            subtitle="All tests passed"
            icon={<CheckCircle2 className="w-5 h-5" />}
            accentClass="bg-emerald-50 text-emerald-600"
          />
          <StatCard
            title="With Failed Tests"
            value={MOCK_DASHBOARD_STATS.executionsWithFailedTests}
            subtitle="Assertion or runner failures"
            icon={<XCircle className="w-5 h-5" />}
            accentClass="bg-rose-50 text-rose-600"
          />
        </div>
      </section>

      {/* Recent Activity Section */}
      <section className="space-y-3" aria-label="Recent test executions">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              Recent Test Activity
            </h2>
            <p className="text-xs text-slate-500">
              Showing Day 15 mock data. Toggle preview states below to verify UI resilience.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {(['normal', 'loading', 'empty', 'error'] as ViewMode[]).map((mode) => (
              <button
                key={mode}
                onClick={() => setViewMode(mode)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium capitalize border cursor-pointer transition-colors ${
                  viewMode === mode
                    ? 'bg-slate-800 text-white border-slate-800'
                    : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {mode}
              </button>
            ))}
          </div>
        </div>

        {viewMode === 'loading' && (
          <LoadingState message="Loading recent test executions..." />
        )}

        {viewMode === 'empty' && (
          <EmptyState
            title="No recent test activity"
            description="Upload a Python project and run Pytest to see execution results here."
            action={
              <Button size="sm" onClick={() => navigate('/projects')}>
                Go to My Projects
              </Button>
            }
          />
        )}

        {viewMode === 'error' && (
          <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3 text-rose-800">
            <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
            <div>
              <h3 className="text-sm font-semibold">
                Unable to load recent executions
              </h3>
              <p className="text-xs text-rose-700 mt-0.5">
                Simulated error state for Day 15 UI verification. Click "normal" to restore mock records.
              </p>
            </div>
          </div>
        )}

        {viewMode === 'normal' && (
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
                  {MOCK_RECENT_ACTIVITY.map((item) => (
                    <tr
                      key={item.executionId}
                      className="hover:bg-slate-50/80 transition-colors"
                    >
                      <td className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap">
                        {item.projectName}
                      </td>
                      <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                        {new Date(item.executionDate).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-slate-700">{item.totalTests}</td>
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
                          onClick={() => navigate(`/executions/${item.executionId}`)}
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
    </div>
  );
};
