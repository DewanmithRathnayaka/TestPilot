# TestPilot – Day 14 QA Test Matrix (Updated with Live Docker Verification)

**Environment:** Windows Host, Python 3.12.10, FastAPI + SQLite (`testpilot.db`), React + Vite + TypeScript.  
**Docker Status:** Originally run on Day 14 without Docker Engine (mocked SDK results preserved below). **Live Docker Update:** Verified on Docker Desktop `29.10.1` (`desktop-linux` WSL2 backend) with `testpilot-runner:latest` via `backend/test_live_docker.py` (8/8) and `backend/test_live_e2e.py` (6/6), with zero mocks.

| Test Case ID | Test Description | Input / Fixture | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| **QA-01** | All tests pass | `fixture_pass` (Day 14) / `demo-calculator-passing` (live) | `status='completed'`, all tests pass, `exit_code=0` | Day 14: `completed`, 2/2 passed; Live Docker: `completed`, 5/5 passed | **PASS (Mocked + Live Docker)** |
| **QA-02** | One assertion fails | `fixture_fail` (Day 14) / `demo-calculator-failing` (live) | `passed` + 1 `failed`, traceback recorded | Day 14: 1 pass, 1 fail; Live Docker: 4 pass, 1 fail (`test_subtract`) | **PASS (Mocked + Live Docker)** |
| **QA-03** | One test skipped | `fixture_skip` (1 pass, 1 skip) | `status='completed'`, `passed=1`, `skipped=1` | `completed`, 1 passed, 1 skipped | **PASS (Mocked Docker)** |
| **QA-04** | Python syntax error | `fixture_syntax_error` | AST detects syntax error; runner reports `failed` (`exit_code=2`) | AST detected `syntax_error_count >= 1` | **PASS** |
| **QA-05** | Missing import | `fixture_missing_import` | Collection error reported (`status='failed'`, `exit_code=2`, `errors=1`) | `failed`, `exit_code=2`, `errors=1` | **PASS (Mocked Docker)** |
| **QA-06** | Test collection error | `fixture_collection_error` | Collection error captured in `tests` (`outcome='error'`) | Captured in `test_result_processing.py` | **PASS (Mocked Docker)** |
| **QA-07** | No test files | `fixture_no_tests` | Rejected before container launch with clear error | `status='failed'`, `"no Pytest test files"` | **PASS** |
| **QA-08** | Invalid project layout | `fixture_invalid_layout` ZIP | Rejected at upload (`HTTP 400`) | Rejected with `HTTP 400` | **PASS** |
| **QA-09** | Infinite loop timeout | `fixture_infinite_loop` / live `time.sleep(25–30)` | Watchdog stops container (`status='timed_out'`, `exit_code=124`) | Day 14 mocked + Live Docker (`test_live_docker.py`, `test_live_e2e.py`) returned `timed_out=True` with 0 leftover containers | **PASS (Mocked + Live Docker)** |
| **QA-10** | Memory pressure (256MB > 128MB cap) | `fixture_memory_pressure` | Container killed by Linux cgroup OOM (`exit_code=137`) | Live `HostConfig.Memory == 134217728` & `MemorySwap == 134217728` verified; active OOM stress run not executed | **HOSTCONFIG VERIFIED LIVE (No OOM Stress Run)** |
| **QA-11** | Excessive process creation (80 > 64 PIDs) | `fixture_pid_limit` | Kernel blocks fork beyond `pids_limit=64` | Live `HostConfig.PidsLimit == 64` verified; active fork-bomb stress run not executed | **HOSTCONFIG VERIFIED LIVE (No Fork Stress Run)** |
| **QA-12** | Network access attempt | `fixture_network_attempt` / live `socket.connect(('1.1.1.1', 80))` | Outbound socket blocked by `--network none` | Live `HostConfig.NetworkMode == 'none'` & `NET=BLOCKED:OSError` in `test_live_docker.py` | **PASS (Live Docker)** |
| **QA-13** | Malformed JSON report | Corrupted JSON inside sentinel tags | Rejected safely (`status='failed'`, no crash) | `status='failed'`, `"Malformed JSON"` | **PASS** |
| **QA-14** | Missing report | No sentinel JSON & no test output | Rejected safely (`status='failed'`, never 0 tests passed) | `status='failed'`, `"Test report missing"` | **PASS** |
| **QA-15** | Docker unavailable | Live API `POST /run-tests` on host | `status='infrastructure_error'`, persisted in SQLite | `infrastructure_error` persisted in DB | **PASS (Live Host)** |
| **QA-16** | Runner image missing | `check_image_exists() == False` | `status='infrastructure_error'`, `"not found"` | `infrastructure_error` returned | **PASS (Mocked Docker)** |
| **QA-17** | Container cleanup failure | `remove_container` raises once then succeeds | Error logged and cleanup retried safely | Retried (`call_count == 2`), succeeded | **PASS (Mocked Docker)** |
| **QA-18** | Unauthorized project access | User B calls `run-tests` / `executions` on User A | `HTTP 403 Forbidden` | `HTTP 403` on both endpoints | **PASS (Live API)** |
| **QA-19** | Execution history & cascade retention | Delete project with persisted `TestExecution` | `TestExecution` & `TestCaseResultRecord` cascade deleted | `remaining_execs == 0` | **PASS (Live DB/API)** |
| **QA-20** | Frontend TypeScript & Vite build | `npm run build` in `frontend/` | Zero TS/Vite errors | Built 28 modules cleanly in `702ms` | **PASS** |
