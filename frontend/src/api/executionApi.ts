import { apiClient } from './client';
import {
  DashboardSummaryResponse,
  TestExecutionResponse,
  UserExecutionHistoryResponse,
} from '../types';

export const executionApi = {
  async getDashboardSummary(): Promise<DashboardSummaryResponse> {
    const res = await apiClient.get<DashboardSummaryResponse>('/api/dashboard/summary');
    return res.data;
  },

  async runTests(projectId: number): Promise<TestExecutionResponse> {
    const res = await apiClient.post<TestExecutionResponse>(
      `/api/projects/${projectId}/run-tests`
    );
    return res.data;
  },

  async listUserExecutions(
    page: number = 1,
    pageSize: number = 10,
    statusFilter: string = 'all'
  ): Promise<UserExecutionHistoryResponse> {
    const res = await apiClient.get<UserExecutionHistoryResponse>('/api/executions', {
      params: {
        page,
        page_size: pageSize,
        ...(statusFilter !== 'all' ? { status: statusFilter } : {}),
      },
    });
    return res.data;
  },

  async getExecutionDetail(
    projectId: number,
    executionId: number
  ): Promise<TestExecutionResponse> {
    const res = await apiClient.get<TestExecutionResponse>(
      `/api/projects/${projectId}/executions/${executionId}`
    );
    return res.data;
  },
};
