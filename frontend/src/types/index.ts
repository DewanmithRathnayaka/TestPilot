/**
 * TestPilot Frontend TypeScript Interfaces (Day 15)
 * Defines strongly-typed contracts for projects, test executions,
 * individual test case outcomes, dashboard statistics, and reports.
 */

export type ExecutionStatus =
  | 'completed'
  | 'failed'
  | 'timed_out'
  | 'infrastructure_error'
  | 'running';

export type TestOutcome = 'passed' | 'failed' | 'skipped' | 'error';

export type ProjectStatus = 'Uploaded' | 'Validated' | 'Tested' | 'Invalid';

export interface Project {
  id: number;
  name: string;
  description: string;
  language: string;
  status: ProjectStatus;
  validationStatus: 'Valid' | 'Pending' | 'Invalid';
  sourceFileCount: number;
  testFileCount: number;
  createdAt: string;
}

export interface TestCaseResult {
  id: string;
  nodeid: string;
  name: string;
  file: string;
  outcome: TestOutcome;
  durationSeconds: number;
  errorMessage?: string | null;
  traceback?: string | null;
}

export interface TestExecution {
  id: number;
  projectId: number;
  projectName: string;
  status: ExecutionStatus;
  totalTests: number;
  passedTests: number;
  failedTests: number;
  skippedTests: number;
  errorTests: number;
  durationSeconds: number;
  exitCode: number | null;
  errorMessage?: string | null;
  createdAt: string;
  testCases: TestCaseResult[];
}

export interface DashboardStats {
  totalProjects: number;
  totalExecutions: number;
  successfulExecutions: number;
  executionsWithFailedTests: number;
}

export interface RecentActivityItem {
  executionId: number;
  projectId: number;
  projectName: string;
  executionDate: string;
  totalTests: number;
  passed: number;
  failed: number;
  status: ExecutionStatus;
}

export interface ExecutionReportItem {
  reportId: string;
  executionId: number;
  projectName: string;
  executionDate: string;
  status: ExecutionStatus;
  passRate: number;
}
