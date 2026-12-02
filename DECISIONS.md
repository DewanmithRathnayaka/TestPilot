# TestPilot – Architectural Decision Records (ADR)

This document records the foundational architectural and technical decisions made for **TestPilot**, outlining the context, alternatives considered, and rationale.

---

## 📑 Index of Decisions
- [ADR-001: Client-Server Architecture with Decoupled Sandbox](#adr-001-client-server-architecture-with-decoupled-sandbox)
- [ADR-002: Backend Framework Selection: FastAPI](#adr-002-backend-framework-selection-fastapi)
- [ADR-003: Frontend Stack Selection: React + Vite + TypeScript + Tailwind CSS](#adr-003-frontend-stack-selection-react--vite--typescript--tailwind-css)
- [ADR-004: Execution Engine: Docker Sandboxing with Pytest](#adr-004-execution-engine-docker-sandboxing-with-pytest)
- [ADR-005: Database Selection: SQLite with SQLAlchemy ORM](#adr-005-database-selection-sqlite-with-sqlalchemy-orm)
- [ADR-006: Reporting Engine: ReportLab for Programmatic PDF Generation](#adr-006-reporting-engine-reportlab-for-programmatic-pdf-generation)
- [ADR-007: Standardized Predefined Project Directory Convention](#adr-007-standardized-predefined-project-directory-convention)
- [ADR-008: Modular Backend Structure with Schemas, Routes, and Config](#adr-008-modular-backend-structure-with-schemas-routes-and-config)
- [ADR-009: Centralized Frontend API Service Configuration](#adr-009-centralized-frontend-api-service-configuration)
- [ADR-010: SQLAlchemy 2.0 ORM with Dependency Session Management](#adr-010-sqlalchemy-20-orm-with-dependency-session-management)
- [ADR-011: Argon2id Password Hashing and Stateless JWT Authentication](#adr-011-argon2id-password-hashing-and-stateless-jwt-authentication)
- [ADR-012: Multi-Tenant Project Authorization via Foreign Key Ownership](#adr-012-multi-tenant-project-authorization-via-foreign-key-ownership)
- [ADR-013: Defense-in-Depth ZIP Extraction and Static Project Validation](#adr-013-defense-in-depth-zip-extraction-and-static-project-validation)
- [ADR-014: Pure Static AST Inspection and Test Candidate Discovery](#adr-014-pure-static-ast-inspection-and-test-candidate-discovery)
- [ADR-015: Ephemeral Container Sandboxing Architecture for Untrusted Test Execution](#adr-015-ephemeral-container-sandboxing-architecture-for-untrusted-test-execution)
- [ADR-016: Docker Container Manager Service and Trusted Runner Specification](#adr-016-docker-container-manager-service-and-trusted-runner-specification)
- [ADR-017: Centralized Container Security Configuration and Active Mount Hardening](#adr-017-centralized-container-security-configuration-and-active-mount-hardening)

---

## ADR-013: Defense-in-Depth ZIP Extraction and Static Project Validation
- **Status:** Accepted (Day 6)
- **Context:** Untrusted user-uploaded ZIP archives present critical attack vectors: Zip Slip (path traversal outside target directory), Zip Bombs (extreme compression ratio causing disk/memory exhaustion), and disguised executables.
- **Decision:**
  - Enforce bounded stream reading (10 MB upload ceiling) to prevent memory exhaustion before saving.
  - Inspect ZIP magic header bytes (`PK\x03\x04` / `PK\x05\x06`) rather than trusting client-supplied file extensions or MIME types.
  - Defend against Zip Slip by resolving every entry's path and asserting it is strictly relative to the target extraction root using `pathlib.Path.relative_to()`.
  - Cap total uncompressed size at 50 MB, individual files at 10 MB, entry count at 500, and reject archives exceeding a 100:1 compression ratio.
  - Reject POSIX symbolic links (`0o120000`).
  - Extract into an isolated, internal directory: `uploads/projects/user_{id}/{uuid}/`.
  - Enforce static structure validation (`src/` with `.py` files and `tests/` with `test_*.py` files) **without executing any code or installing dependencies**.
  - Prune temporary directories on any validation failure.
- **Consequences:** Safe, predictable file ingestion with zero risk of host filesystem compromise.

---

## ADR-014: Pure Static AST Inspection and Test Candidate Discovery
- **Status:** Accepted (Day 7)
- **Context:** Before executing user-submitted projects in Docker containers, TestPilot must evaluate project readiness, count tests, detect Python syntax errors, and inspect declared dependencies without risking server safety. Running user code or importing untrusted modules (`importlib`) on the host server could execute malicious top-level statements.
- **Decision:**
  - Utilize Python's standard `ast` (Abstract Syntax Tree) module (`ast.parse()`) for static inspection.
  - AST parsing transforms Python source code into syntax trees entirely in memory, checking grammar and structure without executing top-level code or importing modules.
  - Identify Pytest test candidates strictly through AST node analysis:
    - Top-level `ast.FunctionDef` and `ast.AsyncFunctionDef` matching `test_*`.
    - Class nodes `ast.ClassDef` matching `Test*` (excluding `__init__`).
    - Internal method nodes inside `Test*` classes matching `test_*`.
  - Parse `requirements.txt` via static string manipulation and regex (PEP 508 identifiers) to identify `pytest` presence and dependency counts without invoking `pip` or network calls.
  - Enforce a 1 MB per-file safety limit (`MAX_INSPECT_FILE_SIZE`) during AST reading.
  - Clarify that discovered tests are candidate structures rather than guaranteed executable tests, as runtime fixtures, parameterization, and dependencies will only be evaluated during dynamic execution in Day 8+.
- **Consequences:** High-speed, zero-risk static verification that provides rich developer diagnostics and early syntax feedback before container provisioning.

---

## ADR-015: Ephemeral Container Sandboxing Architecture for Untrusted Test Execution
- **Status:** Accepted (Day 8)
- **Context:** Executing untrusted student Python code directly on the host machine presents severe security threats: filesystem wipe, arbitrary code execution, denial-of-service via infinite loops or fork bombs, and network-based lateral attacks. While virtual machines provide strong isolation, their boot overhead (several seconds) and high resource footprint make them impractical for frequent automated test runs.
- **Decision:**
  - Execute test suites inside ephemeral, disposable Docker containers launched on demand.
  - Implement defense-in-depth isolation:
    1. **Identity:** Non-root execution (`UID 1000:1000`).
    2. **Network:** Total isolation (`--network none`) to prevent exfiltration and reverse shells.
    3. **Compute Constraints:** Hard caps on memory (256MB), CPU quota (0.5 cores), and processes (100 PIDs).
    4. **Watchdog:** 30-second hard execution timeout enforced by the host supervisor.
    5. **Privilege Reduction:** Drop all Linux capabilities (`--cap-drop ALL`) and set `no-new-privileges`.
    6. **Filesystem Immutability:** Container root filesystem is mounted read-only (`--read-only`), ephemeral scratch space uses limited in-memory tmpfs (`/tmp:size=64m,noexec`), and user source code is mounted read-only (`:ro`).
    7. **Daemon Protection:** The host Docker socket (`/var/run/docker.sock`) is never mounted or exposed to containers.
    8. **Lifecycle Cleanup:** Containers are automatically destroyed (`--rm`) upon test completion.
- **Consequences:** Near-instant container initialization (< 1 second) combined with defense-in-depth security that mitigates container escape and host exploitation risks.

---

## ADR-016: Docker Container Manager Service and Trusted Runner Specification
- **Status:** Accepted (Day 9)
- **Context:** To interact with Docker Engine programmatically from FastAPI without messy CLI shell invocations or security risks, a decoupled service layer is required. Furthermore, containers must run using an immutable, pre-compiled trusted runner image rather than building custom images with user-supplied packages.
- **Decision:**
  - Standardize on the official `docker` Python SDK (`docker>=7.0.0`) for container lifecycle operations.
  - Encapsulate all Docker operations in `app/services/docker_manager.py` with dependency-injected client support for mock testing.
  - Implement conservative development security restrictions:
    - `network_mode="none"`
    - `mem_limit="128m"`, `memswap_limit="128m"`
    - `pids_limit=64`
    - `cpu_quota=50000`, `cpu_period=100000` (0.5 CPU)
    - `user="1000:1000"` (unprivileged `sandboxuser`)
    - `cap_drop=["ALL"]`, `security_opt=["no-new-privileges"]`
    - `read_only=True` root with restricted `/tmp` tmpfs
  - Enforce guaranteed container removal inside `finally` blocks to prevent dangling containers.
  - Define `docker/runner/Dockerfile` with pinned `python:3.11-slim-bookworm`, `pytest==8.1.1`, and `pytest-json-report==1.5.0`.
  - Expose safe health diagnostics at `GET /api/docker/health` without exposing daemon socket details or creating containers during health checks.
- **Consequences:** Modular, testable, and highly secure container orchestration layer completely decoupled from HTTP route handlers.

---

## ADR-017: Centralized Container Security Configuration and Active Mount Hardening
- **Status:** Accepted (Day 10)
- **Context:** Scattering container security flags across service functions risks security degradation, inconsistent limit enforcement, or accidental parameter overriding by route handlers. Additionally, bind mounts represent a primary vector for container breakout and host compromise if sensitive files or the Docker socket are mounted.
- **Decision:**
  - Consolidate all container security parameters into a dedicated, validated Pydantic model (`app/core/docker_config.py: DockerSandboxSecurityConfig`).
  - Implement strict Pydantic field validators that reject unsafe configurations at runtime:
    - Rejects `network_mode` other than `"none"`.
    - Rejects `privileged=True`.
    - Rejects `user="root"` or UID `0`.
    - Enforces bounded `pids_limit` (10–256) and `execution_timeout` (1–60s).
  - Implement active volume mount validation in `DockerManager._validate_volume_mounts`:
    - Blocks `/var/run/docker.sock` explicitly.
    - Blocks sensitive application files (`.env`, `testpilot.db`).
    - Enforces read-only (`ro`) mode on all bind mounts.
  - Document the full threat model in `docs/SECURITY.md` covering 11 critical threat vectors.
- **Consequences:** Enforced defense-in-depth where security restrictions cannot be weakened by API consumers, and volume breakout attempts are rejected before container creation.

---

## ADR-018: Ephemeral Pytest Execution Engine and Structured Result Extraction
- **Status:** Accepted (Day 11)
- **Context:** TestPilot must dynamically execute uploaded student test suites inside isolated Docker sandboxes while strictly upholding safety constraints:
  1. Untrusted student code must NEVER execute on the host machine.
  2. The root filesystem and `/workspace` mount in the container must be strictly read-only (`:ro`), meaning Pytest cannot write files to the mounted source workspace or root filesystem.
  3. Structured test case outcomes (pass, fail, skip, assertion messages, tracebacks, run duration) must be reliably returned to the API caller even when the test runner encounters syntax errors, unexpected crashes, or timeouts.
- **Decision:**
  - Execute Pytest inside an isolated, immutable Docker container mounting project files read-only into `/workspace:ro`.
  - Use in-memory `/tmp` `tmpfs` for temporary artifacts and invoke Pytest with `--json-report --json-report-file=/tmp/report.json`.
  - Extract the JSON report by emitting it between unique boundary markers (`---TESTPILOT_REPORT_BEGIN---` / `---TESTPILOT_REPORT_END---`) on stdout, completely eliminating the need for writable bind mounts on the host filesystem.
  - Implement a dual-layer result parser (`ResultParser`): primary parsing of structured `pytest-json-report` output, with a robust fallback parser that extracts test case outcomes and summary metrics from raw terminal stdout via regular expressions if the JSON report is missing or corrupted.
  - Implement an ephemeral workspace preparation strategy (`ExecutionService.prepare_execution_workspace`) that copies project files to a dedicated temporary directory, explicitly skipping symlinks, hidden dotfiles, and `__pycache__` before mounting into the sandbox.
  - Enforce a strict 10-second watchdog execution timeout (SIGKILL / stop on timeout returning exit code 124).
  - Guarantee container removal (`remove_container(force=True)`) and host workspace cleanup (`shutil.rmtree`) in `finally` blocks under all execution conditions.
  - Expose `POST /api/projects/{project_id}/run-tests` with JWT authentication, project ownership authorization, and SQLite status synchronization to `"Tested"`.
- **Consequences:** Safe, leak-proof, zero-host-execution testing engine that produces rich, structured test outcomes for the frontend without compromising host security.

---

## ADR-019: Structured Result Processing, Status Separation, and Relational Execution History
- **Status:** Accepted (Day 12)
- **Context:** Raw terminal output from Pytest is fragile to parse with regular expressions, and mixing runner failures (timeouts, Docker unavailability, malformed reports) with assertion failures confuses users. Additionally, test execution results must be persisted in SQLite for historical inspection without bloating the database with unbounded tracebacks.
- **Decision:**
  - Strictly separate **execution status** (`completed`, `failed`, `timed_out`, `infrastructure_error`) from **individual test outcomes** (`passed`, `failed`, `skipped`, `error`). A test run where 4 tests pass and 1 assertion fails has execution status `completed`.
  - Use a relational SQLite schema (`TestExecution` + `TestCaseResultRecord` in `app/models/test_execution.py`) rather than a single unindexed JSON blob, enabling fast paginated history queries, SQL-level filtering, and clean cascade deletion while bounding `failure_message` (500 chars) and `traceback` (4000 chars).
  - Recompute `TestSummary` totals from extracted `TestCaseResult` records whenever individual results are present, preventing inconsistent report metadata.
  - Reject missing, malformed, oversized (> 2 MB), and empty (`exit_code=5`) reports as `failed` rather than reporting false success.
  - Expose `GET /api/projects/{project_id}/executions` (latest-first, paginated) and `GET /api/projects/{project_id}/executions/{execution_id}` with strict JWT authentication and ownership checks.
- **Consequences:** Predictable, schema-validated test reports, full execution audit history in SQLite, and clean separation between infrastructure/runner faults and student code assertion failures.

---

## ADR-020: Execution Lifecycle Tracking (`running` -> Final State), Page-Based Pagination, and SQL Statistics
- **Status:** Accepted (Day 13)
- **Context:** Execution history needs predictable page-based navigation (`page`, `page_size`), project-level summary analytics without loading full tables into Python memory, and crash-safe lifecycle tracking so unexpected backend errors do not leave orphaned or unrecorded runs.
- **Decision:**
  - Create `TestExecution` with initial status `running` only after authentication, ownership, and storage checks succeed (avoiding noisy audit rows for rejected 401/403/400 requests).
  - Wrap container execution in `try/except` to transition `running -> failed` on unexpected exceptions, and commit individual `TestCaseResultRecord` rows atomically in a transaction.
  - Standardize `GET /api/projects/{project_id}/executions` on `page` (1-based) and `page_size` (max 50), sorted deterministically by `(created_at DESC, id DESC)`, returning `items`, `total`, `page`, `page_size`, `total_pages`, and SQL-aggregated `statistics`.
  - Enforce cascading retention (`ondelete="CASCADE"`) when a parent `Project` or `User` is deleted so no orphaned `TestExecution` or `TestCaseResultRecord` rows remain.
- **Consequences:** Reliable execution history audit trail, bounded memory/query overhead via SQL `OFFSET`/`LIMIT` and `COUNT()`, and clear separation between infrastructure faults and test assertion failures in project statistics.
