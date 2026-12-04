# TestPilot – Project Management, Search & Filtering (Day 19)

## 1. Project Management Features
- **List & Stats (`GET /api/projects`):** Returns all projects owned by `current_user.id`, enriched with `total_executions` and `latest_execution_status` via SQL aggregation (no N+1 queries).
- **Project Details (`GET /api/projects/{id}` & `ProjectDetailsPage.tsx`):** Displays overview, language, validation status, source/test file counts, total executions, latest status, and paginated project execution history.
- **Edit Project (`PUT /api/projects/{id}` & `EditProjectModal.tsx`):** Updates name (2–100 chars), description (max 1000 chars), and language with frontend + Pydantic validation.
- **Archive vs. Permanent Deletion:**
  - `POST /api/projects/{id}/archive` sets `status='Archived'` while preserving all `TestExecution` and `TestCaseResultRecord` history and PDF reports.
  - `DELETE /api/projects/{id}` requires an explicit `ConfirmDialog` warning that permanent deletion cascades to associated execution history.

---

## 2. Search, Filtering & Sorting
- **Projects (`GET /api/projects`):**
  - `search`: Case-insensitive `ILIKE` match on `name`, `description`, or `language` (whitespace trimmed; debounced 300ms on frontend).
  - `language` & `status`: Server-side SQL filters.
  - `sort`: `newest`, `oldest`, `name_asc`, `name_desc`.
- **Execution History (`GET /api/executions`):**
  - `search`: Matches `Project.name` or numeric `#<execution_id>`.
  - `status`: `all`, `completed`, `failed_tests`, `timed_out`, `infrastructure_error`.
  - `range`: `7d`, `30d`, `all`.
  - `sort`: `newest` (`created_at DESC, id DESC`) or `oldest` (`created_at ASC, id ASC`).

---

## 3. Authorization & Validation
- Every project and execution endpoint requires JWT authentication (`401`) and enforces `user_id == current_user.id` (`403 Forbidden`).
- Invalid `sort` or `range` query parameters are rejected with `HTTP 422`.
- All SQL queries use SQLAlchemy parameterized ORM filters (zero raw string interpolation / SQL injection risk).
