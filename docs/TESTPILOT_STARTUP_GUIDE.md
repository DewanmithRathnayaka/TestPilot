# TestPilot – Complete Startup & Shutdown Guide
### How to start, test, and shut down TestPilot on Windows

**Project location:**

`C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot`

**Technology stack:**
- Frontend: React + TypeScript + Vite (`http://127.0.0.1:5173`)
- Backend: Python (`3.11.9`) + FastAPI (`http://127.0.0.1:8000`)
- Database: SQLite (`testpilot.db`)
- Test execution: Docker + Pytest (`testpilot-runner:latest`)

---

## Startup Order at a Glance

1. **Before starting:** Open **Docker Desktop** and wait until the engine is running (confirm `testpilot-runner:latest` exists).
2. **Start app:** Run `.\start-testpilot.ps1` (recommended) **or** start Backend and Frontend manually (Parts 2–3).
3. **Use app:** Open `http://127.0.0.1:5173/` in Chrome.
4. **Shut down:** `Ctrl + C` in Frontend → `Ctrl + C` in Backend → close both windows → Quit **Docker Desktop** from the system tray.

---

# PART 1 – Start Docker Desktop

Docker is required because TestPilot uses isolated Docker containers to execute uploaded Python projects.

### Step 1. Open Docker Desktop

1. Press the Windows key.
2. Search for Docker Desktop.
3. Open Docker Desktop.
4. Wait until the Docker Engine has started.

### Step 2. Verify Docker

Open PowerShell and execute:

```powershell
docker info
```

Look for:

```text
Server:
 Server Version: 29.10.2
 Operating System: Docker Desktop
 OSType: linux
```

If you see the Server information, Docker is running.

### Step 3. Verify the TestPilot runner image

Execute:

```powershell
docker images
```

Look for:

```text
testpilot-runner    latest
```

If the image exists, your Docker runner is ready.

### Step 4. Test the runner

Execute:

```powershell
docker run --rm testpilot-runner:latest python --version
```

Expected output (Python 3.11.x):

```text
Python 3.11.x
```

**Important:** You only need to build the Docker image again if its Dockerfile or runner dependencies have changed.

---

# PART 2 – Start the Backend

The backend handles authentication, database operations, project uploads, Docker execution and PDF reports.

> **Shortcut:** Instead of Parts 2 and 3 separately, you can launch both servers at once from the project root:
> ```powershell
> cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot"
> .\start-testpilot.ps1
> ```
> *(If PowerShell blocks `npm` inside that script, use the manual commands below with `npm.cmd`.)*

### Step 1. Open a NEW PowerShell window

Navigate to your project root:

```powershell
cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot"
```

### Step 2. Set the Python module path

```powershell
$env:PYTHONPATH = "backend"
```

### Step 3. Start FastAPI

```powershell
& ".\backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
```

### Step 4. Verify the backend

You should see:

```text
Application startup complete.
Uvicorn running on http://127.0.0.1:8000
```

Keep this PowerShell window open.

Do not press Ctrl+C while using TestPilot.

---

# PART 3 – Start the Frontend

The frontend is the website you interact with through Chrome.

### Step 1. Open ANOTHER PowerShell window

Navigate to the frontend folder:

```powershell
cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot\frontend"
```

### Step 2. Start Vite

Use `npm.cmd` instead of `npm` because your PowerShell execution policy blocks the npm PowerShell script.

```powershell
npm.cmd run dev -- --host 127.0.0.1
```

### Step 3. Verify the frontend

You should see something similar to:

```text
VITE ready

Local: http://127.0.0.1:5173/
```

Keep this PowerShell window open.

---

# PART 4 – Open TestPilot

You should now have three things running:

| Component | Port | Status |
|---|---|---|
| Docker Engine | Docker Desktop | Running |
| FastAPI Backend | 8000 | Running |
| React Frontend | 5173 | Running |

### Application URLs

**1. TestPilot Website**

http://127.0.0.1:5173/

**2. Backend Health Check**

http://127.0.0.1:8000/api/health

Expected response:

```json
{
  "status": "healthy",
  "application": "TestPilot",
  "message": "Backend is running successfully"
}
```

**3. Docker Health Check**

http://127.0.0.1:8000/api/docker/health

The Docker status should indicate that the service is operational.

**4. FastAPI Documentation**

http://127.0.0.1:8000/docs

This opens the interactive Swagger API documentation.

---

# PART 5 – How to Test Your Project

Once everything is running:

1. Open TestPilot in Chrome.
2. Log in using your account.
3. Open the Projects section.
4. Upload a Python project ZIP file.
5. Wait for project analysis.
6. Start test execution.
7. Wait for Docker to execute the tests.
8. Review the execution results.
9. Open Execution History.
10. Download the PDF report.

### Sample projects to upload

- **`demo-calculator/demo-calculator-passing.zip`:** `5` passed, `0` failed
- **`demo-calculator/demo-calculator-failing.zip`:** `4` passed, `1` failed (`test_subtract`)
- **`demo-showcase/student-gradebook-showcase.zip`:** Student gradebook showcase sample

These are the expected results from your existing demonstration projects.

---

# PART 6 – How to Shut Down TestPilot

When you finish working, shut everything down in this order:

### Step 1. Stop the frontend

Go to the PowerShell window running Vite and press:

`Ctrl + C` *(press `Y` and Enter if prompted)*

### Step 2. Stop the backend

Go to the PowerShell window running FastAPI and press:

`Ctrl + C`

SQLite automatically saves committed data to `testpilot.db`.

### Step 3. Close both PowerShell windows

### Step 4. Check for leftover containers (optional)

TestPilot removes its runner containers automatically after every run. To double-check:

```powershell
docker ps -a
```

### Step 5. Stop Docker Desktop (saves RAM/CPU)

Right-click the **Docker whale icon** in the Windows system tray (bottom-right) → **Quit Docker Desktop**.
*(You can leave it running if you plan to use TestPilot again soon.)*

**Important:** Do not delete `testpilot.db` or the `testpilot-runner:latest` Docker image when shutting down. Your SQLite database holds all your users, projects, and execution history.

---

# PART 7 – Common Problems and Solutions

### Problem 1: Docker daemon is not running

Error:

```text
Docker daemon is not running or unreachable
```

Solution:

1. Open Docker Desktop.
2. Wait for the engine to start.
3. Run:

```powershell
docker info
```

4. Restart the FastAPI backend.

### Problem 2: Uvicorn command not found

Make sure you are inside the project root:

```powershell
cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot"
```

Then execute the backend startup commands again.

### Problem 3: ModuleNotFoundError: No module named 'app'

Set PYTHONPATH before starting Uvicorn:

```powershell
$env:PYTHONPATH = "backend"
```

Then start the backend.

### Problem 4: npm scripts are disabled

Instead of:

```powershell
npm run dev
```

Use:

```powershell
npm.cmd run dev -- --host 127.0.0.1
```

### Problem 5: Port already in use

If you see an error indicating that port 8000 or 5173 is already occupied, check whether another TestPilot server is already running.

Do not start duplicate backend or frontend instances.

### Problem 6: Docker runner image not found

Check:

```powershell
docker images
```

If `testpilot-runner:latest` is missing, rebuild it from the project root:

```powershell
cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot"

docker build -t testpilot-runner:latest .\docker\runner
```

### Problem 7: `backend\.venv` says "No Python at ..."

This happens if the project folder was moved from another PC or Python version. Rebuild `backend\.venv`:

```powershell
cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot"
Remove-Item -Recurse -Force backend\.venv
python -m venv backend\.venv
& ".\backend\.venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
```

---

# QUICK START & QUICK SHUTDOWN – Commands to Remember

### Quick Start

1. **Open Docker Desktop** and wait until the engine is running.
2. **Option A (one command):**
   ```powershell
   cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot"
   .\start-testpilot.ps1
   ```
3. **Option B (two terminals):**
   - **Terminal 1 – Backend:**
     ```powershell
     cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot"
     $env:PYTHONPATH = "backend"
     & ".\backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
     ```
   - **Terminal 2 – Frontend:**
     ```powershell
     cd "C:\Users\chanu\Desktop\University of Vavuniya\3rd year 1st semester\TICT3153 Software Engineering\new Testpilot\frontend"
     npm.cmd run dev -- --host 127.0.0.1 --port 5173
     ```
4. **Open Chrome:** http://127.0.0.1:5173/

### Quick Shutdown

1. Frontend PowerShell window → **`Ctrl + C`**
2. Backend PowerShell window → **`Ctrl + C`**
3. Close both PowerShell windows
4. System tray → right-click **Docker whale icon** → **Quit Docker Desktop**

**That's it! Never delete `testpilot.db` or `testpilot-runner:latest`.**
