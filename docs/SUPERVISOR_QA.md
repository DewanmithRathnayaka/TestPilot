# TestPilot – Supervisor & Evaluator Q&A (25+ Questions)

1. **What problem does TestPilot solve?**  
   It automates testing of student Python `.zip` submissions safely inside isolated containers, replacing risky manual unzip-and-run grading and generating structured history and PDF reports.

2. **Why did you select this project?**  
   It combines practical full-stack engineering (React, FastAPI, SQLite) with real-world application security (ZIP hardening, AST parsing, Docker sandboxing) relevant to university computing courses.

3. **Why did you choose Python?**  
   Python has built-in `ast` and `zipfile` modules for safe static inspection, first-class FastAPI/SQLAlchemy/ReportLab ecosystems, and is widely taught in university programming courses.

4. **Why did you choose FastAPI?**  
   FastAPI provides automatic request/response validation with Pydantic, clean dependency injection (`get_current_user`, `get_db`), and built-in Swagger documentation (`/docs`).

5. **Why did you use React (with TypeScript and Vite)?**  
   React enables reusable UI components (`StatCard`, `StatusBadge`, `ConfirmDialog`), TypeScript catches API contract mismatches at compile time, and Vite offers fast development builds.

6. **Why did you choose SQLite?**  
   SQLite is zero-configuration, file-based (`testpilot.db`), ACID-compliant, and ideal for a single-node academic prototype while using SQLAlchemy ORM so migrating to PostgreSQL later is straightforward.

7. **What is Pytest?**  
   Pytest is Python's standard automated testing framework. It discovers `test_*.py` files and `test_*` functions, runs assertions, and outputs structured results via `pytest-json-report`.

8. **What is Docker?**  
   Docker packages an application and its runtime into an isolated Linux container using kernel namespaces and cgroups, separating it from the host OS.

9. **Why is Docker necessary for TestPilot?**  
   Because student code is untrusted. Docker isolates processes, memory, CPU, filesystem, and networking so buggy or malicious code cannot harm the host server.

10. **Why should uploaded code not execute directly on the host?**  
    Running untrusted code on the host exposes `testpilot.db`, `.env` secrets, host files, and the host network, and allows infinite loops or fork bombs to freeze the server.

11. **How does your sandbox work?**  
    `DockerManager` creates a container from `testpilot-runner:latest` with the project mounted read-only (`:ro`) at `/workspace`, runs a fixed `pytest` command as `UID 1000`, enforces a 10s timeout, and destroys the container in a `finally` block.

12. **What does network isolation mean?**  
    Setting `network_mode="none"` disables all external and local network interfaces inside the container (only loopback remains), blocking data exfiltration and reverse shells.

13. **How do you limit memory and CPU usage?**  
    `DockerSandboxSecurityConfig` sets `mem_limit="128m"`, `memswap_limit="128m"`, `cpu_quota=50000`, `cpu_period=100000` (0.5 vCPU), and `pids_limit=64`.

14. **How do you prevent ZIP path traversal (Zip Slip)?**  
    `upload_service.py` rejects `..`, leading `/`, `\`, and drive letters, and verifies `dest_path.resolve().relative_to(target_dir_resolved)` before extracting any file.

15. **What is a ZIP bomb, and how do you stop it?**  
    A tiny compressed ZIP that expands to gigabytes. TestPilot caps upload size (`10 MB`), entries (`500`), compression ratio (`100:1`), and **actual decompressed bytes** (`10 MB`/file, `50 MB` total) during chunked extraction.

16. **How do you validate an uploaded project?**  
    First `upload_service.py` checks `.zip` extension, `PK` magic bytes, and `src/*.py` + `tests/test_*.py` layout. Then `project_analyzer.py` runs `ast.parse()` in memory to catch syntax errors and count test candidates.

17. **What happens when a test fails?**  
    Pytest exits with code `1`, `result_parser.py` extracts the failed test's `failure_message` and `traceback` (truncated safely), stores them in `test_case_results`, and marks the test outcome as `failed`.

18. **What is the difference between test failure and execution failure?**  
    A *test failure* means Pytest ran normally and an assertion failed (`failed_tests > 0`). An *execution failure* (`timed_out`, `infrastructure_error`, or `failed` with collection/syntax error) means the test suite could not run to completion.

19. **How do you store test history?**  
    Each run creates a `TestExecution` row in `test_executions` linked to `Project` and `User`, plus child `TestCaseResultRecord` rows in `test_case_results` with cascade deletion.

20. **How do you generate PDF reports?**  
    `report_service.py` uses **ReportLab** (`SimpleDocTemplate` + `BytesIO`) to build the PDF in memory from SQLite records and streams it with `Content-Type: application/pdf`.

21. **How did you test TestPilot itself?**  
    With 18 automated Python test suites (`268/268` tests passing: `254` unit/integration/API/security/mocked + `14` live non-mocked Docker tests on Docker Desktop `29.10.1`), `tsc --noEmit` and `vite build` on the frontend, and a manual end-to-end browser walkthrough with no errors found.

22. **What are the main limitations?**  
    Python-only support, no dynamic `pip install` of student `requirements.txt`, Docker Engine required for live runs (verified on Docker Desktop `29.10.1` / WSL2), shared Linux kernel (production should use gVisor/Kata/VMs), and single-node SQLite concurrency.

23. **Why does TestPilot currently support only Python?**  
    Focusing on Python + Pytest allowed deep, reliable implementation of AST static analysis, structured JSON parsing, and a minimal runner image within the 21-day timeline.

24. **What would you improve with more development time?**  
    Add a background task queue (Celery/RQ), an offline wheelhouse for approved libraries, multi-language runners (JS/Java), and gVisor/Kata microVM isolation for production.

25. **How is TestPilot different from manually running Pytest?**  
    Manual Pytest runs unsandboxed on your host, offers no ZIP attack protection, no multi-user web dashboard, no persistent analytics, and no one-click PDF reports.

26. **How do you prevent one student from accessing another student's data?**  
    Every protected endpoint depends on `get_current_user` (JWT) and verifies `project.user_id == current_user.id`, returning `403 Forbidden` on cross-user requests.
