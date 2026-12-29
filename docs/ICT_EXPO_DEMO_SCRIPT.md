# TestPilot – ICT Expo Live Demonstration Script (8–9 Minutes)

**Pre-Demo Checklist (5 minutes before presenting):**
1. Start FastAPI backend (`$env:PYTHONPATH = "backend"; & "backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000`).
2. Start React frontend (`cd frontend; npm run dev -- --host 127.0.0.1 --port 5173`).
3. Verify `GET http://127.0.0.1:8000/api/health` returns `healthy`.
4. Have `demo-calculator/demo-calculator-passing.zip` and `demo-calculator/demo-calculator-failing.zip` ready on Desktop or in `demo-calculator/`.
5. **Docker Status Note:** Confirm Docker Desktop is running and `GET http://127.0.0.1:8000/api/docker/health` reports `operational` (verified on Docker Desktop `29.10.1` / WSL2). If presenting on a different laptop *without* Docker Desktop, use the **Fallback Plan** noted at Steps 5–6 (never pretend mocked results are live Docker execution).

---

## Demonstration Sequence

### 0:00–1:00 | Introduction & Problem Statement
- **Click/Show:** Open `http://localhost:5173/login`.
- **What Happens:** Clean TestPilot login screen appears.
- **Explain to Evaluator:** "Evaluating student Python submissions manually is slow and risky—running untrusted code directly on a lecturer's laptop risks hangs or file damage. TestPilot automates ZIP validation, static AST checks, sandboxed Pytest execution, analytics, and PDF reporting."
- **If It Fails:** Check Vite terminal on port `5173`.

### 1:00–2:00 | Architecture & Tech Stack
- **Click/Show:** Briefly show the architecture diagram in `docs/SYSTEM_ARCHITECTURE.md` (or slide 6).
- **Explain to Evaluator:** "React + TypeScript frontend talks over REST/JWT to FastAPI, which persists to SQLite via SQLAlchemy, analyzes Python AST in memory, and isolates Pytest inside a read-only, network-disabled Docker container."

### 2:00–3:00 | Register / Log In
- **Click/Show:** Log in with a demo account (or register a fresh account at `/register`).
- **What Happens:** Redirects to `/` (**Dashboard**).
- **Explain to Evaluator:** "Passwords are hashed with Argon2id; authentication uses HS256 JWT Bearer tokens. Every project and execution is strictly scoped to the logged-in user."
- **If It Fails:** Check FastAPI terminal on port `8000` for `401` or DB errors.

### 3:00–4:00 | Upload & Analyze Passing Sample Project
- **Click/Show:** Go to **My Projects** -> **Upload Project ZIP** -> select `demo-calculator/demo-calculator-passing.zip` -> click **Analyze**.
- **What Happens:** Project appears with `Validated` / `Analyzed` status, `1` source file, `1` test file, `0` syntax errors, and `5` discovered Pytest functions.
- **Explain to Evaluator:** "During upload, TestPilot checks `PK` magic bytes, blocks Zip Slip `../` traversal, rejects symlinks, and enforces ZIP bomb byte limits. Then `ast.parse()` inspects the code in memory without executing a single line."
- **If It Fails:** Confirm the ZIP contains `src/calculator.py` and `tests/test_calculator.py`.

### 4:00–5:30 | Execute Passing Tests
- **Click/Show:** Click **Run Tests** on `demo-calculator-passing`.
- **What Happens (Docker-enabled host):** Navigates to **Execution Details** showing `completed`, `5/5` passed, duration, and per-test table.
- **Fallback (Different machine without Docker Desktop):** TestPilot safely displays `infrastructure_error` ("Docker daemon is not running") instead of running untrusted code on the host. Open a **pre-recorded** execution or run `backend\test_day20_qa.py` in terminal, **explicitly stating to the evaluator**: *"Docker Desktop is not running on this demo laptop, so this recorded/mocked run demonstrates the exact parser, database, and UI pipeline while live container isolation is verified on a Docker-enabled host."*

### 5:30–6:30 | Demonstrate Failing Tests
- **Click/Show:** Upload `demo-calculator/demo-calculator-failing.zip` -> **Analyze** -> **Run Tests** -> expand `test_subtract` on **Execution Details**.
- **What Happens:** Shows `4` passed, `1` failed (`AssertionError: assert 14 == 6`) with expandable Pytest traceback.
- **Explain to Evaluator:** "Notice TestPilot distinguishes a test assertion failure from an infrastructure or timeout error, and safely truncates/escapes tracebacks."

### 6:30–7:30 | Execution History & Dashboard Analytics
- **Click/Show:** Click **Test Executions** -> filter by status/search -> click **Dashboard** -> toggle `7d` / `30d` / `All Time`.
- **What Happens:** Live SQLite KPIs, Success Rate %, Trend LineChart, and Outcome Donut Chart update.
- **Explain to Evaluator:** "All metrics are computed directly from SQLite using SQL aggregations—zero hardcoded numbers."

### 7:30–8:30 | Download & Inspect PDF Report
- **Click/Show:** Open **Reports** (or **Execution Details**) -> click **Download PDF** -> open `testpilot-report-{id}.pdf`.
- **What Happens:** Browser downloads the ReportLab PDF showing project metadata, summary table, outcome chart, test cases, and failure tracebacks.
- **Explain to Evaluator:** "PDFs are generated in memory with ReportLab and protected by ownership checks (`403` for other users)."

### 8:30–9:00 | Security & Limitations Wrap-Up
- **Explain to Evaluator:** Summarize defense-in-depth (`--network none`, `128m` RAM, `0.5` CPU, `64` PIDs, `10s` timeout, `UID 1000`, read-only root/workspace, no runtime `pip install`), acknowledge academic scope (Python-only, single-node SQLite, Docker required for live runs), and invite questions.
