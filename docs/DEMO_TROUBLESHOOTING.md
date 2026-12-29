# TestPilot – Demonstration Troubleshooting Guide

## 1. Standard Startup & Shutdown Sequence

### Startup
1. **Terminal 1 (Backend):**
   ```powershell
   $env:PYTHONPATH = "backend"
   & "backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Terminal 2 (Frontend):**
   ```powershell
   cd frontend
   npm run dev -- --host 127.0.0.1 --port 5173
   ```
3. **Verify:** Open `http://127.0.0.1:8000/api/health` and `http://localhost:5173`.

### Shutdown
Press `Ctrl + C` in both terminals. SQLite automatically flushes committed transactions.

---

## 2. Verifying Docker & Backing Up the Database
- **Check Docker CLI & Daemon:** `docker --version; docker info`
- **Check Backend Docker Health:** Open `http://127.0.0.1:8000/api/docker/health`
- **Back Up SQLite Database Safely (NEVER delete `testpilot.db`):**
  ```powershell
  Copy-Item testpilot.db "testpilot_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').db"
  ```
- **Inspect Logs:** Watch the Uvicorn terminal for HTTP status codes and `testpilot.*` logger warnings, and browser DevTools (`F12` -> Console / Network) for frontend errors.

---

## 3. Common Problems & Solutions

| Problem | Cause | Solution |
|---|---|---|
| **Backend does not start (`ModuleNotFoundError: app`)** | `PYTHONPATH` not set to `backend` | Run `$env:PYTHONPATH = "backend"` before starting `uvicorn.exe` from the repo root. |
| **Frontend does not start** | Missing `node_modules` or wrong directory | `cd frontend; npm install; npm run dev -- --host 127.0.0.1 --port 5173`. |
| **Port already in use (`8000` or `5173`)** | Previous server still running | Find PID with `netstat -ano | Select-String ":8000"` and stop it (`Stop-Process -Id <PID>`). |
| **Database error / locked** | Concurrent write or invalid `DATABASE_URL` | Verify `DATABASE_URL` points to `sqlite:///./testpilot.db` and no external DB browser holds an exclusive lock. |
| **Docker Desktop is not running** | Docker daemon offline or not started | Start Docker Desktop (and confirm `testpilot-runner:latest` exists); if unavailable on another demo machine, use recorded/mocked fallback (`test_day20_qa.py`) and state this clearly. |
| **Docker runner image is missing (`image_missing`)** | `testpilot-runner:latest` not built | Run `docker build -t testpilot-runner:latest docker/runner` from repo root. |
| **Login failure (`401 Unauthorized`)** | Wrong password or expired 60-min JWT | Verify credentials or register a fresh demo account; re-login to refresh JWT. |
| **Upload rejection (`400` / `413`)** | Not a `.zip`, > 10 MB, or Zip Slip/symlink | Ensure file is `.zip` <= 10 MB created normally without symlinks. |
| **Invalid ZIP structure (`400`)** | Missing `src/*.py` or `tests/test_*.py` | Use `demo-calculator/demo-calculator-passing.zip` or match `src/` + `tests/test_*.py`. |
| **Test execution timeout (`timed_out`)** | Infinite loop or > 10s runtime | Expected sandbox behavior; container was terminated safely after 10s. |
| **PDF download failure** | Missing execution ID or expired token | Refresh login and confirm execution exists under the logged-in user. |
| **API connection error in UI** | Backend stopped or `VITE_API_BASE_URL` mismatch | Confirm Uvicorn is running on `127.0.0.1:8000` and `frontend/.env` has `VITE_API_BASE_URL=http://localhost:8000`. |
