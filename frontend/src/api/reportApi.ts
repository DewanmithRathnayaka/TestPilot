import { executionApi } from './executionApi';
import { UserExecutionHistoryResponse } from '../types';

/**
 * Reports API Module
 * Uses real execution history from FastAPI.
 * Note: Binary PDF export endpoint is not yet implemented on the backend (Week 3 Days 17-18).
 */
export const reportApi = {
  isPdfExportAvailable: false,

  async listExecutableReports(
    page: number = 1,
    pageSize: number = 20
  ): Promise<UserExecutionHistoryResponse> {
    return executionApi.listUserExecutions(page, pageSize, 'all');
  },
};
