import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { MOCK_EXECUTIONS } from '../data/mockExecutions';

type ExecutionFilter = 'all' | 'passed' | 'failed' | 'timed_out';

export const ExecutionsPage: React.FC = () => {
  const navigate = useNavigate();
  const [filter, setFilter] = useState<ExecutionFilter>('all');

  const filteredExecutions = useMemo(() => {
    switch (filter) {
      case 'passed':
        return MOCK_EXECUTIONS.filter(
          (e) => e.status === 'completed' && e.failedTests === 0 && e.errorTests === 0
        );
      case 'failed':
        return MOCK_EXECUTIONS.filter(
          (e) =>
            (e.status === 'completed' && (e.failedTests > 0 || e.errorTests > 0)) ||
            e.status === 'failed' ||
            e.status === 'infrastructure_error'
        );
      case 'timed_out':
        return MOCK_EXECUTIONS.filter((e) => e.status === 'timed_out');
      default:
        return MOCK_EXECUTIONS;
    }
  }, [filter]);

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
        description="Chronological execution history across your uploaded Python projects (Mock Data)."
      />

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-2">
        {filterButtons.map((btn) => (
          <button
            key={btn.key}
            onClick={() => setFilter(btn.key)}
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

      {/* Executions Table */}
      {filteredExecutions.length === 0 ? (
        <EmptyState
          title="No executions match this filter"
          description="Try selecting another status filter to view execution history."
          action={
            <Button variant="outline" size="sm" onClick={() => setFilter('all')}>
              Show All Executions
            </Button>
          }
        />
      ) : (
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
                {filteredExecutions.map((exec) => (
                  <tr
                    key={exec.id}
                    className="hover:bg-slate-50/80 transition-colors"
                  >
                    <td className="px-4 py-3 font-mono text-xs text-slate-500 whitespace-nowrap">
                      #{exec.id}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap">
                      {exec.projectName}
                    </td>
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                      {new Date(exec.createdAt).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-slate-700">{exec.totalTests}</td>
                    <td className="px-4 py-3 text-emerald-700 font-medium">
                      {exec.passedTests}
                    </td>
                    <td className="px-4 py-3 text-rose-600 font-medium">
                      {exec.failedTests}
                    </td>
                    <td className="px-4 py-3 text-amber-600 font-medium">
                      {exec.skippedTests}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <StatusBadge status={exec.status} />
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => navigate(`/executions/${exec.id}`)}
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
      )}
    </div>
  );
};
