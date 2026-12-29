# TestPilot – 21-Day Development Progress Tracker

This document tracks daily milestones, completed objectives, and upcoming phases across our 21-day development roadmap.

---

## 📅 Roadmap Overview

| Week | Focus Area | Status |
|---|---|---|
| **Week 1 (Days 1–7)** | Foundations, Architecture, Auth, Database & Upload Pipeline | 🟢 Completed (Days 1–7 Complete) |
| **Week 2 (Days 8–14)** | Docker Sandboxing, Pytest Engine & Result Processing | 🟢 Completed (Days 8–14 Complete) |
| **Week 3 (Days 15–21)** | Frontend Dashboard, PDF Reporting & Final Hardening | 🟢 Completed (Days 15–21 Complete) |

---

## 🚀 Daily Breakdown

### 📍 Week 1: Foundations, Architecture & Ingestion

- [x] **Day 1: Project Understanding, Requirements & System Architecture**
  - Clarified university project objectives and student learning goals.
  - Defined functional (FR-01 to FR-11) and non-functional requirements (NFR-01 to NFR-17).
  - Designed high-level client-server architecture with Docker sandbox model.
  - Authored foundational documentation: `README.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `DEVELOPMENT_PROGRESS.md`, `DECISIONS.md`.
  - Conducted 10-question fundamental knowledge check.

- [x] **Day 2: Development Environment & Initial Project Setup**
  - Verified system environment: installed Python 3.12.10 and Node.js v26.13.1 (npm 11.20.0). Verified Git 2.55 and VS Code 1.147.
  - Created project directory structure: `backend/`, `frontend/`, `.gitignore`, `.env.example`.
  - Configured Python virtual environment (`backend/.venv`) and installed dependencies: `fastapi`, `uvicorn[standard]`, `pydantic`, `httpx`.
  - Created initial FastAPI application with `GET /api/health` returning operational status JSON.
  - Configured CORS middleware for local frontend origins (`http://localhost:5173`).
  - Created React frontend with Vite & TypeScript in `frontend/`.
  - Created welcome UI displaying platform name, brand mark, and dynamic backend connectivity status.

- [x] **Day 3: FastAPI Fundamentals & REST API Development**
  - Mastered REST principles, HTTP methods, JSON structures, parameters, and HTTP status codes.
  - Refactored backend into clean, modular structure (`core/config.py`, `schemas/`, `api/routes.py`, `app/main.py`).
  - Implemented core REST endpoints: `/api/health`, `/api/info`, `/api/`, `/api/test-message` (validated POST), `/api/greeting`, and `/api/items/{id}` (404 handling).
  - Verified Swagger documentation at `/docs` and automated test suite (`backend/test_api.py`) passing 8/8 tests.

- [x] **Day 4: SQLite & SQLAlchemy Database Development**
  - Installed SQLAlchemy 2.1.9 in backend virtual environment.
  - Implemented database session management (`app/db/session.py`): engine, `SessionLocal`, declarative `Base`, and `get_db()` dependency.
  - Created SQLAlchemy ORM `Project` model (`app/models/project.py`) with columns: `id`, `name`, `description`, `language`, `status`, `created_at`.
  - Created Pydantic models (`app/schemas/project.py`): `ProjectCreate`, `ProjectUpdate`, and `ProjectResponse`.
  - Implemented complete CRUD REST endpoints (`app/api/projects.py`).
  - Built automated test suite (`backend/test_database.py`) passing 10/10 tests without regressions.

- [x] **Day 5: User Authentication & JWT Authorization**
  - Installed security dependencies: `pwdlib[argon2]`, `pyjwt`, `python-multipart`, `email-validator`.
  - Implemented cryptographic password hashing using Argon2id (`app/core/security.py`).
  - Implemented JWT token generation and verification using HMAC-SHA256 (`HS256`) with a 60-minute expiration window.
  - Created SQLAlchemy `User` model (`app/models/user.py`):
    - Table `users` with columns: `id` (PK), `username` (unique), `email` (unique), `hashed_password`, `created_at`.
    - One-to-many relationship with `projects` table (`cascade="all, delete-orphan"`).
  - Updated `Project` model with `user_id` foreign key referencing `users.id` and `owner` relationship.
  - Applied safe SQLite migration without data loss (`ALTER TABLE projects ADD COLUMN user_id INTEGER`).
  - Implemented Authentication API endpoints (`app/api/auth.py`):
    - `POST /api/auth/register`: Pydantic validation, duplicate checks, Argon2id hashing, returns 201 Created.
    - `POST /api/auth/login`: OAuth2 password form, verifies hash, issues JWT access token.
    - `GET /api/auth/me`: Protected endpoint returning user profile.
  - Created reusable FastAPI authentication dependency `get_current_user` (`app/api/deps.py`).
  - Enforced multi-tenant project authorization in `app/api/projects.py`:
    - Users can only create, list, view, update, and delete their own projects.
    - Unauthorized access attempts between different users strictly return `403 Forbidden`.
  - Built automated test suite `backend/test_auth.py` passing 19/19 tests. Full pipeline now passes 37/37 tests.
  - Connected React frontend: Login/Registration forms, JWT session handling, header user badge, sign out, and protected projects view.

- [x] **Day 6: Project Upload Pipeline & File Security**
  - Designed secure upload service (`app/services/upload_service.py`):
    - Streamed reading with strict bounded buffer (10 MB max upload limit).
    - File header magic bytes verification (`PK` prefix) rejecting disguised executables or text files.
    - Comprehensive Zip Slip protection: path traversal rejection for `..`, absolute paths, Windows drive paths, and target directory escape validation via `is_relative_to()`.
    - Zip Bomb defenses: 50 MB total uncompressed size limit, 10 MB single file limit, 500 entry limit, 100:1 compression ratio threshold.
    - Rejection of symbolic links (`0o120000` mode) and special filesystem entries.
    - Isolated storage allocation: `uploads/projects/user_{id}/{uuid}/`.
    - Automatic cleanup: corrupted or invalid archives are pruned from disk on error.
  - Implemented static Python project structure validation:
    - Enforced mandatory standard layout: `src/` (with `.py` files) and `tests/` (with `test_*.py` files).
    - Rejects projects missing `src/` or `tests/` with clear student-friendly diagnostics.
    - Statically inspects filesystem structure without executing code or installing dependencies.
  - Updated SQLite database schema safely:
    - Added `original_filename`, `storage_path`, `source_file_count`, `test_file_count`, `validation_status` to `projects` table.
    - Preserved existing database records with zero data loss.
  - Implemented authenticated upload API endpoint:
    - `POST /api/projects/upload` accepting multipart ZIP files with Bearer token authentication.
    - Returns safe metadata (`ProjectResponse`) while keeping internal storage paths private.
  - Built automated test suite `backend/test_upload.py` passing 17/17 tests (normal, validation, and security attack vectors).
  - Full automated regression pipeline passing 54/54 tests across Days 3–6.
  - Connected React frontend: added ZIP upload dropzone, file size indicator, extraction progress feedback, and project card file counters.

- [x] **Day 7: Project Static Analysis & Code Discovery Engine**
  - Designed pure static inspection engine (`app/services/project_analyzer.py`):
    - Recursive filesystem discovery with `os.walk` and `pathlib.Path`: safely categorizes `src/` modules, `tests/` suites, dependencies, and READMEs.
    - Excludes cache artifacts (`__pycache__`, `.pyc`, `.pyo`), hidden files, and rejects symbolic links.
    - Automatically unwraps single wrapper directories matching standard Day 6 layout conventions.
    - Implemented AST-based static syntax error detection (`ast.parse()`) with precise line, column, and error message reporting without executing code.
    - Implemented static AST Pytest test candidate discovery: extracts top-level `test_*` functions (including `async def`), `Test*` classes, and class `test_*` methods.
    - Ignored helper functions (`helper()`, `setup()`) and standard application classes (`Calculator`, `MockUser`).
    - Implemented non-invasive `requirements.txt` inspection: checks for `pytest` declaration, extracts packages, handles inline comments, and logs warnings on malformed lines without running `pip` or touching the network.
    - Enforced strict 1 MB file safety limit (`MAX_INSPECT_FILE_SIZE`) to prevent memory spikes on oversized files.
    - Maintained security boundary: verified code is **never executed** (no `exec()`, `eval()`, `subprocess`, `importlib`, or `sys.modules` pollution).
  - Defined Pydantic schemas (`app/schemas/analysis.py`):
    - `SyntaxErrorDetail` (file, line, column, message).
    - `ProjectAnalysisResponse` (structural validity, file counts, candidate metrics, syntax errors, dependency info, advisory warnings).
  - Implemented authenticated REST API endpoint:
    - `POST /api/projects/{id}/analyze` requiring Bearer JWT authentication and multi-tenant project ownership.
    - Synchronizes project status to `"Analyzed"`, updates source/test file counts in SQLite database, and returns comprehensive static analysis summary.
  - Built comprehensive automated test suite `backend/test_analysis.py`:
    - All 25 required test cases verified with 100% pass rate.
    - 4 API integration tests verified (401 unauthenticated, 403 unauthorized, 404 not found, 200 authorized).
    - Full regression pipeline verified across Days 3–7: **83/83 total automated tests passing**.
  - Enhanced React frontend:
    - Added "🔍 Analyze AST" trigger to each project card in the dashboard.
    - Created Static Analysis Report modal displaying structural validity, discovery metrics, AST candidate counts, syntax error tables, and advisory warnings.
    - Clean TypeScript compilation with Vite (`npm run build`).

---

### 📍 Week 2: Sandboxing, Pytest Execution & Result Parsing

- [x] **Day 8: Docker Fundamentals & Container Architecture**
  - Mastered 16 foundational Docker concepts: Engine, daemon, images, containers, volumes, bind mounts, networking, SDK, resource limits.
  - Formulated full 9-stage execution lifecycle (Upload -> Validation -> Extraction -> AST -> Provisioning -> Execution -> Aggregation -> Cleanup -> Persistence).
  - Designed defense-in-depth container security model: non-root (`UID 1000`), `--network none`, CPU (0.5), memory (256MB), PIDs (100), 30s timeout watchdog, `--cap-drop ALL`, `no-new-privileges`, `--read-only` root, `tmpfs /tmp`, read-only project bind mount, and zero host Docker socket exposure.
  - Analyzed why Docker is not an absolute hypervisor boundary and formulated multi-layered defenses.
  - Performed non-invasive host diagnostics (`docker`, `docker compose`, `docker info`, `docker ps`, `wsl --status`, `python`, `node`, `npm`):
    - Confirmed Python 3.12.10, Node v26.13.1, npm 11.20.0, WSL2 with Ubuntu.
    - Diagnosed that Docker Desktop is not yet installed on host; documented step-by-step setup guide without making unauthorized system changes.
  - Authored comprehensive architectural blueprint `docs/DOCKER_ARCHITECTURE.md`.
  - Designed future modular components: `docker_manager.py`, `execution_service.py`, `result_parser.py`.
  - Verified regression test pipeline: all **83/83 automated tests continue to pass with 100% success**.
  - Verified frontend build passes cleanly with TypeScript and Vite.
  - Maintained security boundary: **zero uploaded code was executed on the host or inside containers today**.

- [x] **Day 9: Docker Container Manager Implementation**
  - Added official Docker SDK for Python (`docker>=7.0.0,<8.0.0`) to `backend/requirements.txt` and verified in `.venv`.
  - Created trusted minimal runner Dockerfile (`docker/runner/Dockerfile`):
    - Uses pinned `python:3.11-slim-bookworm` base image.
    - Configures unprivileged `sandboxuser` (`UID/GID 1000`).
    - Pre-installs pinned testing packages (`pytest==8.1.1`, `pytest-json-report==1.5.0`).
    - Configures working directory `/workspace` with unprivileged ownership.
    - Sets default diagnostic echo command (`python -c "print('TestPilot Docker Runner Ready')"`).
    - Excludes student files, secrets, and Docker socket.
  - Implemented Docker Container Manager service (`app/services/docker_manager.py`):
    - Daemon connectivity probe via `ping()`.
    - Local runner image presence detection (`images.get()`).
    - Full security configuration injection (`--network none`, `mem_limit=128m`, `pids_limit=64`, `user=1000:1000`, `cap_drop=ALL`, `security_opt=no-new-privileges`, `read_only=True`, `tmpfs=/tmp`).
    - Safe container lifecycle operations: `create_sandbox_container`, `start_container`, `wait_for_completion`, `get_container_logs`, `stop_container`, and `remove_container`.
    - Execution watchdog timer terminating hanging containers on timeout.
    - Guaranteed cleanup in `finally` block preventing container leaks.
  - Defined Pydantic schemas (`app/schemas/docker_schemas.py`):
    - `DockerHealthResponse` (non-sensitive status report).
    - `SafeContainerRunResult` (exit code, logs, duration, cleanup confirmation).
  - Implemented safe diagnostic endpoint (`app/api/docker_routes.py`):
    - `GET /api/docker/health` returning daemon status without starting containers or exposing internal paths.
  - Built comprehensive automated test suite (`backend/test_docker.py`):
    - Verified all 22 mock and diagnostic tests covering lifecycle, timeouts, cleanup, security profile, and health endpoint.
    - Separated mock tests from live daemon checks.
  - Ran complete test regression pipeline across Days 3–9:
    - **105 / 105 automated tests passing with 100% success rate**.
  - Preserved database records (39 users, 34 projects).
  - Verified frontend build passes cleanly.
  - Maintained security boundary: **zero student code was executed on host or inside containers**.

- [x] **Day 10: Docker Sandbox Security & Hardening**
  - Designed and implemented centralized security configuration (`app/core/docker_config.py`):
    - Validated Pydantic model `DockerSandboxSecurityConfig` with strict field validators.
    - Prevents security setting degradation (rejects `privileged=True`, non-`none` network modes, and `root` user).
    - Hardens resource quotas: memory (128 MB), swap (128 MB), CPU quota (0.5 core), PIDs (64), and execution watchdog (10s).
  - Strengthened `DockerManager` with active volume mount validation:
    - Explicitly blocks `/var/run/docker.sock` to prevent host daemon takeover.
    - Explicitly blocks mounting sensitive host files (`.env`, `testpilot.db`).
    - Enforces read-only (`ro`) mode on all container bind mounts.
  - Authored comprehensive threat model & security specification in `docs/SECURITY.md`:
    - Evaluated 11 critical threat vectors (malicious code, loops, OOM, fork bombs, filesystem traversal, network exfiltration, secrets theft, multi-tenant tampering, Zip Slip, malicious dependencies, container leaks).
    - Documented container security verification status matrix distinguishing mock-verified vs live-verified controls.
    - Analyzed shared-kernel container boundaries vs hardware hypervisors and documented future mitigations (gVisor, Kata).
  - Built automated sandbox security verification suite (`backend/test_sandbox_security.py`):
    - 20 comprehensive unit tests verifying actual generated Docker kwargs and validator rejections.
  - Full automated regression test pipeline passing:
    - **125 / 125 automated tests passing with 100% success rate**.
  - Database records preserved (45 users, 39 projects).
  - Maintained security boundary: **zero student code was executed on host or inside containers**.

- [x] **Day 11: Pytest Execution Engine & Sandbox Integration**
  - Designed and implemented end-to-end sandboxed Pytest execution pipeline:
    - `backend/app/schemas/execution.py`: Defined `TestCaseResult` and `TestExecutionResponse` schemas capturing test node IDs, outcomes, durations, assertion failures, tracebacks, raw stdout/stderr, and timing metadata.
    - `backend/app/services/result_parser.py`: Implemented robust, multi-layer parser for `pytest-json-report` format with terminal stdout fallback parser and boundary sentinel extractor (`---TESTPILOT_REPORT_BEGIN---` / `---TESTPILOT_REPORT_END---`).
    - `backend/app/services/execution_service.py`: Orchestrated ephemeral execution lifecycle:
      - Validates storage path and `tests/` directory presence.
      - Checks Docker daemon and trusted runner image availability without crashing.
      - Prepares isolated ephemeral host workspace excluding symlinks, `.pyc`, and `__pycache__`.
      - Mounts workspace strictly Read-Only (`/workspace:ro`).
      - Injects fixed Pytest command with `--json-report` and short tracebacks (`--tb=short`).
      - Enforces 10-second watchdog execution timeout (code 124).
      - Guarantees container and host workspace destruction in `finally` block.
    - `backend/app/api/projects.py`: Exposed `POST /api/projects/{project_id}/run-tests`:
      - Requires JWT authentication and strictly enforces project ownership (403 Forbidden).
      - Synchronizes SQLite project status to `"Tested"` upon completion.
    - `frontend/src/config.ts` & `frontend/src/App.tsx`: Updated React frontend:
      - Added "▶ Run Tests" action with loading indicator on each project card.
      - Added status badges and execution metrics summary pill.
      - Implemented full Test Results Modal with tabbed views (Test Cases with collapsible tracebacks, stdout terminal, stderr terminal).
      - Verified production build compiles cleanly (`tsc && vite build`).
  - Created automated test suite (`backend/test_execution.py`):
    - 18 comprehensive tests covering structured JSON parsing, failure tracebacks, fallback regex parsing, boundary extraction, Situations A–F (success, failure, skipped, invalid structure, missing storage, watchdog timeout, container cleanup, workspace deletion, Docker offline diagnostics), and API authorization (401, 403, 404, 200).
  - Full automated regression test pipeline passing across Days 3–11:
    - **143 / 143 automated tests passing with 100% success rate** across 8 test suites (`test_api.py`, `test_database.py`, `test_auth.py`, `test_upload.py`, `test_analysis.py`, `test_docker.py`, `test_sandbox_security.py`, `test_execution.py`).
  - Database records preserved (57 users, 49 projects).
  - Maintained security boundary: **uploaded student code is NEVER executed on the host server; all execution is confined to hardened Docker containers**.

- [x] **Day 12: Test Result Processing, Structured Reporting & Execution History**
  - Standardized structured result schemas (`backend/app/schemas/execution.py`):
    - Separated execution-level status (`completed`, `failed`, `timed_out`, `infrastructure_error`) from individual test outcomes (`passed`, `failed`, `skipped`, `error`).
    - Added nested `TestSummary`, `TestExecutionHistoryItem`, and `TestExecutionHistoryResponse` models.
  - Hardened and improved `backend/app/services/result_parser.py`:
    - Recomputes summary counts directly from individual `TestCaseResult` items to guarantee consistency.
    - Extracts collection and syntax errors (`exit_code == 2` / `collectors` failures).
    - Rejects missing, malformed, oversized (> 2 MB), and empty (`exit_code == 5`) test reports instead of reporting false success.
    - Enforces path traversal checks when reading report files.
    - Truncates failure messages (500 chars) and tracebacks (4000 chars) before persistence/response.
  - Added SQLite execution history models (`backend/app/models/test_execution.py`):
    - `TestExecution` and `TestCaseResultRecord` tables created automatically without resetting existing data.
  - Implemented execution history API endpoints (`backend/app/api/projects.py`):
    - `POST /api/projects/{project_id}/run-tests` now persists runs and individual test case results.
    - `GET /api/projects/{project_id}/executions` returns latest-first paginated history (ownership enforced).
    - `GET /api/projects/{project_id}/executions/{execution_id}` returns full structured run details.
  - Improved React frontend (`frontend/src/App.tsx`, `frontend/src/config.ts`):
    - Added clear status banners for `completed`, `failed`, `timed_out`, and `infrastructure_error`.
    - Added expandable failure details (message + traceback) for failed/error test cases.
    - Added **"📜 History"** modal per project to browse past runs and inspect historical results.
    - Verified `tsc && vite build` compiles cleanly (669ms).
  - Created `backend/test_result_processing.py` (20 tests covering all 15 parser edge cases + DB history & API authorization).
  - Full automated regression test pipeline passing across Days 3–12:
    - **163 / 163 automated tests passing with 100% success rate** across 9 test suites (`test_api.py`, `test_database.py`, `test_auth.py`, `test_upload.py`, `test_analysis.py`, `test_docker.py`, `test_sandbox_security.py`, `test_execution.py`, `test_result_processing.py`).
  - Note: Docker is not installed on the local Windows host, so container execution tests use mocked Docker SDK / report fixtures; live Docker cgroup enforcement remains pending a Docker-enabled host.

- [x] **Day 13: Test Execution History & Database Integration**
  - Extended SQLAlchemy relationships (`backend/app/models/user.py`, `backend/app/models/test_execution.py`) with bidirectional `User <-> TestExecution` and `Project <-> TestExecution <-> TestCaseResultRecord` cascade links.
  - Hardened execution lifecycle persistence (`backend/app/api/projects.py`):
    - Creates `TestExecution` with initial `running` status once pre-execution checks pass.
    - Wraps `execution_service.run_project_tests()` in `try/except`, updating `running -> failed` on unexpected backend exceptions and rolling back safely on DB errors.
  - Upgraded `GET /api/projects/{project_id}/executions`:
    - Added predictable `page` / `page_size` (max 50) pagination returning `items`, `total`, `page`, `page_size`, `total_pages`.
    - Added SQL-computed `ProjectExecutionStatistics` (`total_executions`, `successful_executions`, `executions_with_failed_tests`, `timed_out_executions`, `infrastructure_error_executions`, `most_recent_execution_at`, `latest_execution_status`).
    - Stable sort order: `created_at DESC, id DESC`.
  - Enhanced React frontend (`frontend/src/App.tsx`):
    - Added project-level execution statistics cards and `◀ Previous` / `Next ▶` pagination controls in the Execution History modal.
    - Verified `tsc && vite build` compiles cleanly (628ms).
  - Created `backend/test_execution_history.py` (20 tests covering DB relationships, persistence, pagination, sorting, ownership 403, cross-project 404, and all execution workflow outcomes).
  - Full automated regression test pipeline passing across Days 3–13:
    - **183 / 183 automated tests passing with 100% success rate** across 10 test suites.

- [x] **Day 14: Testing Engine Verification & Reliability Testing**
  - Created 12 controlled, harmless sample project fixtures under `backend/test_fixtures/`.
  - Hardened `backend/app/services/execution_service.py` container cleanup `finally` block with safe logging and retry on `remove_container` failure.
  - Created `backend/test_qa_verification.py` (15 QA & reliability tests) and `docs/QA_TEST_MATRIX.md` (20-row QA matrix).
  - Executed full 11-suite regression pipeline: **198 / 198 automated tests passed** (0 failed; 3 live Docker kernel cgroup/network tests marked **BLOCKED** because Docker Engine is not installed on the Windows host).
  - Verified frontend production build (`tsc && vite build` passed in 702ms).

---

### 📍 Week 3: Frontend Dashboard, PDF Reporting & Final Evaluation

- [x] **Day 15: React Frontend Development & Dashboard UI**
  - Installed `react-router-dom`, `lucide-react`, `tailwindcss`, and `@tailwindcss/vite` in `frontend/`.
  - Organized `frontend/src/` into modular folders: `components/layout/`, `components/common/`, `pages/`, `routes/`, `data/`, and `types/`.
  - Built reusable components: `AppLayout`, `Sidebar` (responsive fixed rail on desktop, slide-over drawer on mobile), `TopNavbar`, `PageHeader`, `StatCard`, `Button`, `EmptyState`, `LoadingState`, and `StatusBadge`.
  - Created TypeScript interfaces in `frontend/src/types/index.ts` (`Project`, `TestExecution`, `TestCaseResult`, `DashboardStats`, `ExecutionReportItem`).
  - Created isolated Day 15 mock data files (`mockDashboard.ts`, `mockProjects.ts`, `mockExecutions.ts`) — zero fake backend API calls.
  - Built 7 pages: `DashboardPage`, `ProjectsPage` (with live search), `ExecutionsPage` (with working All/Passed/Failed/Timed out filters), `ExecutionDetailsPage` (with expandable tracebacks), `ReportsPage` (PDF download placeholder), `SettingsPage`, and `NotFoundPage`.
  - Verified `npx tsc --noEmit` (0 errors) and `npm run build` (`vite build` succeeded in 2.44s).
  - Verified backend QA suite (`test_qa_verification.py`: 15/15 passed) remains unaffected.

- [x] **Day 16: React and FastAPI Integration**
  - Added `GET /api/dashboard/summary` and `GET /api/executions` (`backend/app/api/dashboard.py`) for user-scoped dashboard statistics and cross-project paginated history.
  - Installed `axios` and created centralized API layer (`frontend/src/api/client.ts`, `authApi.ts`, `projectApi.ts`, `executionApi.ts`, `reportApi.ts`) with JWT interceptors and unified HTTP error handling.
  - Implemented `AuthContext`, `ProtectedRoute`, `LoginPage`, and `RegisterPage`.
  - Connected `DashboardPage`, `ProjectsPage` (create, ZIP upload with progress, AST analysis, run tests, delete), `ExecutionsPage`, `ExecutionDetailsPage`, `ReportsPage` (real records, PDF download marked unavailable), and `SettingsPage` to live FastAPI endpoints; removed Day 15 mock data files.
  - Created `backend/test_api_integration.py` (14 real API integration tests) and verified all **12 backend suites (212 tests)** and `tsc --noEmit` + `vite build` pass cleanly.

- [x] **Day 17: Dashboard Analytics & Data Visualization**
  - Added `GET /api/dashboard/analytics?range=7d|30d|all` (`backend/app/api/dashboard.py`, `backend/app/schemas/execution.py`) using SQLAlchemy `GROUP BY` / `SUM` / `COUNT` aggregations scoped strictly to `current_user.id` (no N+1 queries).
  - Installed `recharts` in `frontend/` and built modular components under `frontend/src/components/dashboard/`: `AnalyticsDateFilter`, `AnalyticsSummary` (5 KPI cards with `Test Success Rate = passed / (passed + failed) * 100`), `ExecutionTrendChart` (LineChart), `TestDistributionChart` (Donut PieChart), `ProjectActivityTable`, and `AnalyticsEmptyState`.
  - Upgraded `DashboardPage.tsx` with live date-range filtering, loading/error/empty states, and recent activity.
  - Created `backend/test_dashboard_analytics.py` (10 tests covering KPIs, success rate, empty DB, 7d/30d/all date filtering, chronological trends, `TestCaseResultRecord` distribution, project activity, and multi-tenant isolation).
  - Created `docs/DASHBOARD_ANALYTICS.md`.

- [x] **Day 18: PDF Report Generation & Downloading**
  - Added `reportlab>=4.1.0,<5.0.0` to `backend/requirements.txt` and installed `reportlab==4.5.1` in `.venv`.
  - Implemented in-memory PDF generator `backend/app/services/report_service.py` (`generate_execution_pdf`) with header, project/execution metadata, summary table + Day 17 success rate, ReportLab bar chart, repeating-header test results table, failure/traceback details, and page-numbered footer.
  - Added `GET /api/projects/{project_id}/executions/{execution_id}/report` in `backend/app/api/projects.py` returning `application/pdf` with `Content-Disposition: attachment; filename="testpilot-report-{execution_id}.pdf"`.
  - Connected binary PDF downloads (`responseType: 'blob'`) in `frontend/src/api/reportApi.ts`, `ReportsPage.tsx`, and `ExecutionDetailsPage.tsx` with proper `URL.revokeObjectURL` cleanup.
  - Created `backend/test_pdf_reports.py` (12 tests verifying `%PDF-1.` structure, ASCII85+FlateDecode stream text, multi-page pagination, XML escaping, 401/403/404, and zero path leaks) and `docs/PDF_REPORTS.md`.
  - Full 14-suite backend regression pipeline passing (**234 / 234 tests**).

- [x] **Day 19: Project Management, Search, Filtering & Application Polish**
  - Enriched `ProjectResponse` (`total_executions`, `latest_execution_status`) and added server-side `search`, `language`, `status`, `sort` (`newest`, `oldest`, `name_asc`, `name_desc`) on `GET /api/projects`, plus `POST /api/projects/{id}/archive` to preserve execution history.
  - Upgraded `GET /api/executions` (`backend/app/api/dashboard.py`) with `search` (project name / `#id`), `status` (`completed`, `failed_tests`, `timed_out`, `infrastructure_error`), `range` (`7d`, `30d`, `all`), and `sort` (`newest`, `oldest`).
  - Built `ProjectDetailsPage.tsx` (`/projects/:projectId`), `EditProjectModal.tsx`, and `ConfirmDialog.tsx`; upgraded `ProjectsPage.tsx` and `ExecutionsPage.tsx` with 300ms debounced search, filters, sorting, and reset controls; removed non-functional theme buttons from `SettingsPage.tsx`.
  - Created `backend/test_project_management.py` (12 tests) and `docs/PROJECT_MANAGEMENT.md`.
  - Full 15-suite backend regression pipeline passing (**246 / 246 tests**) and `tsc --noEmit` + `vite build` passing cleanly.

- [x] **Day 20: Comprehensive Testing, Bug Fixing & Security Verification**
  - Conducted full-stack audit across backend APIs, upload/AST/Docker/execution/PDF services, SQLite DB, and React frontend.
  - Fixed 4 code bugs (`BUG-01` disk cleanup on project delete, `BUG-02` bounded decompressed byte counting during ZIP extraction, `BUG-03` SQLite `PRAGMA foreign_keys=ON`, `BUG-04` invalid route ID handling in `ProjectDetailsPage` and `ExecutionDetailsPage`) and aligned documentation.
  - Created `backend/test_day20_qa.py` (8 E2E, security, DB cascade, and local performance tests) and `docs/FINAL_QA_REPORT.md`.
  - Full 16-suite backend regression pipeline passing (**254 / 254 tests**; 3 live Docker kernel tests remain **BLOCKED** due to no Docker Engine on host) and `tsc --noEmit` + `vite build` passing cleanly.

- [x] **Day 21: Finalization, Documentation, Demonstration & Presentation Preparation**
  - Finalized root `README.md` with all 20 required academic, setup, security, testing, and limitation sections.
  - Authored complete documentation suite under `docs/`: `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `SECURITY_AND_SANDBOXING.md`, `TESTING_AND_QUALITY_ASSURANCE.md`, `USER_GUIDE.md`, `DEVELOPER_GUIDE.md`, `ICT_EXPO_DEMO_SCRIPT.md`, `ICT_EXPO_PRESENTATION.md`, `SUPERVISOR_QA.md`, `DEMO_TROUBLESHOOTING.md`, and `FINAL_PROJECT_READINESS.md`.
  - Created safe `demo-calculator/` sample projects (`scenario-a-passing` and `scenario-b-failing` + packaged `.zip` archives) validated statically against TestPilot's upload/AST rules.
  - Verified final regression pipeline (`254/254` backend tests + clean frontend build) and declared final verdict: **READY WITH KNOWN LIMITATIONS**.
  - **Live Docker Verification Update (Docker Desktop 29.10.1 / WSL2):**
    - Fixed Windows `desktop-linux` named pipe fallback & reconnect in `backend/app/services/docker_manager.py`, `.env` loading in `backend/app/core/config.py`, and live `/api/health` badge in `frontend/src/components/layout/TopNavbar.tsx`.
    - Added `backend/test_live_docker.py` (8/8 live Docker sandbox & Pytest tests) and `backend/test_live_e2e.py` (6/6 live API + Docker + PDF + 10s timeout tests), plus `start-testpilot.ps1`.
    - Verified all 18 backend suites (**268 / 268 tests passing**, including **14 live non-mocked Docker tests**) and `tsc --noEmit` + `vite build`.
    - User completed manual end-to-end browser testing with no errors found, and documentation (`README.md`, `REQUIREMENTS.md`, and `docs/`) was aligned with the verified live Docker and UI status.
    - Re-verified on current machine: rebuilt broken `backend\.venv` with Python `3.11.9`, started Docker Desktop `29.10.2`, built `testpilot-runner:latest`, re-ran all 18 backend suites (**18/18 passed**, including `test_live_docker.py` 8/8 & `test_live_e2e.py` 6/6) + `tsc --noEmit` + `vite build`, and ran live Chrome DevTools check (`104/104` HTTP `200`/`201`, `0` console errors/warnings; MCP `.zip` upload denied by workspace-root policy).
