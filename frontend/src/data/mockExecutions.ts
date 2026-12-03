/**
 * DAY 15 UI PLACEHOLDER MOCK DATA – Test Executions & Reports
 * NOTE: Static UI placeholder data for Day 15 only.
 * Real execution history from SQLite will be connected on Day 16.
 */
import { ExecutionReportItem, TestExecution } from '../types';

export const MOCK_EXECUTIONS: TestExecution[] = [
  {
    id: 104,
    projectId: 1,
    projectName: 'Calculator Pytest Suite',
    status: 'completed',
    totalTests: 5,
    passedTests: 5,
    failedTests: 0,
    skippedTests: 0,
    errorTests: 0,
    durationSeconds: 0.42,
    exitCode: 0,
    errorMessage: null,
    createdAt: '2026-12-03T14:20:00Z',
    testCases: [
      { id: '1', nodeid: 'tests/test_calc.py::test_add', name: 'test_add', file: 'tests/test_calc.py', outcome: 'passed', durationSeconds: 0.08 },
      { id: '2', nodeid: 'tests/test_calc.py::test_subtract', name: 'test_subtract', file: 'tests/test_calc.py', outcome: 'passed', durationSeconds: 0.07 },
      { id: '3', nodeid: 'tests/test_calc.py::test_multiply', name: 'test_multiply', file: 'tests/test_calc.py', outcome: 'passed', durationSeconds: 0.09 },
      { id: '4', nodeid: 'tests/test_calc.py::test_divide', name: 'test_divide', file: 'tests/test_calc.py', outcome: 'passed', durationSeconds: 0.1 },
      { id: '5', nodeid: 'tests/test_calc.py::test_divide_by_zero', name: 'test_divide_by_zero', file: 'tests/test_calc.py', outcome: 'passed', durationSeconds: 0.08 },
    ],
  },
  {
    id: 103,
    projectId: 2,
    projectName: 'Sorting Algorithms Lab',
    status: 'completed',
    totalTests: 5,
    passedTests: 3,
    failedTests: 1,
    skippedTests: 1,
    errorTests: 0,
    durationSeconds: 1.18,
    exitCode: 1,
    errorMessage: null,
    createdAt: '2026-12-03T13:05:00Z',
    testCases: [
      { id: '1', nodeid: 'tests/test_sort.py::test_mergesort_empty', name: 'test_mergesort_empty', file: 'tests/test_sort.py', outcome: 'passed', durationSeconds: 0.12 },
      { id: '2', nodeid: 'tests/test_sort.py::test_mergesort_sorted', name: 'test_mergesort_sorted', file: 'tests/test_sort.py', outcome: 'passed', durationSeconds: 0.14 },
      { id: '3', nodeid: 'tests/test_sort.py::test_quicksort_duplicates', name: 'test_quicksort_duplicates', file: 'tests/test_sort.py', outcome: 'failed', durationSeconds: 0.45, errorMessage: 'AssertionError: assert [1, 2, 2, 3] == [1, 2, 3, 2]', traceback: 'def test_quicksort_duplicates():\n>   assert quicksort([3, 2, 1, 2]) == [1, 2, 2, 3]\nE   AssertionError: assert [1, 2, 3, 2] == [1, 2, 2, 3]' },
      { id: '4', nodeid: 'tests/test_sort.py::test_heapsort_negative', name: 'test_heapsort_negative', file: 'tests/test_sort.py', outcome: 'passed', durationSeconds: 0.25 },
      { id: '5', nodeid: 'tests/test_sort.py::test_timsort_benchmark', name: 'test_timsort_benchmark', file: 'tests/test_sort.py', outcome: 'skipped', durationSeconds: 0.01 },
    ],
  },
  {
    id: 102,
    projectId: 3,
    projectName: 'Graph Traversal Engine',
    status: 'timed_out',
    totalTests: 0,
    passedTests: 0,
    failedTests: 0,
    skippedTests: 0,
    errorTests: 0,
    durationSeconds: 10.0,
    exitCode: 124,
    errorMessage: 'Execution exceeded the 10-second watchdog timeout inside the Docker sandbox.',
    createdAt: '2026-12-02T18:45:00Z',
    testCases: [],
  },
  {
    id: 101,
    projectId: 4,
    projectName: 'Banking Ledger Validator',
    status: 'completed',
    totalTests: 4,
    passedTests: 4,
    failedTests: 0,
    skippedTests: 0,
    errorTests: 0,
    durationSeconds: 0.64,
    exitCode: 0,
    errorMessage: null,
    createdAt: '2026-12-02T15:10:00Z',
    testCases: [
      { id: '1', nodeid: 'tests/test_ledger.py::test_credit', name: 'test_credit', file: 'tests/test_ledger.py', outcome: 'passed', durationSeconds: 0.15 },
      { id: '2', nodeid: 'tests/test_ledger.py::test_debit', name: 'test_debit', file: 'tests/test_ledger.py', outcome: 'passed', durationSeconds: 0.16 },
      { id: '3', nodeid: 'tests/test_ledger.py::test_overdraft_blocked', name: 'test_overdraft_blocked', file: 'tests/test_ledger.py', outcome: 'passed', durationSeconds: 0.18 },
      { id: '4', nodeid: 'tests/test_ledger.py::test_rounding', name: 'test_rounding', file: 'tests/test_ledger.py', outcome: 'passed', durationSeconds: 0.15 },
    ],
  },
  {
    id: 100,
    projectId: 5,
    projectName: 'Matrix Solver Assignment',
    status: 'infrastructure_error',
    totalTests: 0,
    passedTests: 0,
    failedTests: 0,
    skippedTests: 0,
    errorTests: 0,
    durationSeconds: 0.0,
    exitCode: -1,
    errorMessage: 'Docker sandbox daemon is unavailable on this host.',
    createdAt: '2026-12-01T11:30:00Z',
    testCases: [],
  },
];

export const MOCK_REPORTS: ExecutionReportItem[] = MOCK_EXECUTIONS.map((exec) => ({
  reportId: `RPT-${exec.id}`,
  executionId: exec.id,
  projectName: exec.projectName,
  executionDate: exec.createdAt,
  status: exec.status,
  passRate:
    exec.totalTests > 0
      ? Math.round((exec.passedTests / exec.totalTests) * 100)
      : 0,
}));
