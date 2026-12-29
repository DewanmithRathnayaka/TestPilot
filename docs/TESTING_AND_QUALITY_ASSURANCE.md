# TestPilot – Testing and Quality Assurance

This document summarizes the testing methodology and current verified results for TestPilot (updated with live Docker Desktop verification and manual browser testing sign-off). See [FINAL_QA_REPORT.md](FINAL_QA_REPORT.md) for the complete defect log and readiness checklist.

---

## 1. Testing Methodology Applied

| Testing Type | Purpose in TestPilot | Example Suite(s) |
|---|---|---|
| **Unit Testing** | Verify isolated functions (ZIP guards, AST parser, Pytest JSON parser, security config validators) | `test_upload.py`, `test_analysis.py`, `test_result_processing.py` |
| **Integration Testing** | Verify FastAPI routes + SQLAlchemy + SQLite working together via `TestClient` | `test_database.py`, `test_api_integration.py`, `test_execution_history.py`, `test_dashboard_analytics.py` |
| **API Testing** | Verify HTTP methods, status codes (`200`, `201`, `400`, `401`, `403`, `404`, `413`, `422`), schemas, pagination, and PDF headers | `test_api.py`, `test_pdf_reports.py`, `test_project_management.py` |
| **Frontend Testing** | Verify TypeScript types (`tsc --noEmit`), production bundle (`vite build`), table overflow wrappers, and zero `console.log` statements | `frontend/` build + static audit |
| **Docker Integration Testing** | Verify `DockerManager` lifecycle, security flags, timeouts, and cleanup (mocked error branches + live non-mocked container runs) | `test_docker.py`, `test_qa_verification.py`, `test_live_docker.py` |
| **End-to-End (E2E) Testing** | Verify full user workflows (Register -> Login -> Upload -> Analyze -> Run -> History -> PDF -> Dashboard) both via mocked runner and live Docker | `test_day20_qa.py`, `test_live_e2e.py` |
| **Security Testing** | Verify Argon2id, expired/missing JWT, cross-user `403` isolation, Zip Slip, ZIP bomb, symlink rejection, and volume mount guards | `test_auth.py`, `test_upload.py`, `test_sandbox_security.py`, `test_day20_qa.py` |

---

## 2. Current Verified Test Results

- **Backend Automated Tests Executed:** **268** across 18 standalone suites (`254` unit/integration/API/security/mocked-SDK tests + `14` **live non-mocked Docker** tests)
- **Passed:** **268** (`0` failed, `0` skipped)
- **Live Docker Environment:** Docker Desktop `29.10.1` (`desktop-linux` WSL2 backend) with `testpilot-runner:latest`
- **Live Docker Verification Scope:** Actively verified `UID 1000`, `network_mode="none"` (`NET=BLOCKED:OSError`), `read_only=True` root, `noexec /tmp`, `demo-calculator` pass (`5/5`) & fail (`4/5`) + PDF export, `10s` timeout watchdog, and zero lingering containers. Memory (`128m`) and PID (`64`) ceilings were verified via live container `HostConfig` inspection rather than active OOM/fork-bomb stress-kill tests.
- **Frontend Build:** `npx tsc --noEmit` (`0` errors) and `npm run build` (`vite build`) clean.
- **Browser Testing:** Manual end-to-end browser walkthrough passed with no errors found. Automated Chrome DevTools check also passed (`104/104` HTTP `200`/`201`, `0` console errors/warnings) across Login, Register, Dashboard (`7d`/`30d`/`all` + live health badge), Projects CRUD (Create/Details/Edit/Archive/Delete), Executions, Reports (empty state), and Settings. *(MCP `upload_file` for `.zip` archives / live PDF click was blocked by workspace-root policy; live ZIP→Docker→PDF is verified in `test_live_e2e.py`.)*

> Mocked Docker SDK tests are always counted and labeled separately from live container verification.
