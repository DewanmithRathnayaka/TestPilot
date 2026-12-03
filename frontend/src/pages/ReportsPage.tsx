import React, { useState } from 'react';
import { Download, FileText } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { MOCK_REPORTS } from '../data/mockExecutions';

export const ReportsPage: React.FC = () => {
  const [downloadNotice, setDownloadNotice] = useState<string | null>(null);

  const handleDownloadPlaceholder = (reportId: string, projectName: string) => {
    setDownloadNotice(
      `PDF download requested for ${reportId} (${projectName}). This is a Day 15 UI placeholder — real PDF export will be integrated in Week 3.`
    );
    setTimeout(() => setDownloadNotice(null), 4000);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports"
        description="Downloadable execution summary reports for completed test runs (Mock UI Placeholder)."
      />

      {downloadNotice && (
        <div className="p-3 rounded-lg bg-indigo-50 border border-indigo-200 text-indigo-800 text-sm">
          {downloadNotice}
        </div>
      )}

      {MOCK_REPORTS.length === 0 ? (
        <EmptyState
          title="No reports generated yet"
          description="Run a project test suite to generate a structured test report."
          icon={<FileText className="w-6 h-6" />}
        />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">Report ID</th>
                  <th className="px-4 py-3">Project Name</th>
                  <th className="px-4 py-3">Execution Date</th>
                  <th className="px-4 py-3">Pass Rate</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Download</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {MOCK_REPORTS.map((rpt) => (
                  <tr
                    key={rpt.reportId}
                    className="hover:bg-slate-50/80 transition-colors"
                  >
                    <td className="px-4 py-3 font-mono text-xs text-slate-500 whitespace-nowrap">
                      {rpt.reportId}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap">
                      {rpt.projectName}
                    </td>
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                      {new Date(rpt.executionDate).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-700">
                      {rpt.passRate}%
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <StatusBadge status={rpt.status} />
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() =>
                          handleDownloadPlaceholder(rpt.reportId, rpt.projectName)
                        }
                      >
                        <Download className="w-3.5 h-3.5" />
                        Download PDF (Placeholder)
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
