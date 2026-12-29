# TestPilot – Final Quality Assurance & Security Verification Report

**Date:** December 7, 2026  
**Environment:** Windows 10, Python 3.12, Node.js, Docker Desktop `29.10.1` (`desktop-linux` / WSL2 Linux kernel), `testpilot-runner:latest` (`python:3.11-slim-bookworm`)

---

## A. Testing Summary

| Metric | Count | Notes |
|---|---|---|
| **Total Backend Automated Tests Executed** | **268** | Across 18 standalone suites (`254` unit/API/mocked + `14` **live Docker** tests) |
| **Passed Tests (Live Docker & Live E2E – NO MOCKS)** | **14** | `test_live_docker.py` (8/8) + `test_live_e2e.py` (6/6) + real `HostConfig` inspection |
| **Passed Tests (Unit, Integration, API, Security, Mocked SDK)** | **254** | Across 16 suites (`test_api.py` through `test_day20_qa.py`) |
| **Failed Tests** | **0** | 0 failures after all fixes |
| **Skipped Tests** | **0** | No tests were skipped or disabled |
| **Manual Browser Testing** | **PASS (User Verified)** | End-to-end UI testing completed manually in browser with no errors found |
| **Automated Browser Testing** | **PASS (Partial)** | Chrome DevTools verified Login, Register, Dashboard, Project CRUD, Executions, Reports (empty state), and Settings (`104/104` HTTP `200`/`201`, `0` console errors/warnings); `.zip` upload & live PDF click blocked by MCP workspace-root policy |
| **Frontend Typecheck & Production Build** | **PASS** | `npx tsc --noEmit` (0 errors) + `vite build` clean; live `127.0.0.1:5173` & `127.0.0.1:8000` probed `HTTP 200` |

> **Strict Evidence Distinction:**  
> - **14 Live Docker Tests** (`test_live_docker.py` + `test_live_e2e.py`) executed real containers from `testpilot-runner:latest` against Docker Engine `29.10.1` with zero mocks.  
> - **Mocked SDK Tests** (`test_docker.py`, `test_sandbox_security.py`, `test_execution.py`, `test_day20_qa.py`) verify error-handling branches and orchestration logic separately.

---

## B. Testing Breakdown

| Category | Suites / Checks | Tests | Result |
|---|---|---|---|
| **Live Docker Security & Pytest (NO MOCKS)** | `test_live_docker.py` + `HostConfig` inspect | 8 | ✅ 8/8 Passed (Live) |
| **Live End-to-End API + Docker + PDF (NO MOCKS)** | `test_live_e2e.py` (`demo-calculator` pass/fail + 10s timeout) | 6 | ✅ 6/6 Passed (Live) |
| **Core REST & Health APIs** | `test_api.py` | 8 | ✅ 8/8 Passed |
| **Database & ORM CRUD** | `test_database.py` | 10 | ✅ 10/10 Passed |
| **Authentication & Multi-Tenant AuthZ** | `test_auth.py` | 19 | ✅ 19/19 Passed |
| **ZIP Upload, Zip Slip & Zip Bomb** | `test_upload.py` | 17 | ✅ 17/17 Passed |
| **AST Static Analysis Engine** | `test_analysis.py` | 29 | ✅ 29/29 Passed |
| **Docker Manager (Mocked SDK Error Branches)** | `test_docker.py` | 22 | ✅ 22/22 Passed |
| **Sandbox Security Config & Mount Guards** | `test_sandbox_security.py` | 20 | ✅ 20/20 Passed |
| **Pytest Execution Service (Mocked)** | `test_execution.py` | 18 | ✅ 18/18 Passed |
| **Result Processing & Parser** | `test_result_processing.py` | 20 | ✅ 20/20 Passed |
| **Execution History & Pagination** | `test_execution_history.py` | 20 | ✅ 20/20 Passed |
| **Controlled Fixtures & Reliability** | `test_qa_verification.py` | 15 | ✅ 15/15 Passed |
| **API Integration (Real HTTP/SQLite)** | `test_api_integration.py` | 14 | ✅ 14/14 Passed |
| **Dashboard Analytics & Charts API** | `test_dashboard_analytics.py` | 10 | ✅ 10/10 Passed |
| **PDF Report Generation & Download** | `test_pdf_reports.py` | 12 | ✅ 12/12 Passed |
| **Project Management, Search & Archive** | `test_project_management.py` | 12 | ✅ 12/12 Passed |
| **Day 20 E2E, Security, DB & Perf** | `test_day20_qa.py` | 8 | ✅ 8/8 Passed |
| **Frontend Build & Live HTTP Probe** | `tsc --noEmit`, `vite build`, live `8000`/`5173` probes | — | ✅ Verified |
| **Manual Browser Walkthrough** | User manual UI testing | — | ✅ Verified (no errors found) |
| **Automated Chrome DevTools Check** | `browser` subagent | — | ✅ Verified (`104/104` `200`/`201`, `0` errors; `.zip` upload blocked by MCP policy) |

---

## C. Security Verification (Updated with Live Docker Results)

### Verified Controls (Live Docker Container + Backend)
1. **Non-Root Container Execution:** Live container verified `UID=1000` (`sandboxuser`) and `Config.User == "1000:1000"`.
2. **Network Isolation:** Live `socket.connect(('1.1.1.1', 80))` failed inside container (`NET=BLOCKED:OSError`) and `HostConfig.NetworkMode == "none"`.
3. **Memory & Swap Limit:** Live `HostConfig.Memory == 134217728` (128 MB) and `HostConfig.MemorySwap == 134217728`.
4. **CPU & PID Limits:** Live `HostConfig.CpuQuota == 50000`, `CpuPeriod == 100000`, and `PidsLimit == 64`.
5. **Read-Only Root & Non-Executable `/tmp`:** Live container failed writing `/root_write_test` (`RO=True`) and failed executing `/tmp/t.sh` (`NOEXEC=True`, `PermissionError`).
6. **Capabilities & Privileges:** Live `HostConfig.CapDrop == ["ALL"]`, `SecurityOpt == ["no-new-privileges"]`, `Privileged == False`.
7. **Live Watchdog Timeout & Cleanup:** Live `time.sleep(25)` project terminated at `11.44s` (`timed_out=True`) with zero lingering containers afterward.
8. **Auth, Ownership, Upload & AST:** Argon2id, HS256 JWT, `403` cross-user isolation, Zip Slip/Bomb/symlink defenses, bounded extraction, and in-memory `ast.parse()` all verified.

### Remaining Limitations & Risks
- **Shared Linux Kernel:** Docker containers share the WSL2 Linux kernel; production multi-tenant hosting should add gVisor (`runsc`), Kata Containers, or isolated VMs.
- **Dev JWT Fallback:** `backend/app/core/config.py` includes a fallback dev `JWT_SECRET_KEY` (with a startup warning); non-local deployments must set `JWT_SECRET_KEY` in `.env`.
- **No Dynamic `pip install`:** Student `requirements.txt` packages are not installed at runtime (by security design).
- **No Dedicated OOM / Fork-Bomb Stress Probes:** Memory (`128m`) and PID (`64`) limits were verified via live container `HostConfig` inspection rather than active stress-kill runs.
- **Automated Chrome ZIP Upload Not Run:** Manual browser walkthrough passed with no errors, and automated Chrome DevTools verified `104/104` requests (`0` console errors/warnings) across auth, Dashboard, Project CRUD, Executions, Reports (empty state), and Settings; MCP `upload_file` was denied by workspace-root policy (live ZIP→Docker→PDF verified via `test_live_e2e.py`).

---

## D. Bug Report & Fixes Implemented (Days 20–21+)

| Bug ID | Severity | Description & Root Cause | Fix Implemented | Regression Test |
|---|---|---|---|---|
| **BUG-01** | **High** | `DELETE /api/projects/{id}` left extracted files on disk. | Safely `shutil.rmtree` `storage_path` inside `BASE_UPLOAD_DIR` in `backend/app/api/projects.py`. | `test_day20_qa.py` `[06/08]` |
| **BUG-02** | **Medium** | `inspect_and_extract_zip` trusted ZIP header `file_size` during extraction. | Added bounded 64 KB chunk copy enforcing actual decompressed limits (`10 MB`/file, `50 MB` total). | `test_upload.py` (17/17) |
| **BUG-03** | **Medium** | SQLite engine did not enable `PRAGMA foreign_keys=ON`. | Added SQLAlchemy `connect` event listener in `backend/app/db/session.py`. | `test_day20_qa.py` `[07/08]` |
| **BUG-04** | **Low** | Invalid non-numeric route IDs caused spinner hang / `/NaN` calls. | Added `Number.isInteger(id) && id > 0` check in `ProjectDetailsPage.tsx` and `ExecutionDetailsPage.tsx`. | `tsc --noEmit && vite build` |
| **BUG-05** | **Medium** | On Windows Docker Desktop, `docker.from_env()` missed `npipe:////./pipe/dockerDesktopLinuxEngine` when `DOCKER_HOST` was unset, and cached dead clients. | Added `desktop-linux` named pipe fallback and reconnect check in `backend/app/services/docker_manager.py`. | `test_live_docker.py` (8/8) & `test_live_e2e.py` (6/6) |
| **BUG-06** | **Low** | `backend/app/core/config.py` did not read `.env` files. | Added `_load_dotenv_if_present()` and dev JWT fallback warning in `config.py`. | `test_docker.py` + startup |
| **BUG-07** | **Low** | `TopNavbar.tsx` showed a hardcoded `"Connected to FastAPI"` badge. | Wired live `GET /api/health` check in `TopNavbar.tsx`. | `tsc --noEmit && vite build` |

---

## E. Final Readiness Assessment
**Verdict: READY WITH KNOWN LIMITATIONS**  
All 18 backend test suites (**268 / 268 tests**), including **14 live non-mocked Docker & E2E tests** against `testpilot-runner:latest` on Docker Engine (`29.10.2`), passed with 0 failures and 0 skipped tests. Manual end-to-end browser testing passed with no errors, and automated Chrome DevTools verification passed (`104/104` HTTP `200`/`201`, `0` console errors/warnings; only MCP `.zip` file upload was denied by workspace-root policy).
