# TestPilot – Docker Sandboxing & Execution Architecture

## 1. Overview & Purpose in TestPilot

**TestPilot** is an automated software testing platform where users upload Python projects and execute test suites using Pytest. Because user-submitted code is inherently **untrusted**, running it directly on the host application server introduces critical security risks (remote code execution, denial of service, host filesystem tampering, or host environment takeover).

To mitigate this, TestPilot uses **ephemeral, isolated Docker containers** as disposable sandboxes.

```
+-------------------------------------------------------------------------------+
|                            FASTAPI BACKEND (Host)                             |
|  - Validates ZIP archive upload (Zip Slip defense, 10MB limit)               |
|  - Statically analyzes project AST (Syntax check, Pytest candidate discovery)|
|  - DOES NOT EXECUTE USER CODE                                                 |
+-------------------------------------------------------------------------------+
                                      │
                                      ▼ Docker SDK / CLI API
+-------------------------------------------------------------------------------+
|                   EPHEMERAL DOCKER SANDBOX (Disposable)                       |
|  - Base: python:3.11-slim                                                     |
|  - User: Non-root (UID 1000: sandboxuser)                                     |
|  - Network: None (--network none)                                             |
|  - Filesystem: Read-only root (--read-only) + tmpfs (/tmp, size=64M)          |
|  - Mount: User project mounted Read-Only (:ro)                                |
|  - Resource Limits: 0.5 CPU, 256MB RAM, 100 PIDs                              |
|  - Security: --cap-drop ALL, --security-opt no-new-privileges                 |
|  - Timeout: 30-second watchdog process                                        |
+-------------------------------------------------------------------------------+
                                      │
                                      ▼ Standard Out / JUnit / JSON Exit
+-------------------------------------------------------------------------------+
|                       TEST RESULTS PARSER & DATABASE                          |
|  - Container is forcefully stopped and destroyed (--rm)                       |
|  - Parsed test runs (Passed, Failed, Skipped, Error) stored in SQLite        |
|  - Available via API and rendered on React frontend                           |
+-------------------------------------------------------------------------------+
```

---

## 2. End-to-End Execution Lifecycle

The complete lifecycle consists of 9 distinct stages:

| Stage | Description | Implementation Status |
|---|---|---|
| **1. Project Upload** | User uploads Python project as a ZIP file via authenticated endpoint. | ✅ Implemented (Day 6) |
| **2. ZIP Validation** | Validates headers (PK), Zip Slip traversal, bomb limits, and symlinks. | ✅ Implemented (Day 6) |
| **3. Controlled Extraction** | Safely extracts files into `uploads/projects/user_{id}/{uuid}/`. | ✅ Implemented (Day 6) |
| **4. Static AST Analysis** | In-memory AST syntax validation, candidate discovery, and dependency inspection. | ✅ Implemented (Day 7) |
| **5. Sandbox Provisioning** | Backend generates isolated container specification with strict security flags. | ⏳ Planned (Day 9+) |
| **6. Isolated Pytest Execution**| Pytest executes inside container against the read-only mounted project. | ⏳ Planned (Day 10+) |
| **7. Result Aggregation** | Collects execution exit codes, stdout/stderr, and JSON test reports. | ⏳ Planned (Day 11+) |
| **8. Container Cleanup** | Container is destroyed (`--rm`) and all runtime memory freed. | ⏳ Planned (Day 10+) |
| **9. Database Persistence** | Stores `TestRun` and `TestResult` records linked to the project in SQLite. | ⏳ Planned (Day 12+) |

---

## 3. Defense-in-Depth Security Matrix

Executing untrusted code requires multiple layers of defense. A single security measure is never sufficient.

| Security Control | Flag / Parameter | Purpose in TestPilot |
|---|---|---|
| **Non-Root Execution** | `--user 1000:1000` | Prevents code from modifying OS files or exploiting root-level kernel bugs. |
| **Network Isolation** | `--network none` | Completely prevents reverse shells, data exfiltration, cryptomining, or outbound attacks. |
| **Memory Ceiling** | `--memory 256m --memory-swap 256m` | Prevents memory-exhaustion DoS attacks (e.g. `while True: a.append('x'*1000000)`). |
| **CPU Restriction** | `--cpus 0.5` | Prevents infinite loop CPU hogging, keeping host responsive. |
| **PID Limit** | `--pids-limit 100` | Defends against "fork bombs" (`:(){ :|:& };:`) by limiting max processes. |
| **Execution Watchdog** | 30-Second Hard Timeout | Enforces termination of hanging or infinite-loop test suites. |
| **Read-Only Root Filesystem** | `--read-only` | Prevents container OS binary manipulation or persistent malicious malware drops. |
| **Restricted Temporary Storage** | `--tmpfs /tmp:rw,noexec,nosuid,size=64m` | Provides minimal ephemeral in-memory storage for test cache while blocking binary execution. |
| **Read-Only Project Mount** | `-v /host/path:/workspace:ro` | Untrusted test code cannot delete, overwrite, or corrupt the uploaded source files. |
| **Drop Linux Capabilities** | `--cap-drop ALL` | Strips all Linux privileges (e.g., raw sockets, chown, administrative device access). |
| **No Privilege Escalation** | `--security-opt no-new-privileges` | Blocks `setuid` binaries from escalating container privileges. |
| **No Docker Socket Mount** | Never mount `/var/run/docker.sock` | Mounting the Docker socket gives root access to the host Docker daemon. Strictly forbidden. |
| **Automatic Container Pruning** | `--rm` | Automatically purges container filesystem metadata immediately upon exit. |

### Why Docker Alone Is Not a Perfect Security Boundary
A Docker container is **not** a hardware virtual machine. Containers share the underlying host operating system kernel via Linux namespaces (`cgroups`, `pid`, `net`, `mnt`). If an attacker exploits a Linux kernel zero-day vulnerability (such as a privilege escalation bug in the kernel syscall layer), they could escape the container to the host. 
Therefore, TestPilot combines:
1. Strict container constraints (`--network none`, `--read-only`, `--cap-drop ALL`, non-root user).
2. Host validation and sanitization prior to execution (Days 6–7 AST checks).
3. Short container lifespans (ephemeral single-run containers).

---

## 4. Future Backend Components (Week 2 Architecture)

To keep the FastAPI application modular and clean, Docker execution will be handled by three dedicated service modules:

### 1. `docker_manager.py` (`app/services/docker_manager.py`)
- **Responsibilities:**
  - Interfaces directly with the Docker Engine using the `docker` Python SDK or asynchronous CLI wrapper.
  - Verifies Docker daemon connectivity and health.
  - Builds and verifies the TestPilot test runner base image (`testpilot-runner:latest`).
  - Spawns disposable containers with pre-configured security flags (`--network none`, `--cpus`, `--memory`, `--read-only`).
  - Monitors execution watchdog timer (30s) and forces container kill/removal on timeout.
  - Cleans up dangling containers and volume artifacts.

### 2. `execution_service.py` (`app/services/execution_service.py`)
- **Responsibilities:**
  - Coordinates the test run request from the API layer.
  - Creates the initial database record in SQLite (`TestRun` with status `PENDING` or `RUNNING`).
  - Prepares the project workspace directory structure.
  - Dispatches execution to `docker_manager.py`.
  - Captures return code, runtime duration, raw stdout, and raw stderr.
  - Updates the `TestRun` status to `COMPLETED`, `FAILED`, or `TIMEOUT`.

### 3. `result_parser.py` (`app/services/result_parser.py`)
- **Responsibilities:**
  - Parses the raw output generated by Pytest (via `--json-report` or JUnit XML output).
  - Extracts granular test metrics: individual test case names, file paths, test status (`PASSED`, `FAILED`, `SKIPPED`, `ERROR`), execution duration, and failure stack traces.
  - Instantiates `TestResult` database records for each individual test item.
  - Calculates aggregate summary stats (pass rate, total execution time).

---

## 5. Host Setup Guide: Installing Docker on Windows with WSL2

Because Docker CLI and Docker Desktop were diagnosed as not yet installed on this Windows environment, follow these exact official steps:

1. **Verify WSL2 is active:**
   - Ubuntu 2 is already installed on this machine (`wsl --status`).
2. **Download Docker Desktop for Windows:**
   - Download the installer from the official Docker website: `https://docs.docker.com/desktop/setup/install/windows-install/`
3. **Run the Installer:**
   - In the installer configuration screen, ensure **"Use WSL 2 instead of Hyper-V (recommended)"** is checked.
4. **Complete Setup & Launch:**
   - After installation finishes, restart Windows if prompted.
   - Start **Docker Desktop** from the Windows Start menu.
   - In Docker Desktop Settings (`⚙️` > General), ensure "Use the WSL 2 based engine" is active.
   - In Settings > Resources > WSL Integration, enable integration with your `Ubuntu` distribution.
5. **Verify Installation:**
   - Open a terminal and run `docker --version` and `docker info` to confirm the daemon is running.
