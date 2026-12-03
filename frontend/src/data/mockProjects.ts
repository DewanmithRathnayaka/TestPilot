/**
 * DAY 15 UI PLACEHOLDER MOCK DATA – Projects
 * NOTE: Static UI placeholder data for Day 15 only.
 * Real project records from SQLite will be connected on Day 16.
 */
import { Project } from '../types';

export const MOCK_PROJECTS: Project[] = [
  {
    id: 1,
    name: 'Calculator Pytest Suite',
    description: 'Core arithmetic operations, division-by-zero guards, and unit tests.',
    language: 'Python 3.11',
    status: 'Tested',
    validationStatus: 'Valid',
    sourceFileCount: 3,
    testFileCount: 2,
    createdAt: '2026-11-28T09:15:00Z',
  },
  {
    id: 2,
    name: 'Sorting Algorithms Lab',
    description: 'MergeSort, QuickSort, and HeapSort implementations with edge-case tests.',
    language: 'Python 3.11',
    status: 'Tested',
    validationStatus: 'Valid',
    sourceFileCount: 4,
    testFileCount: 3,
    createdAt: '2026-11-29T14:30:00Z',
  },
  {
    id: 3,
    name: 'Graph Traversal Engine',
    description: 'BFS, DFS, and Dijkstra shortest path algorithms for CS301.',
    language: 'Python 3.11',
    status: 'Tested',
    validationStatus: 'Valid',
    sourceFileCount: 5,
    testFileCount: 2,
    createdAt: '2026-11-30T10:00:00Z',
  },
  {
    id: 4,
    name: 'Banking Ledger Validator',
    description: 'Transaction parser, balance invariants, and decimal precision checks.',
    language: 'Python 3.11',
    status: 'Validated',
    validationStatus: 'Valid',
    sourceFileCount: 6,
    testFileCount: 4,
    createdAt: '2026-12-01T16:45:00Z',
  },
  {
    id: 5,
    name: 'Matrix Solver Assignment',
    description: 'Gaussian elimination and determinant calculator.',
    language: 'Python 3.11',
    status: 'Uploaded',
    validationStatus: 'Pending',
    sourceFileCount: 2,
    testFileCount: 1,
    createdAt: '2026-12-02T08:20:00Z',
  },
  {
    id: 6,
    name: 'Broken Syntax Submission',
    description: 'Sample archive with an intentional syntax error in tests/.',
    language: 'Python 3.11',
    status: 'Invalid',
    validationStatus: 'Invalid',
    sourceFileCount: 1,
    testFileCount: 1,
    createdAt: '2026-12-02T12:10:00Z',
  },
];
