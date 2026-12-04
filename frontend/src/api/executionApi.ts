import { apiClient } from './client';
import {
  AnalyticsRange,
  DashboardAnalyticsResponse,
  DashboardSummaryResponse,
  ProjectExecutionHistoryResponse,
  TestExecutionResponse,
  UserExecutionHistoryResponse,
} from '../types';

export const executionApi = {
  async getDashboardSummary(): Promise<DashboardSummaryResponse> {
    const res = await apiClient.get<DashboardSummaryResponse>('/api/dashboard/summary');
    return res.data;
  },

  async getDashboardAnalytics(
    range: AnalyticsRange = '7d'
  ): Promise<DashboardAnalyticsResponse> {
    const res = await apiClient.get<DashboardAnalyticsResponse>('/api/dashboard/analytics', {
      params: { range },
    });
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
    statusFilter: string = 'all',
    search?: string,
    dateRange: AnalyticsRange = 'all',
    sort: 'newest' | 'oldest' = 'newest'
  ): Promise<UserExecutionHistoryResponse> {
    const res = await apiClient.get<UserExecutionHistoryResponse>('/api/executions', {
      params: {
        page,
        page_size: pageSize,
        range: dateRange,
        sort,
        ...(statusFilter !== 'all' ? { status: statusFilter } : {}),
        ...(search && search.trim() ? { search: search.trim() } : {}),
      },
    });
    return res.data;
  },

  async listProjectExecutions(
    projectId: number,
    page: number = 1,
    pageSize: number = 10
  ): Promise<ProjectExecutionHistoryResponse> {
    const res = await apiClient.get<ProjectExecutionHistoryResponse>(
      `/api/projects/${projectId}/executions`,
      { params: { page, page_size: pageSize } }
    );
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
