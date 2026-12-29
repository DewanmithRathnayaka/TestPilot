# TestPilot – Developer Guide

## 1. Project Folder Structure
```text
new Testpilot/
├── backend/
│   ├── app/
│   │   ├── api/         # FastAPI routers (auth, projects, dashboard, docker_routes, routes, deps)
│   │   ├── core/        # config.py, security.py, docker_config.py
│   │   ├── db/          # session.py (SQLAlchemy engine + PRAGMA foreign_keys=ON)
│   │   ├── models/      # user.py, project.py, test_execution.py
│   │   ├── schemas/     # Pydantic request/response schemas
│   │   ├── services/    # upload_service, project_analyzer, docker_manager, execution_service, result_parser, report_service
│   │   └── main.py      # FastAPI app initialization & safe SQLite migrations
│   ├── test_fixtures/   # 12 controlled harmless test fixtures
│   ├── test_*.py        # 18 automated backend test suites (16 unit/API/mocked + 2 live Docker)
│   └── requirements.txt
├── demo-calculator/     # Safe ICT Expo demonstration projects (passing & failing)
├── demo-showcase/       # Student gradebook showcase sample project & ZIP
├── docker/runner/       # Dockerfile for testpilot-runner:latest
├── docs/                # Architecture, DB, API, Security, QA, User, Developer, & Expo docs
├── frontend/
│   ├── src/
│   │   ├── api/         # Axios client & API wrappers
│   │   ├── components/  # common/, layout/, dashboard/, projects/, auth/
│   │   ├── context/     # AuthContext.tsx
│   │   ├── pages/       # 10 React pages
│   │   ├── routes/      # AppRouter.tsx
│   │   └── types/       # TypeScript interfaces
│   └── package.json
├── .env.example
├── .gitignore
├── README.md
└── testpilot.db         # Auto-created SQLite database
```

---

## 2. Backend & Database Setup (Windows PowerShell)
```powershell
cd backend
python -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
cd ..
$env:PYTHONPATH = "backend"
& "backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
```
- SQLite tables are created automatically on startup (`testpilot.db`).
- `PRAGMA foreign_keys=ON` is enabled on every SQLite connection in `backend/app/db/session.py`.

---

## 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
Ensure `frontend/.env` sets `VITE_API_BASE_URL=http://localhost:8000` (matching `frontend/.env.example`).

---

## 4. Docker Runner Configuration
Build the trusted runner image (`python:3.11-slim-bookworm` + `pytest==8.1.1` + `pytest-json-report==1.5.0`, running as non-root `sandboxuser` UID `1000`):
```powershell
docker build -t testpilot-runner:latest docker/runner
```

---

## 5. Running Tests
```powershell
# Backend — 16 unit, integration, API, security & mocked-SDK suites (254 tests; no Docker needed)
$env:PYTHONPATH = "backend"
$suites = @(
  "test_api.py", "test_database.py", "test_auth.py", "test_upload.py",
  "test_analysis.py", "test_docker.py", "test_sandbox_security.py",
  "test_execution.py", "test_result_processing.py", "test_execution_history.py",
  "test_qa_verification.py", "test_api_integration.py", "test_dashboard_analytics.py",
  "test_pdf_reports.py", "test_project_management.py", "test_day20_qa.py"
)
foreach ($s in $suites) { & "backend\.venv\Scripts\python.exe" "backend\$s" }

# Backend — 2 live non-mocked Docker & E2E suites (14 tests; requires Docker Desktop + testpilot-runner:latest)
& "backend\.venv\Scripts\python.exe" "backend\test_live_docker.py"
& "backend\.venv\Scripts\python.exe" "backend\test_live_e2e.py"

# Frontend
cd frontend
npx tsc --noEmit
npm run build
```

---

## 6. Debugging Common Problems
- **`ModuleNotFoundError: No module named 'app'`:** Always run backend commands from the repository root with `$env:PYTHONPATH = "backend"` (or inside `backend/`).
- **CORS Errors in Browser:** Check `CORS_ORIGINS` in `backend/app/core/config.py` includes your frontend origin (`localhost:5173` / `127.0.0.1:5173`).
- **`infrastructure_error` on Run Tests:** Verify Docker Desktop is running and `testpilot-runner:latest` exists via `GET /api/docker/health`.
- **`401 Unauthorized` after Idle Time:** JWTs expire after `60` minutes (`ACCESS_TOKEN_EXPIRE_MINUTES`); log in again to refresh your token.
