# TestPilot – Web-Based Automated Software Testing and Reporting Platform

[![Project Status: Day 21 Finalized](https://img.shields.io/badge/Status-Day%2021%20Finalized-brightgreen.svg)](#)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.12-blue.svg)](#)
[![Frontend](https://img.shields.io/badge/Frontend-React%2018%20%7C%20TypeScript%20%7C%20Vite-blue.svg)](#)
[![Database](https://img.shields.io/badge/Database-SQLite%20%7C%20SQLAlchemy%202.1-blue.svg)](#)
[![Security](https://img.shields.io/badge/Sandbox-Docker%20Hardened%20Runner-orange.svg)](#)

---

## 1. Project Title & Description
**TestPilot** is a web-based automated software testing and reporting platform developed as a BICT undergraduate project. It allows students and evaluators to register accounts, manage software projects, upload Python `.zip` archives, statically validate project structure and syntax, execute **Pytest** suites inside isolated **Docker** containers, analyze historical pass/fail trends, and download **PDF** execution reports.

---

## 2. Problem Statement
In university programming courses and student software evaluations, grading and testing student submissions manually is slow, error-prone, and unsafe:
- Instructors often unzip and run unfamiliar student code directly on their own laptops, risking host filesystem damage or hanging processes.
- Students submit projects with broken folder layouts or syntax errors and receive little structured feedback.
- Manual test execution provides no centralized execution history, trend analytics, or standardized PDF summary reports.

---

## 3. Project Objectives
1. Provide a clean, beginner-friendly web dashboard for managing Python projects and test runs.
2. Enforce strict multi-tenant authentication and authorization so users can access only their own projects, executions, and reports.
3. Validate uploaded `.zip` archives safely against Zip Slip, ZIP bombs, and symbolic links before extraction.
4. Inspect Python source and test files statically using Python's `ast` module without executing any uploaded code.
5. Confine dynamic Pytest execution to hardened, ephemeral Docker containers with no network access and strict CPU/memory/PID/timeout limits.
6. Persist execution history in SQLite and generate downloadable PDF reports using ReportLab.

---

## 4. Main Features
- **JWT Authentication & Ownership:** Registration (`Argon2id` password hashing), OAuth2 login (`HS256` JWT), and strict per-user authorization (`403 Forbidden` on cross-user access).
- **Project Management:** Create, edit, search, filter (language/status), sort, archive (preserving execution history), and delete projects (removing both DB records and disk artifacts).
- **Secure ZIP Upload & Extraction:** 10 MB upload limit, `PK` magic-byte check, Zip Slip traversal prevention, symlink rejection, ZIP bomb limits (header + actual decompressed byte counting), and standard Python layout validation.
- **Static AST Analysis:** Scans `src/` and `tests/` via `ast.parse()`, reports syntax errors with line/column numbers, counts Pytest candidates, and inspects `requirements.txt` without running `pip`.
- **Sandboxed Pytest Execution Engine:** Runs fixed `pytest` JSON reporting inside `testpilot-runner:latest` mounted read-only, with guaranteed container and temporary workspace cleanup.
- **Structured Results & Execution History:** Separates run status (`running`, `completed`, `failed`, `timed_out`, `infrastructure_error`) from per-test outcomes (`passed`, `failed`, `skipped`, `error`) with paginated history.
- **Dashboard Analytics:** Real SQLite aggregations for KPI cards, success rate, execution trend line chart, test outcome donut chart, and project activity (`7d`, `30d`, `all`).
- **PDF Report Export:** In-memory ReportLab PDF generation containing project metadata, executive summary, outcome chart, test case table, and failure tracebacks.

---

## 5. Technology Stack
| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript 5.6, Vite 6, Tailwind CSS 4, React Router 7, Axios, Recharts, Lucide Icons |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy 2.1, `pwdlib[argon2]`, `pyjwt`, ReportLab 4.5, Docker SDK (`docker`) |
| **Database** | SQLite (`testpilot.db`) with `PRAGMA foreign_keys=ON` |
| **Execution Sandbox** | Docker Engine + custom `python:3.11-slim-bookworm` runner (`pytest==8.1.1`, `pytest-json-report==1.5.0`) |

---

## 6. System Architecture Overview
TestPilot uses a three-tier client-server architecture:
1. **Presentation Tier (React + Vite):** Communicates with FastAPI over REST/JSON with Bearer JWT authentication.
2. **Application & Orchestration Tier (FastAPI):** Handles auth, ZIP validation, AST analysis, SQLite persistence, ReportLab PDF generation, and Docker orchestration.
3. **Sandbox Execution Tier (Docker + Pytest):** Disposable Linux container running as non-root `UID 1000` with `--network none`, read-only root/workspace, resource limits, and a 10-second watchdog timeout.

See [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) for detailed diagrams and component explanations.

---

## 7. Supported Project Language and Layout
TestPilot currently supports **Python** projects using **Pytest** with the following layout (either at the ZIP root or inside a single top-level wrapper folder):
```text
project_name/
├── src/
│   └── calculator.py        # At least one .py source file
├── tests/
│   └── test_calculator.py   # At least one test_*.py or *_test.py file
├── requirements.txt         # Optional (inspected statically; not installed at runtime)
└── README.md                # Optional
```

---

## 8. Security Approach
TestPilot treats all uploaded student code as **untrusted**:
- Uploaded code is **never** executed directly on the host machine.
- `requirements.txt` is **never** installed dynamically via `pip`.
- Static analysis uses `ast.parse()` in memory without importing modules.
- Docker containers enforce `network_mode="none"`, `mem_limit="128m"`, `memswap_limit="128m"`, `cpu_quota=50000`, `pids_limit=64`, `user="1000:1000"`, `read_only=True`, `cap_drop=["ALL"]`, `security_opt=["no-new-privileges"]`, `/tmp` `noexec,nosuid`, and a `10s` timeout.

See [SECURITY_AND_SANDBOXING.md](docs/SECURITY_AND_SANDBOXING.md) for verified live Docker and backend security controls.

---

## 9. Prerequisites
- **Python 3.12+**
- **Node.js 18+** and **npm**
- **Docker Desktop / Docker Engine** (required only for live container test execution; all other features work without Docker)

---

## 10. Installation Instructions (Windows PowerShell)

### Backend Setup
```powershell
cd backend
python -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
cd ..
```

### Frontend Setup
```powershell
cd frontend
npm install
cd ..
```

---

## 11. Environment Configuration
Template files are provided at `.env.example`, `backend/.env.example`, and `frontend/.env.example`.

Key environment variables:
- `DATABASE_URL` (default: `sqlite:///./testpilot.db`)
- `JWT_SECRET_KEY` (override in production; defaults to a local development key in `backend/app/core/config.py`)
- `ACCESS_TOKEN_EXPIRE_MINUTES` (default: `60`)
- `DOCKER_RUNNER_IMAGE` (default: `testpilot-runner:latest`)
- `DOCKER_EXECUTION_TIMEOUT` (default: `10` seconds)
- `DOCKER_MEMORY_LIMIT` (default: `128m`)
- `DOCKER_CPU_QUOTA` (default: `50000`)
- `DOCKER_PIDS_LIMIT` (default: `64`)
- `VITE_API_BASE_URL` (default: `http://localhost:8000` in `frontend/.env`)

---

## 12. Database Setup
SQLite (`testpilot.db` in the project root) is initialized automatically when FastAPI starts (`Base.metadata.create_all(bind=engine)` and `apply_migrations()` in `backend/app/main.py`). No manual migration script is required, and existing records are preserved across restarts.

---

## 13. Backend Startup Instructions (Windows PowerShell)
Run from the repository root:
```powershell
$env:PYTHONPATH = "backend"
& "backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
```
API docs will be available at `http://127.0.0.1:8000/docs`.

---

## 14. Frontend Startup Instructions (Windows PowerShell)
Run in a second terminal:
```powershell
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```
Open `http://127.0.0.1:5173` (or `http://localhost:5173`) in your browser.

---

## 15. Docker Runner Setup
On a machine with Docker Desktop / Docker Engine running, build the trusted runner image from the repository root:
```powershell
docker build -t testpilot-runner:latest docker/runner
```
You can verify availability via `GET /api/docker/health`.

---

## 16. How to Use TestPilot
1. Register a new account at `/register` and log in at `/login`.
2. Navigate to **My Projects** (`/projects`) and upload a `.zip` file following the `src/` + `tests/` layout (e.g., the sample projects in `demo-calculator/`).
3. Click **Analyze AST** to verify structure, syntax, and discovered test functions.
4. Click **Run Tests** to execute Pytest inside the Docker sandbox.
5. Open **Execution Details** to inspect pass/fail counts and failure tracebacks, or click **Download PDF** to export a report.
6. Check **Dashboard** (`/`) for analytics charts and **Test Executions** (`/executions`) for searchable history.

---

## 17. How to Run the Automated Tests

### Backend Automated Test Suites (18 suites, 268 tests)
Run from the repository root in Windows PowerShell:
```powershell
$env:PYTHONPATH = "backend"
# 16 unit, integration, API, security & mocked-SDK suites (254 tests — no Docker required)
$suites = @(
  "test_api.py", "test_database.py", "test_auth.py", "test_upload.py",
  "test_analysis.py", "test_docker.py", "test_sandbox_security.py",
  "test_execution.py", "test_result_processing.py", "test_execution_history.py",
  "test_qa_verification.py", "test_api_integration.py", "test_dashboard_analytics.py",
  "test_pdf_reports.py", "test_project_management.py", "test_day20_qa.py"
)
foreach ($s in $suites) {
  & "backend\.venv\Scripts\python.exe" "backend\$s"
}

# 2 live non-mocked Docker & E2E suites (14 tests — requires Docker Desktop + testpilot-runner:latest)
& "backend\.venv\Scripts\python.exe" "backend\test_live_docker.py"
& "backend\.venv\Scripts\python.exe" "backend\test_live_e2e.py"
```

### Frontend Typecheck & Production Build
```powershell
cd frontend
npx tsc --noEmit
npm run build
```

---

## 18. Known Limitations
- **Docker Engine Required for Live Execution:** Live Docker execution has been verified on Docker Desktop `29.10.1` (`desktop-linux` WSL2 backend) with `testpilot-runner:latest` (`268/268` backend tests passing, including `14` live non-mocked Docker tests). On machines without Docker Desktop running, test execution safely returns `infrastructure_error` instead of running code on the host.
- **No Dedicated OOM / Fork-Bomb Stress Probes:** Memory (`128m`) and PID (`64`) ceilings are verified via live container `HostConfig` inspection rather than active OOM (`exit_code=137`) or fork-bomb stress tests.
- **Python Only:** Currently supports Python projects with Pytest (`test_*.py` / `*_test.py`).
- **No Runtime `pip install`:** Third-party packages in student `requirements.txt` are not installed inside the sandbox; only Python 3.11 standard library, `pytest==8.1.1`, and `pytest-json-report==1.5.0` are pre-installed.
- **Synchronous Test Trigger:** `POST /api/projects/{id}/run-tests` waits for the 10s-capped run to complete rather than using an external background job queue.

---

## 19. Future Enhancements
- Background task queue (Celery/RQ) for concurrent multi-student submissions.
- Pre-cached offline wheelhouse or isolated build stage for approved third-party dependencies.
- Multi-language runners (Java/JUnit, JavaScript/Jest, C++/GoogleTest).
- Strong kernel isolation options such as gVisor (`runsc`) or Kata Containers for production hosting.

---

## 20. Academic Project Disclaimer
TestPilot is an **undergraduate academic prototype** built for learning software engineering, REST API design, containerization, and application security. It is **not** a production-grade multi-tenant cloud code execution service and should not be exposed to the public internet without additional hardening (dedicated VM/gVisor isolation, external secret management, HTTPS/TLS, and rate limiting).
