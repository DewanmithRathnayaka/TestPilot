# TestPilot – System Architecture

## 1. High-Level Overview
TestPilot is built on a decoupled **three-tier client-server architecture**:
1. **Presentation Tier (React + Vite + TypeScript):** Single-page web application styled with Tailwind CSS, communicating with FastAPI via Axios and Bearer JWT tokens.
2. **Application & Orchestration Tier (FastAPI + Python):** Modular REST routers (`auth`, `projects`, `dashboard`, `docker`, `routes`), security dependencies (`get_current_user`), business services (`upload_service`, `project_analyzer`, `docker_manager`, `execution_service`, `result_parser`, `report_service`), and SQLAlchemy ORM.
3. **Execution Sandbox Tier (Docker + Pytest):** Ephemeral Linux containers (`testpilot-runner:latest`) with zero network access, read-only mounts, non-root execution, and resource limits.

```mermaid
flowchart LR
    User["User Browser (React + Vite)"] -->|REST / JSON / Bearer JWT| API["FastAPI Backend"]
    API -->|SQLAlchemy ORM| DB[("SQLite testpilot.db")]
    API -->|Zip Slip & Bomb Guard| Uploads[("uploads/projects/")]
    API -->|ast.parse In-Memory| AST["Static Project Analyzer"]
    API -->|Docker SDK| Docker["Docker Sandbox Container (UID 1000, --network none)"]
    Uploads -.->|Read-Only :ro Mount| Docker
    Docker -->|JSON Report via stdout| Parser["Result Parser"]
    Parser --> DB
    DB --> PDF["ReportLab PDF Generator"]
    PDF -->|application/pdf| User
```

---

## 2. Layer-by-Layer Breakdown

### Frontend Architecture (`frontend/src/`)
- **Routing & Auth Guard:** `AppRouter.tsx` wraps authenticated pages inside `ProtectedRoute.tsx` and `AppLayout.tsx` (`Sidebar` + `TopNavbar`). `AuthContext.tsx` manages JWT persistence in `localStorage` (`testpilot_token`) and listens for `401` logout events from `client.ts`.
- **API Layer (`frontend/src/api/`):** `client.ts` (Axios instance + error translator), `authApi.ts`, `projectApi.ts`, `executionApi.ts`, and `reportApi.ts` (`responseType: 'blob'` for PDFs).
- **Pages & Visualizations (`frontend/src/pages/`, `components/dashboard/`):** Dashboard analytics with Recharts (`ExecutionTrendChart`, `TestDistributionChart`), project management (`ProjectsPage`, `ProjectDetailsPage`, `EditProjectModal`), execution history & tracebacks (`ExecutionsPage`, `ExecutionDetailsPage`), PDF center (`ReportsPage`), and `SettingsPage`.

### Backend Architecture (`backend/app/`)
- **Entrypoint (`main.py`):** Creates missing tables (`Base.metadata.create_all`), runs safe SQLite schema migrations (`apply_migrations()`), configures CORS, and mounts all routers under `/api`.
- **Database Layer (`db/session.py`):** Configures SQLAlchemy engine, `SessionLocal`, `get_db()` generator, and `PRAGMA foreign_keys=ON` for SQLite connections.

### Upload Processing (`services/upload_service.py`)
1. Streams uploaded `.zip` in 64 KB chunks up to `10 MB`.
2. Checks `PK` magic bytes and `.zip` extension.
3. Rejects Zip Slip traversal (`..`, absolute/drive paths, `is_relative_to()`), symlinks (`0o120000`), entry counts `> 500`, compression ratios `> 100:1`, and actual decompressed sizes `> 10 MB` per file or `> 50 MB` total.
4. Extracts to `uploads/projects/user_{id}/{uuid}/` and validates `src/*.py` + `tests/test_*.py`.

### Static Project Analysis (`services/project_analyzer.py`)
- Walks extracted files safely (`followlinks=False`), unwraps single top-level wrapper folders, and parses Python files with `ast.parse()` **in memory without importing or executing code**.
- Reports syntax errors (file, line, column, message), counts Pytest functions/classes/methods, and parses `requirements.txt` statically.

### Docker Execution Workflow (`services/docker_manager.py`, `services/execution_service.py`)
1. Checks Docker daemon ping and `testpilot-runner:latest` image presence.
2. Copies project files (excluding `__pycache__`, dotfiles, symlinks) to a temporary workspace.
3. Creates a restricted container mounting the workspace **read-only (`ro`)** at `/workspace`.
4. Runs `pytest` with `--json-report --json-report-file=/tmp/report.json` and prints the JSON between `---TESTPILOT_REPORT_BEGIN---` and `---TESTPILOT_REPORT_END---` sentinels.
5. Enforces a `10s` watchdog timeout and always removes the container + temp workspace in a `finally` block.

### Result Processing (`services/result_parser.py`)
- Extracts sentinel JSON (with regex stdout fallback), validates report size (`<= 2 MB`), recomputes totals from individual test cases, truncates messages (`500` chars) and tracebacks (`4000` chars), and classifies runs into `completed`, `failed`, `timed_out`, or `infrastructure_error`.

### PDF Report Generation (`services/report_service.py`)
- Uses **ReportLab** (`SimpleDocTemplate` + `BytesIO`) to build an in-memory PDF with project/execution metadata, KPI summary table, outcome bar chart, repeating-header test case table, and failure tracebacks.
