# TestPilot – Student User Guide

This guide explains how a student or evaluator uses TestPilot step by step.

---

## 1. Open the Application
Start both the FastAPI backend (`http://127.0.0.1:8000`) and React frontend (`http://127.0.0.1:5173`), then open `http://localhost:5173` in your browser.

## 2. Register or Log In
1. On the login page, click **Create an account** (`/register`) if you are a new user.
2. Enter a **username**, **email**, and **password** (minimum 8 characters), then submit.
3. Log in with your username (or email) and password. Your session is stored securely via a JWT Bearer token.

## 3. Create or Upload a Python Project
1. Click **My Projects** in the left sidebar.
2. You can create a project record manually with **New Project**, or directly upload a `.zip` archive using **Upload Project ZIP**.
3. Ensure your `.zip` archive is `<= 10 MB` and follows the standard layout:
   ```text
   my-project/
   ├── src/
   │   └── calculator.py
   └── tests/
       └── test_calculator.py
   ```
   *(Example ready-to-zip projects are provided in `demo-calculator/`.)*

## 4. Analyze the Project (Static AST Check)
1. Click **Analyze** on your project card (or inside **View Details**).
2. TestPilot inspects `src/` and `tests/` in memory using Python's `ast` module without running any code.
3. Review the structural validity, source/test file counts, discovered Pytest functions, and any syntax errors.

## 5. Execute Supported Tests
1. Once the project is validated, click **Run Tests**.
2. TestPilot mounts your project read-only inside an isolated Docker container (`testpilot-runner:latest`) with no network access and a 10-second timeout.
3. *(Note: If Docker Desktop is not running on the host machine, TestPilot will safely record an `infrastructure_error` status instead of running code on the host.)*

## 6. View Test Results & Failure Details
1. After execution finishes, you are taken to **Execution Details** (`/projects/{id}/executions/{exec_id}`).
2. Inspect the execution status badge (`completed`, `failed`, `timed_out`, or `infrastructure_error`), summary KPI cards (Total, Passed, Failed, Skipped, Errors), and duration.
3. Click any failed test row to expand its failure message and Pytest traceback.

## 7. Review Execution History
- Visit **Test Executions** (`/executions`) to search across all your projects by project name or `#ID`, filter by status (`completed`, `failed_tests`, `timed_out`, `infrastructure_error`), filter by date range (`7d`, `30d`, `all`), and sort newest/oldest.
- Or open a project's **View Details** page (`/projects/{id}`) to see project-specific history, edit metadata, archive the project (keeping its history), or delete it.

## 8. View Dashboard Analytics
1. Click **Dashboard** (`/`) in the sidebar.
2. Switch between **Last 7 Days**, **Last 30 Days**, and **All Time** to view live SQLite KPIs, Success Rate %, the Execution Trend line chart, the Test Outcome donut chart, and Project Activity.

## 9. Download a PDF Report
1. On **Execution Details** or the **Reports** (`/reports`) page, click **Download PDF**.
2. Your browser will download `testpilot-report-{execution_id}.pdf`, containing project metadata, executive summary, outcome chart, test case table, and failure tracebacks.
