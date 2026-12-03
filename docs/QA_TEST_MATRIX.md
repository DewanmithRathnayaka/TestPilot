# TestPilot – Day 14 QA Test Matrix

**Environment:** Windows 11 Host, Python 3.12.10, FastAPI + SQLite (`testpilot.db`), React + Vite + TypeScript.  
**Docker Status:** Docker CLI / Docker Engine is **NOT installed** on this host (`docker: command not found`). Live Docker container tests are marked **BLOCKED**; mocked Docker SDK / report fixture tests are explicitly labeled **PASS (Mocked Docker)**.

| Test Case ID | Test Description | Input / Fixture | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| **QA-01** | All tests pass | `fixture_pass` (2 passing tests) | `status='completed'`, `passed=2`, `failed=0`, `exit_code=0` | `completed`, 2 passed, 0 failed | **PASS (Mocked Docker)** |
| **QA-02** | One assertion fails | `fixture_fail` (1 pass, 1 fail) | `status='completed'`, `passed=1`, `failed=1`, traceback recorded | `completed`, 1 passed, 1 failed | **PASS (Mocked Docker)** |
| **QA-03** | One test skipped | `fixture_skip` (1 pass, 1 skip) | `status='completed'`, `passed=1`, `skipped=1` | `completed`, 1 passed, 1 skipped | **PASS (Mocked Docker)** |
| **QA-04** | Python syntax error | `fixture_syntax_error` | AST detects syntax error; runner reports `failed` (`exit_code=2`) | AST detected `syntax_error_count >= 1` | **PASS** |
| **QA-05** | Missing import | `fixture_missing_import` | Collection error reported (`status='failed'`, `exit_code=2`, `errors=1`) | `failed`, `exit_code=2`, `errors=1` | **PASS (Mocked Docker)** |
| **QA-06** | Test collection error | `fixture_collection_error` | Collection error captured in `tests` (`outcome='error'`) | Captured in `test_result_processing.py` | **PASS (Mocked Docker)** |
| **QA-07** | No test files | `fixture_no_tests` | Rejected before container launch with clear error | `status='failed'`, `"no Pytest test files"` | **PASS** |
| **QA-08** | Invalid project layout | `fixture_invalid_layout` ZIP | Rejected at upload (`HTTP 400`) | Rejected with `HTTP 400` | **PASS** |
| **QA-09** | Infinite loop timeout | `fixture_infinite_loop` | Watchdog stops container (`status='timed_out'`, `exit_code=124`) | `timed_out`, `exit_code=124` | **PASS (Mocked Docker)** |
| **QA-10** | Memory pressure (256MB > 128MB cap) | `fixture_memory_pressure` | Container killed by Linux cgroup OOM (`exit_code=137`) | Docker Engine unavailable on host (`mem_limit=128m` verified in kwargs) | **BLOCKED (No Docker)** |
| **QA-11** | Excessive process creation (80 > 64 PIDs) | `fixture_pid_limit` | Kernel blocks fork beyond `pids_limit=64` | Docker Engine unavailable on host (`pids_limit=64` verified in kwargs) | **BLOCKED (No Docker)** |
| **QA-12** | Network access attempt | `fixture_network_attempt` | Outbound socket blocked by `--network none` | Docker Engine unavailable on host (`network_mode='none'` verified in kwargs) | **BLOCKED (No Docker)** |
| **QA-13** | Malformed JSON report | Corrupted JSON inside sentinel tags | Rejected safely (`status='failed'`, no crash) | `status='failed'`, `"Malformed JSON"` | **PASS** |
| **QA-14** | Missing report | No sentinel JSON & no test output | Rejected safely (`status='failed'`, never 0 tests passed) | `status='failed'`, `"Test report missing"` | **PASS** |
| **QA-15** | Docker unavailable | Live API `POST /run-tests` on host | `status='infrastructure_error'`, persisted in SQLite | `infrastructure_error` persisted in DB | **PASS (Live Host)** |
| **QA-16** | Runner image missing | `check_image_exists() == False` | `status='infrastructure_error'`, `"not found"` | `infrastructure_error` returned | **PASS (Mocked Docker)** |
| **QA-17** | Container cleanup failure | `remove_container` raises once then succeeds | Error logged and cleanup retried safely | Retried (`call_count == 2`), succeeded | **PASS (Mocked Docker)** |
| **QA-18** | Unauthorized project access | User B calls `run-tests` / `executions` on User A | `HTTP 403 Forbidden` | `HTTP 403` on both endpoints | **PASS (Live API)** |
| **QA-19** | Execution history & cascade retention | Delete project with persisted `TestExecution` | `TestExecution` & `TestCaseResultRecord` cascade deleted | `remaining_execs == 0` | **PASS (Live DB/API)** |
| **QA-20** | Frontend TypeScript & Vite build | `npm run build` in `frontend/` | Zero TS/Vite errors | Built 28 modules cleanly in `702ms` | **PASS** |
