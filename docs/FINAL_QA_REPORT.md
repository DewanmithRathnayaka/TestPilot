# TestPilot – Final Quality Assurance & Security Verification Report (Day 20)

**Date:** December 4, 2026  
**Scope:** Full-stack QA, regression testing, bug fixing, security verification, database integrity, performance checks, and documentation alignment across Days 1–20.

---

## A. Testing Summary

| Metric | Count | Notes |
|---|---|---|
| **Total Backend Automated Tests Executed** | **254** | Across 16 standalone suites (`test_api.py` through `test_day20_qa.py`) |
| **Passed Tests (Backend)** | **254** | 100% pass rate on all executed automated tests |
| **Failed Tests** | **0** | 0 failures after Day 20 bug fixes |
| **Skipped Tests** | **0** | No tests were skipped or disabled |
| **Blocked Tests** | **3** | Live Docker kernel cgroup/network/timeout tests (`QA-10`, `QA-11`, `QA-12`) — Docker Engine is not installed on the host OS |
| **Frontend Typecheck & Production Build** | **PASS** | `npx tsc --noEmit` (0 errors) + `vite build` (2937 modules in 6.16s) |

> **Important Distinction:** Mocked Docker SDK tests (`test_docker.py`, `test_sandbox_security.py`, `test_execution.py`, `test_day20_qa.py`) verify TestPilot's orchestration, configuration validation, volume guards, and cleanup logic. They are **not** reported as proof of live Linux kernel cgroup isolation, which remains **BLOCKED** until tested on a Docker-enabled host.

---

## B. Testing Breakdown

| Category | Suites / Checks | Tests | Result |
|---|---|---|---|
| **Core REST & Health APIs** | `test_api.py` | 8 | ✅ 8/8 Passed |
| **Database & ORM CRUD** | `test_database.py` | 10 | ✅ 10/10 Passed |
| **Authentication & Multi-Tenant AuthZ** | `test_auth.py` | 19 | ✅ 19/19 Passed |
| **ZIP Upload, Zip Slip & Zip Bomb** | `test_upload.py` | 17 | ✅ 17/17 Passed |
| **AST Static Analysis Engine** | `test_analysis.py` | 29 | ✅ 29/29 Passed |
| **Docker Manager (Mocked SDK)** | `test_docker.py` | 22 | ✅ 22/22 Passed |
| **Sandbox Security Config & Guards** | `test_sandbox_security.py` | 20 | ✅ 20/20 Passed |
| **Pytest Execution Service (Mocked)** | `test_execution.py` | 18 | ✅ 18/18 Passed |
| **Result Processing & Parser** | `test_result_processing.py` | 20 | ✅ 20/20 Passed |
| **Execution History & Pagination** | `test_execution_history.py` | 20 | ✅ 20/20 Passed |
| **Controlled Fixtures & Reliability** | `test_qa_verification.py` | 15 | ✅ 15/15 Passed |
| **API Integration (Real HTTP/SQLite)** | `test_api_integration.py` | 14 | ✅ 14/14 Passed |
| **Dashboard Analytics & Charts API** | `test_dashboard_analytics.py` | 10 | ✅ 10/10 Passed |
| **PDF Report Generation & Download** | `test_pdf_reports.py` | 12 | ✅ 12/12 Passed |
| **Project Management, Search & Archive** | `test_project_management.py` | 12 | ✅ 12/12 Passed |
| **Day 20 E2E, Security, DB & Perf** | `test_day20_qa.py` | 8 | ✅ 8/8 Passed |
| **Live Docker Kernel Isolation** | `QA-10`, `QA-11`, `QA-12` (`docs/QA_TEST_MATRIX.md`) | 3 | ⛔ **BLOCKED** (No Docker Engine on host) |
| **Frontend Build & Static Quality** | `tsc --noEmit`, `vite build`, table overflow & `console.log` scan | — | ✅ Verified |

---

## C. Security Verification

### Verified Controls
1. **Password Hashing & JWT:** Argon2id (`pwdlib`) hashing, HS256 JWTs, expired/invalid/missing token rejection (`401`).
2. **Multi-Tenant Authorization:** Ownership checks (`project.user_id == current_user.id`) across project CRUD, archive, upload, analyze, run-tests, execution history, execution details, and PDF downloads (`403 Forbidden` on cross-user access).
3. **Upload Hardening:** 10 MB stream cap, `PK` magic bytes check, Zip Slip `Path.relative_to()` validation, symlink rejection (`0o120000`), compression ratio guard, and **actual decompressed byte counting during extraction** (Day 20 fix `BUG-02`).
4. **Static Analysis Boundary:** Uses `ast.parse()` in memory; never imports or executes uploaded student code.
5. **Docker Sandbox Config & Volume Guards:** `network_mode="none"`, `mem_limit="128m"`, `memswap_limit="128m"`, `cpu_quota=50000`, `pids_limit=64`, `user="1000:1000"`, `read_only=True`, `cap_drop=["ALL"]`, `security_opt=["no-new-privileges"]`, `/tmp` `noexec,nosuid`, and mount rejection for `docker.sock`, `.env`, `testpilot.db`, and writable workspace mounts.
6. **Zero Secret/Path Exposure:** `storage_path` and `hashed_password` are never returned by APIs or rendered in PDFs.

### Unverified / Blocked Controls & Remaining Risks
- **Unverified Live Kernel Enforcement (BLOCKED):** Because Docker Engine is not installed on the Windows host, live runtime enforcement of `network_mode="none"`, `mem_limit="128m"`, `pids_limit=64`, and the 10s container watchdog could not be executed against a real Linux kernel.
- **Development JWT Fallback:** `backend/app/core/config.py` includes a default development `JWT_SECRET_KEY` fallback; production deployments must override `JWT_SECRET_KEY` via environment variables.
- **Third-Party Student Dependencies:** Untrusted `requirements.txt` packages are not installed at runtime (by security design).

---

## D. Bug Report & Fixes Implemented

| Bug ID | Severity | Description & Root Cause | Fix Implemented | Regression Test |
|---|---|---|---|---|
| **BUG-01** | **High** | `DELETE /api/projects/{id}` deleted the DB record but left extracted files on disk at `project.storage_path`. | Updated `delete_project` in `backend/app/api/projects.py` to safely `shutil.rmtree` `storage_path` after verifying `is_relative_to(BASE_UPLOAD_DIR)`. | `test_day20_qa.py` Check `[06/08]` |
| **BUG-02** | **Medium** | `inspect_and_extract_zip` in `backend/app/services/upload_service.py` checked ZIP header `entry.file_size` but copied streams with `shutil.copyfileobj` without counting actual decompressed bytes. | Replaced `shutil.copyfileobj` with a bounded 64 KB chunk loop enforcing `MAX_INDIVIDUAL_FILE_SIZE` (10 MB) and `MAX_UNCOMPRESSED_SIZE` (50 MB) on actual decompressed bytes. | `test_upload.py` (17/17) + `test_day20_qa.py` |
| **BUG-03** | **Medium** | SQLite engine in `backend/app/db/session.py` did not enable `PRAGMA foreign_keys=ON` per connection. | Added `@event.listens_for(engine, "connect")` to execute `PRAGMA foreign_keys=ON` for SQLite connections. | `test_day20_qa.py` Check `[07/08]` |
| **BUG-04** | **Low** | `ProjectDetailsPage.tsx` hung in loading state on non-numeric route IDs (`/projects/abc`), and `ExecutionDetailsPage.tsx` fired `/NaN` API calls. | Added `Number.isInteger(id) && id > 0` validation in both pages to show a clear error state and stop loading immediately. | `npx tsc --noEmit && npm run build` |
| **BUG-05** | **Low** | `README.md` (header badge) and `DEVELOPMENT_PROGRESS.md` (roadmap summary table) had stale status labels from earlier days. | Updated documentation to reflect Day 20 status accurately. | Manual doc inspection |

---

## E. Manual Verification Checklist

1. **Start Backend:** `$env:PYTHONPATH = "backend"; & "backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000`
2. **Start Frontend:** `cd frontend; & "C:\Program Files\nodejs\npm.cmd" run dev -- --host 127.0.0.1 --port 5173`
3. **Auth Flow:** Open `http://localhost:5173/register`, create an account, log in, refresh page (verify session persists), and check Settings -> Logout.
4. **Project & Upload Flow:** On **My Projects**, create or upload a valid ZIP (`src/` + `tests/`), click **Analyze AST**, and inspect discovered files/candidates.
5. **Execution & PDF Flow:** Click **Run Tests** (requires Docker Desktop running for live container execution; otherwise displays clean `infrastructure_error` banner), open **Execution Details**, and click **Download PDF**.
6. **Search, Filter & Archive:** Filter projects by search/language/status, edit a project, archive a project (verify history remains), and permanently delete a test project.
7. **Responsive Check:** Resize browser across `1440px`, `1280px`, `768px`, and `375px` to verify sidebar drawer and horizontal table scrolling.

---

## F. Final Readiness Assessment

| Feature / Subsystem | Status | Justification |
|---|---|---|
| **Authentication & JWT Security** | **VERIFIED** | 19 auth tests + expired JWT & cross-user tests passed. |
| **Project CRUD, Search, Filter & Archive** | **VERIFIED** | 12 project management tests + disk cleanup regression passed. |
| **Secure ZIP Upload & Validation** | **VERIFIED** | 17 upload security tests + bounded extraction fix verified. |
| **Static Python AST Analysis** | **VERIFIED** | 29 AST unit + API integration tests passed. |
| **Result Parser & History Persistence** | **VERIFIED** | 40 parser/history tests + FK cascade check passed. |
| **Dashboard Analytics & Charts** | **VERIFIED** | 10 analytics aggregation tests + frontend build passed. |
| **PDF Report Generation & Download** | **VERIFIED** | 12 PDF structure/content/authz tests + E2E check passed. |
| **React Frontend UI & Responsiveness** | **PARTIALLY VERIFIED** | `tsc --noEmit`, `vite build`, and static code/table checks passed; interactive browser click-through was not run headless in this session. |
| **Docker Sandbox Runtime Isolation** | **PARTIALLY VERIFIED / BLOCKED** | Configuration, volume guards, and mocked lifecycle are **VERIFIED** (42 tests); live Linux kernel cgroup/network/timeout execution is **BLOCKED** due to Docker Engine not being installed on the host. |

**Conclusion:** TestPilot is **ready for its university project demonstration** for all application, database, API, security-config, analytics, and PDF reporting workflows. To demonstrate live container test execution during the final presentation, run the backend on a machine with **Docker Desktop / Docker Engine** installed and build `docker/runner/Dockerfile` (`docker build -t testpilot-runner:latest docker/runner`).
