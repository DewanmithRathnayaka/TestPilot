/**
 * DAY 15 UI PLACEHOLDER MOCK DATA – Dashboard Statistics & Recent Activity
 * NOTE: These are static UI placeholders for Day 15 layout development only.
 * They do NOT represent live database statistics and will be replaced by
 * real FastAPI endpoints on Day 16.
 */
import { DashboardStats, RecentActivityItem } from '../types';

export const MOCK_DASHBOARD_STATS: DashboardStats = {
  totalProjects: 6,
  totalExecutions: 24,
  successfulExecutions: 17,
  executionsWithFailedTests: 5,
};

export const MOCK_RECENT_ACTIVITY: RecentActivityItem[] = [
  {
    executionId: 104,
    projectId: 1,
    projectName: 'Calculator Pytest Suite',
    executionDate: '2026-12-03T14:20:00Z',
    totalTests: 12,
    passed: 12,
    failed: 0,
    status: 'completed',
  },
  {
    executionId: 103,
    projectId: 2,
    projectName: 'Sorting Algorithms Lab',
    executionDate: '2026-12-03T13:05:00Z',
    totalTests: 8,
    passed: 6,
    failed: 2,
    status: 'completed',
  },
  {
    executionId: 102,
    projectId: 3,
    projectName: 'Graph Traversal Engine',
    executionDate: '2026-12-02T18:45:00Z',
    totalTests: 10,
    passed: 0,
    failed: 0,
    status: 'timed_out',
  },
  {
    executionId: 101,
    projectId: 4,
    projectName: 'Banking Ledger Validator',
    executionDate: '2026-12-02T15:10:00Z',
    totalTests: 15,
    passed: 14,
    failed: 0,
    status: 'completed',
  },
  {
    executionId: 100,
    projectId: 5,
    projectName: 'Matrix Solver Assignment',
    executionDate: '2026-12-01T11:30:00Z',
    totalTests: 0,
    passed: 0,
    failed: 0,
    status: 'infrastructure_error',
  },
];
