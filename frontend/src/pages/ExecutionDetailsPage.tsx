import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  SkipForward,
  Clock,
  FlaskConical,
  AlertTriangle,
  Download,
} from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { executionApi } from '../api/executionApi';
import { reportApi } from '../api/reportApi';
import { extractApiErrorMessage } from '../api/client';
import { TestExecutionResponse } from '../types';

export const ExecutionDetailsPage: React.FC = () => {
  const { projectId, executionId } = useParams<{
    projectId: string;
    executionId: string;
  }>();
  const navigate = useNavigate();

  const [execution, setExecution] = useState<TestExecutionResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});
  const [downloadingPdf, setDownloadingPdf] = useState<boolean>(false);
  const [pdfNotice, setPdfNotice] = useState<string | null>(null);
  const [pdfError, setPdfError] = useState<string | null>(null);

  useEffect(() => {
    const loadDetail = async () => {
      const pid = Number(projectId);
      const eid = Number(executionId);
      if (!Number.isInteger(pid) || pid <= 0 || !Number.isInteger(eid) || eid <= 0) {
        setError('Invalid project or execution ID.');
        setLoading(false);
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const res = await executionApi.getExecutionDetail(pid, eid);
        setExecution(res);
      } catch (err) {
        setError(extractApiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    loadDetail();
  }, [projectId, executionId]);

  const toggleExpand = (nodeid: string) => {
    setExpandedIds((prev) => ({ ...prev, [nodeid]: !prev[nodeid] }));
  };

  const handleDownloadPdf = async () => {
    if (!projectId || !executionId) return;
    setDownloadingPdf(true);
    setPdfNotice(null);
    setPdfError(null);
    try {
      const filename = await reportApi.downloadExecutionReport(
        Number(projectId),
        Number(executionId)
      );
      setPdfNotice(`Downloaded ${filename} successfully.`);
    } catch (err) {
      setPdfError(err instanceof Error ? err.message : extractApiErrorMessage(err));
    } finally {
      setDownloadingPdf(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <Button variant="outline" size="sm" onClick={() => navigate('/executions')}>
          <ArrowLeft className="w-4 h-4" />
          Back to Execution History
        </Button>
      </div>

      {loading && <LoadingState message="Loading execution details..." />}

      {!loading && error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3 text-rose-800">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
          <div>
            <h3 className="text-sm font-semibold">Unable to load execution details</h3>
            <p className="text-xs text-rose-700 mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && execution && (
        <>
          <PageHeader
            title={`Execution #${execution.execution_id ?? executionId} — ${execution.project_name}`}
            description={`Executed on ${new Date(execution.executed_at || execution.execution_timestamp).toLocaleString()} • Exit Code: ${execution.exit_code ?? 'N/A'}`}
            actions={
              <div className="flex items-center gap-2">
                <StatusBadge status={execution.status} />
                <Button
                  variant="primary"
                  size="sm"
                  disabled={downloadingPdf}
                  onClick={handleDownloadPdf}
                >
                  <Download className="w-3.5 h-3.5" />
                  {downloadingPdf ? 'Generating PDF...' : 'Download PDF Report'}
                </Button>
              </div>
            }
          />

          {pdfNotice && (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>{pdfNotice}</span>
            </div>
          )}

          {pdfError && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
              <span>{pdfError}</span>
            </div>
          )}

          {execution.error_message && (
            <div
              className={`rounded-xl p-4 flex items-start gap-3 border ${
                execution.status === 'timed_out'
                  ? 'bg-orange-50 border-orange-200 text-orange-900'
                  : 'bg-rose-50 border-rose-200 text-rose-900'
              }`}
            >
              <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-sm font-semibold">
                  {execution.status === 'timed_out'
                    ? 'Execution Timed Out'
                    : execution.status === 'infrastructure_error'
                    ? 'Execution Infrastructure Unavailable'
                    : 'Diagnostic Notice'}
                </h3>
                <p className="text-xs mt-0.5">{execution.error_message}</p>
              </div>
            </div>
          )}

          {/* Summary Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            <StatCard
              title="Total Tests"
              value={execution.summary.total}
              icon={<FlaskConical className="w-5 h-5" />}
              accentClass="bg-indigo-50 text-indigo-600"
            />
            <StatCard
              title="Passed"
              value={execution.summary.passed}
              icon={<CheckCircle2 className="w-5 h-5" />}
              accentClass="bg-emerald-50 text-emerald-600"
            />
            <StatCard
              title="Failed"
              value={execution.summary.failed}
              icon={<XCircle className="w-5 h-5" />}
              accentClass="bg-rose-50 text-rose-600"
            />
            <StatCard
              title="Skipped"
              value={execution.summary.skipped}
              icon={<SkipForward className="w-5 h-5" />}
              accentClass="bg-amber-50 text-amber-600"
            />
            <StatCard
              title="Duration"
              value={`${execution.duration_seconds}s`}
              icon={<Clock className="w-5 h-5" />}
              accentClass="bg-slate-100 text-slate-700"
            />
          </div>

          {/* Individual Test Cases Table */}
          <section className="space-y-3">
            <h2 className="text-lg font-semibold text-slate-900">
              Individual Test Results
            </h2>

            {execution.tests.length === 0 ? (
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
                      {execution.tests.map((tc, idx) => {
                        const hasTraceback = Boolean(tc.traceback);
                        const isOpen = Boolean(expandedIds[tc.nodeid]);
                        return (
                          <React.Fragment key={`${tc.nodeid}-${idx}`}>
                            <tr className="hover:bg-slate-50/80 transition-colors">
                              <td className="px-4 py-3 font-mono text-xs text-slate-900">
                                <div className="font-semibold">{tc.name}</div>
                                <div className="text-slate-400">{tc.file}</div>
                              </td>
                              <td className="px-4 py-3 whitespace-nowrap">
                                <StatusBadge status={tc.outcome} />
                              </td>
                              <td className="px-4 py-3 font-mono text-xs text-slate-600 whitespace-nowrap">
                                {tc.duration_seconds}s
                              </td>
                              <td className="px-4 py-3 text-xs text-rose-700">
                                {tc.failure_message ? (
                                  <div className="space-y-1">
                                    <p className="font-medium">{tc.failure_message}</p>
                                    {hasTraceback && (
                                      <button
                                        onClick={() => toggleExpand(tc.nodeid)}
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
        </>
      )}
    </div>
  );
};
