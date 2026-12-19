# TestPilot – Complete Startup Guide
### How to run TestPilot on Windows 10

**Project location:**

`C:\Users\chanu\OneDrive\Desktop\new Testpilot`

**Technology stack:**
- Frontend: React + TypeScript + Vite
- Backend: Python + FastAPI
- Database: SQLite
- Test execution: Docker + Pytest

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
 Server Version: 29.10.1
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

Expected output:

```text
Python 3.11.18
```

**Important:** You only need to build the Docker image again if its Dockerfile or runner dependencies have changed.

---

# PART 2 – Start the Backend

The backend handles authentication, database operations, project uploads, Docker execution and PDF reports.

### Step 1. Open a NEW PowerShell window

Navigate to your project root:

```powershell
cd "C:\Users\chanu\OneDrive\Desktop\new Testpilot"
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
cd "C:\Users\chanu\OneDrive\Desktop\new Testpilot\frontend"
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

### Expected demo-calculator results

**Passing project:**
- 5 passed
- 0 failed

**Failing project:**
- 4 passed
- 1 failed
- Expected failing test: `test_subtract`

These are the expected results from your existing demonstration projects.

---

# PART 6 – How to Stop TestPilot

When you finish working:

### Step 1. Stop the frontend

Go to the PowerShell window running Vite.

Press:

`Ctrl + C`

### Step 2. Stop the backend

Go to the PowerShell window running FastAPI.

Press:

`Ctrl + C`

### Step 3. Stop Docker Desktop (optional)

You can leave Docker Desktop running if you plan to use TestPilot again soon.

Otherwise, close Docker Desktop using its system tray menu.

**Important:** Do not delete your database or Docker runner image when shutting down.

Your existing SQLite database contains your application data.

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
cd "C:\Users\chanu\OneDrive\Desktop\new Testpilot"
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
cd "C:\Users\chanu\OneDrive\Desktop\new Testpilot"

docker build -t testpilot-runner:latest .\docker\runner
```

---

# QUICK START – Commands to Remember

Whenever you want to run TestPilot, follow these steps.

### 1. Start Docker Desktop

Open Docker Desktop and wait for the engine to start.

### 2. Terminal 1 – Backend

```powershell
cd "C:\Users\chanu\OneDrive\Desktop\new Testpilot"

$env:PYTHONPATH = "backend"

& ".\backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
```

### 3. Terminal 2 – Frontend

```powershell
cd "C:\Users\chanu\OneDrive\Desktop\new Testpilot\frontend"

npm.cmd run dev -- --host 127.0.0.1
```

### 4. Open Chrome

http://127.0.0.1:5173/

**That's it! TestPilot is ready to use.**
