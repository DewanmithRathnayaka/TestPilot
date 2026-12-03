import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  SkipForward,
  Clock,
  FlaskConical,
  AlertTriangle,
} from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { MOCK_EXECUTIONS } from '../data/mockExecutions';

export const ExecutionDetailsPage: React.FC = () => {
  const { executionId } = useParams<{ executionId: string }>();
  const navigate = useNavigate();
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});

  const execution = MOCK_EXECUTIONS.find(
    (e) => String(e.id) === String(executionId)
  );

  if (!execution) {
    return (
      <div className="space-y-4">
        <Button variant="outline" size="sm" onClick={() => navigate('/executions')}>
          <ArrowLeft className="w-4 h-4" />
          Back to Executions
        </Button>
        <EmptyState
          title="Execution record not found"
          description={`No mock execution with ID #${executionId} exists.`}
        />
      </div>
    );
  }

  const toggleExpand = (id: string) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Button variant="outline" size="sm" onClick={() => navigate('/executions')}>
          <ArrowLeft className="w-4 h-4" />
          Back to Execution History
        </Button>
      </div>

      <PageHeader
        title={`Execution #${execution.id} — ${execution.projectName}`}
        description={`Executed on ${new Date(execution.createdAt).toLocaleString()} • Exit Code: ${execution.exitCode ?? 'N/A'}`}
        actions={<StatusBadge status={execution.status} />}
      />

      {execution.errorMessage && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex items-start gap-3 text-amber-900">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-amber-600" />
          <div>
            <h3 className="text-sm font-semibold">Runner / Diagnostic Notice</h3>
            <p className="text-xs text-amber-800 mt-0.5">{execution.errorMessage}</p>
          </div>
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        <StatCard
          title="Total Tests"
          value={execution.totalTests}
          icon={<FlaskConical className="w-5 h-5" />}
          accentClass="bg-indigo-50 text-indigo-600"
        />
        <StatCard
          title="Passed"
          value={execution.passedTests}
          icon={<CheckCircle2 className="w-5 h-5" />}
          accentClass="bg-emerald-50 text-emerald-600"
        />
        <StatCard
          title="Failed"
          value={execution.failedTests}
          icon={<XCircle className="w-5 h-5" />}
          accentClass="bg-rose-50 text-rose-600"
        />
        <StatCard
          title="Skipped"
          value={execution.skippedTests}
          icon={<SkipForward className="w-5 h-5" />}
          accentClass="bg-amber-50 text-amber-600"
        />
        <StatCard
          title="Duration"
          value={`${execution.durationSeconds}s`}
          icon={<Clock className="w-5 h-5" />}
          accentClass="bg-slate-100 text-slate-700"
        />
      </div>

      {/* Individual Test Cases Table */}
      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-slate-900">
          Individual Test Results
        </h2>

        {execution.testCases.length === 0 ? (
          <EmptyState
            title="No individual test cases recorded"
            description="This execution did not produce individual test case rows (e.g., timed out or infrastructure unavailable)."
          />
        ) : (
          <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Test Name</th>
                    <th className="px-4 py-3">Outcome</th>
                    <th className="px-4 py-3">Duration</th>
                    <th className="px-4 py-3">Error Message</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {execution.testCases.map((tc) => {
                    const hasTraceback = Boolean(tc.traceback);
                    const isOpen = Boolean(expandedIds[tc.id]);
                    return (
                      <React.Fragment key={tc.id}>
                        <tr className="hover:bg-slate-50/80 transition-colors">
                          <td className="px-4 py-3 font-mono text-xs text-slate-900">
                            <div className="font-semibold">{tc.name}</div>
                            <div className="text-slate-400">{tc.file}</div>
                          </td>
                          <td className="px-4 py-3 whitespace-nowrap">
                            <StatusBadge status={tc.outcome} />
                          </td>
                          <td className="px-4 py-3 font-mono text-xs text-slate-600 whitespace-nowrap">
                            {tc.durationSeconds}s
                          </td>
                          <td className="px-4 py-3 text-xs text-rose-700">
                            {tc.errorMessage ? (
                              <div className="space-y-1">
                                <p className="font-medium">{tc.errorMessage}</p>
                                {hasTraceback && (
                                  <button
                                    onClick={() => toggleExpand(tc.id)}
                                    className="text-indigo-600 hover:underline font-medium cursor-pointer"
                                  >
                                    {isOpen ? 'Hide traceback' : 'Show traceback'}
                                  </button>
                                )}
                              </div>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                        </tr>
                        {hasTraceback && isOpen && (
                          <tr className="bg-slate-950">
                            <td colSpan={4} className="px-4 py-3">
                              <pre className="text-xs font-mono text-rose-200 whitespace-pre-wrap overflow-x-auto">
                                {tc.traceback}
                              </pre>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>
    </div>
  );
};
