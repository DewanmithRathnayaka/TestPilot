# TestPilot – Dashboard Analytics & Data Visualization (Day 17)

## 1. Overview
The TestPilot Dashboard (`/`) aggregates real SQLite records (`Project`, `TestExecution`, `TestCaseResultRecord`) strictly scoped to the authenticated user (`current_user.id`) and visualizes them with **Recharts**.

---

## 2. Available KPIs & Formulas
- **Total Projects:** Lifetime count of `Project` rows owned by the authenticated user.
- **Test Executions:** Count of `TestExecution` rows within the selected date range (`7d`, `30d`, or `all`).
- **Passed Tests:** Sum of individual test cases with `outcome == 'passed'` in the selected range.
- **Failed Tests:** Sum of individual test cases with `outcome == 'failed'` in the selected range.
- **Overall Test Success Rate:**
  $$\text{Test Success Rate} = \begin{cases} \frac{\text{passed\_tests}}{\text{passed\_tests} + \text{failed\_tests}} \times 100 & \text{if } (\text{passed\_tests} + \text{failed\_tests}) > 0 \\ 0.0\% & \text{otherwise} \end{cases}$$
  *Skipped and error cases are excluded from the denominator; zero-execution accounts safely return `0.0%`.*

---

## 3. Analytics API Endpoint
`GET /api/dashboard/analytics?range=7d|30d|all` (JWT Bearer required)

- **Query Validation:** `range` is strictly validated against `Literal["7d", "30d", "all"]` (returns HTTP `422` for invalid values).
- **Response Structure:**
  - `date_range`: `"7d" | "30d" | "all"`
  - `summary`: `total_projects`, `total_executions`, `successful_executions`, `executions_with_failed_tests`, `passed_tests`, `failed_tests`, `skipped_tests`, `error_tests`, `success_rate`
  - `execution_trends`: Chronologically sorted `{ date, executions, passed_executions, failed_executions }` (missing dates filled with `0` for `7d`/`30d`)
  - `test_distribution`: Aggregated `{ outcome, count }` directly from `TestCaseResultRecord`
  - `project_activity`: Per-project `{ project_id, project_name, execution_count, latest_execution_date, passed_tests, failed_tests, latest_status }`

---

## 4. Charts & Components (`frontend/src/components/dashboard/`)
- `AnalyticsSummary.tsx`: 5 responsive KPI `StatCard`s.
- `AnalyticsDateFilter.tsx`: `Last 7 Days` / `Last 30 Days` / `All History` selector.
- `ExecutionTrendChart.tsx`: Recharts `LineChart` (Total Runs, Clean Runs, Runs w/ Failures).
- `TestDistributionChart.tsx`: Recharts Donut `PieChart` (Passed, Failed, Skipped, Error).
- `ProjectActivityTable.tsx`: Per-project summary table with navigation to `/projects`.
- `AnalyticsEmptyState.tsx`: Clean empty state when zero executions exist.

---

## 5. Ownership & Security
- Every SQL query filters by `current_user.id` derived from the verified JWT — client-provided user IDs are never accepted.
- Aggregations run in SQL (`COUNT`, `SUM`, `GROUP BY`, `MAX`) to avoid N+1 queries.
