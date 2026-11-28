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
