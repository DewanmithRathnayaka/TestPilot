/**
 * TestPilot Frontend TypeScript Interfaces (Day 16 – Backend-Aligned)
 * Matches exact Pydantic schemas returned by FastAPI.
 */

export type ExecutionStatus =
  | 'completed'
  | 'failed'
  | 'timed_out'
  | 'infrastructure_error'
  | 'running';

export type TestOutcome = 'passed' | 'failed' | 'skipped' | 'error';

export interface UserProfile {
  id: number;
  username: string;
  email: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface Project {
  id: number;
  name: string;
  description: string | null;
  language: string;
  status: string;
  created_at: string;
  user_id?: number | null;
  original_filename?: string | null;
  source_file_count: number;
  test_file_count: number;
  validation_status: string;
  total_executions?: number;
  latest_execution_status?: string | null;
}

export interface SyntaxErrorDetail {
  file: string;
  line: number | null;
  column: number | null;
  message: string;
}

export interface ProjectAnalysisResponse {
  project_id: number;
  project_name: string;
  language: string;
  test_framework: string;
  analysis_status: string;
  structure_valid: boolean;
  source_file_count: number;
  test_file_count: number;
  python_file_count: number;
  total_file_count: number;
  total_project_size: number;
  test_function_count: number;
  test_class_count: number;
  test_method_count: number;
  syntax_error_count: number;
  syntax_errors: SyntaxErrorDetail[];
  dependencies: string[];
  has_pytest: boolean;
  has_requirements_file: boolean;
  has_readme: boolean;
  warnings: string[];
  analysis_timestamp: string;
}

export interface TestSummary {
  total: number;
  passed: number;
  failed: number;
  skipped: number;
  errors: number;
}

export interface TestCaseResult {
  nodeid: string;
  name: string;
  file: string;
  outcome: TestOutcome | string;
  duration_seconds: number;
  failure_message?: string | null;
  traceback?: string | null;
}

export interface TestExecutionResponse {
  execution_id?: string | null;
  project_id: number;
  project_name: string;
  status: ExecutionStatus;
  summary: TestSummary;
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  skipped_tests: number;
  error_tests: number;
  duration_seconds: number;
  exit_code: number | null;
  tests: TestCaseResult[];
  stdout: string;
  stderr: string;
  timed_out: boolean;
  execution_timestamp: string;
  executed_at: string;
  error_message?: string | null;
}

export interface RecentActivityItem {
  execution_id: number;
  project_id: number;
  project_name: string;
  status: ExecutionStatus;
  total_tests: number;
  passed: number;
  failed: number;
  skipped: number;
  duration_seconds: number;
  created_at: string;
}

export interface DashboardSummaryResponse {
  total_projects: number;
  total_executions: number;
  successful_executions: number;
  executions_with_failed_tests: number;
  recent_activity: RecentActivityItem[];
}

export interface UserExecutionListItem {
  execution_id: number;
  project_id: number;
  project_name: string;
  status: ExecutionStatus;
  summary: TestSummary;
  duration_seconds: number;
  exit_code: number | null;
  error_message?: string | null;
  created_at: string;
}

export interface UserExecutionHistoryResponse {
  items: UserExecutionListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProjectExecutionHistoryItem {
  execution_id: number;
  project_id: number;
  status: ExecutionStatus;
  summary: TestSummary;
  duration_seconds: number;
  exit_code: number | null;
  error_message?: string | null;
  created_at: string;
}

export interface ProjectExecutionHistoryResponse {
  project_id: number;
  items: ProjectExecutionHistoryItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export type AnalyticsRange = '7d' | '30d' | 'all';

export interface AnalyticsSummary {
  total_projects: number;
  total_executions: number;
  successful_executions: number;
  executions_with_failed_tests: number;
  passed_tests: number;
  failed_tests: number;
  skipped_tests: number;
  error_tests: number;
  success_rate: number;
}

export interface ExecutionTrendPoint {
  date: string;
  executions: number;
  passed_executions: number;
  failed_executions: number;
}

export interface TestDistributionItem {
  outcome: 'passed' | 'failed' | 'skipped' | 'error' | string;
  count: number;
}

export interface ProjectActivityItem {
  project_id: number;
  project_name: string;
  execution_count: number;
  latest_execution_date: string | null;
  passed_tests: number;
  failed_tests: number;
  latest_status: string | null;
}

export interface DashboardAnalyticsResponse {
  date_range: AnalyticsRange;
  summary: AnalyticsSummary;
  execution_trends: ExecutionTrendPoint[];
  test_distribution: TestDistributionItem[];
  project_activity: ProjectActivityItem[];
}
