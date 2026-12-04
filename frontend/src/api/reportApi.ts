import axios from 'axios';
import { apiClient, extractApiErrorMessage } from './client';
import { executionApi } from './executionApi';
import { UserExecutionHistoryResponse } from '../types';

/**
 * Reports API Module (Day 18)
 * Handles listing execution records and downloading binary PDF reports.
 */
export const reportApi = {
  isPdfExportAvailable: true,

  async listExecutableReports(
    page: number = 1,
    pageSize: number = 20
  ): Promise<UserExecutionHistoryResponse> {
    return executionApi.listUserExecutions(page, pageSize, 'all');
  },

  async downloadExecutionReport(
    projectId: number,
    executionId: number
  ): Promise<string> {
    try {
      const res = await apiClient.get<Blob>(
        `/api/projects/${projectId}/executions/${executionId}/report`,
        { responseType: 'blob' }
      );

      let filename = `testpilot-report-${executionId}.pdf`;
      const disposition = res.headers['content-disposition'] as string | undefined;
      if (disposition) {
        const match = disposition.match(/filename="?([^"]+)"?/i);
        if (match && match[1]) {
          filename = match[1];
        }
      }

      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);

      return filename;
    } catch (err) {
      if (axios.isAxiosError(err) && err.response?.data instanceof Blob) {
        try {
          const text = await err.response.data.text();
          const parsed = JSON.parse(text) as { detail?: string };
          if (parsed?.detail) {
            throw new Error(parsed.detail);
          }
        } catch (parseErr) {
          if (parseErr instanceof Error && parseErr.message && !parseErr.message.includes('JSON')) {
            throw parseErr;
          }
        }
      }
      throw new Error(extractApiErrorMessage(err));
    }
  },
};
