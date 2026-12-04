import React, { useEffect, useState } from 'react';
import { Download, FileText, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { reportApi } from '../api/reportApi';
import { extractApiErrorMessage } from '../api/client';
import { UserExecutionListItem } from '../types';

export const ReportsPage: React.FC = () => {
  const [items, setItems] = useState<UserExecutionListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const [downloadSuccess, setDownloadSuccess] = useState<string | null>(null);

  useEffect(() => {
    const loadReports = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await reportApi.listExecutableReports(1, 20);
        setItems(res.items);
      } catch (err) {
        setError(extractApiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    loadReports();
  }, []);

  const handleDownload = async (item: UserExecutionListItem) => {
    setDownloadingId(item.execution_id);
    setDownloadError(null);
    setDownloadSuccess(null);
    try {
      const filename = await reportApi.downloadExecutionReport(
        item.project_id,
        item.execution_id
      );
      setDownloadSuccess(`Downloaded ${filename} successfully.`);
    } catch (err) {
      setDownloadError(
        err instanceof Error ? err.message : extractApiErrorMessage(err)
      );
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports"
        description="Download structured PDF test reports generated from stored SQLite execution records."
      />

      {downloadSuccess && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{downloadSuccess}</span>
        </div>
      )}

      {downloadError && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{downloadError}</span>
        </div>
      )}

      {loading && <LoadingState message="Loading execution reports..." />}

      {!loading && error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3 text-rose-800">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
          <span className="text-xs">{error}</span>
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <EmptyState
          title="No execution reports yet"
          description="Run tests on an uploaded project to generate downloadable PDF reports."
          icon={<FileText className="w-6 h-6" />}
        />
      )}

      {!loading && !error && items.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">Exec ID</th>
                  <th className="px-4 py-3">Project Name</th>
                  <th className="px-4 py-3">Execution Date</th>
                  <th className="px-4 py-3">Pass Rate</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">PDF Report</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((item) => {
                  const passRate =
                    item.summary.total > 0
                      ? Math.round((item.summary.passed / item.summary.total) * 100)
                      : 0;
                  const isDownloading = downloadingId === item.execution_id;
                  return (
                    <tr
                      key={item.execution_id}
                      className="hover:bg-slate-50/80 transition-colors"
                    >
                      <td className="px-4 py-3 font-mono text-xs text-slate-500 whitespace-nowrap">
                        #{item.execution_id}
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap">
                        {item.project_name}
                      </td>
                      <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                        {new Date(item.created_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-700">
                        {passRate}%
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <StatusBadge status={item.status} />
                      </td>
                      <td className="px-4 py-3 text-right whitespace-nowrap">
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={downloadingId !== null}
                          onClick={() => handleDownload(item)}
                        >
                          <Download className="w-3.5 h-3.5" />
                          {isDownloading ? 'Generating...' : 'Download PDF'}
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
