# TestPilot – Security Architecture, Threat Model & Hardening Specification

## 1. Security Overview & Philosophy

**TestPilot** is an automated software testing platform designed for educational institutions. Users upload source code archives and automated tests written in Python.

Because user-submitted code is inherently **untrusted**, TestPilot operates under the **Zero-Trust execution model**:
1. Untrusted student code is **never** executed directly on the host application server.
2. Static inspection (AST parsing, ZIP validation) runs **in memory without importing or running modules**.
3. Dynamic execution (Pytest suites) is confined to **ephemeral, heavily restricted, unprivileged Docker sandboxes**.
4. Defense-in-depth ensures that even if one isolation layer fails, subsequent barriers block unauthorized activity.

---

## 2. Comprehensive Threat Model

We evaluated 11 major threat vectors targeting the TestPilot platform:

| Threat ID | Threat Description | Potential Impact | Existing Protection in TestPilot | Remaining Risk | Recommended Future Mitigation |
|---|---|---|---|---|---|
| **T-01: Malicious Python Code** | Student uploads script attempting `os.system("rm -rf /")` or malware drops. | System destruction or host takeover. | Runs as non-root `UID 1000`, root filesystem is read-only (`--read-only`), all capabilities dropped (`--cap-drop ALL`). | Code can still fail its own test suite. | None needed; container destruction absorbs impact. |
| **T-02: Infinite Loops & Hangs** | Code enters `while True: pass` or sleeps indefinitely. | Worker thread starvation; denial of service against other students. | 10-second hard watchdog timeout enforced by host supervisor (`wait_for_completion()`), stopping and killing container. | Server consumes ~0.5 CPU for up to 10 seconds. | Queue job priority and per-user concurrency limits. |
| **T-03: Memory Exhaustion (DoS)** | Script allocates memory in a loop (e.g. `[0] * 10**9`). | Host Out-Of-Memory (OOM) crash affecting the entire server. | Hard memory ceiling (`mem_limit="128m"`, `memswap_limit="128m"`). Linux kernel OOM-killer instantly terminates the offending process. | None; container terminated cleanly with exit code 137. | Record OOM events specifically in test results UI. |
| **T-04: Fork Bombs** | Script rapidly spawns sub-processes (`:(){ :\|:& };:` or `multiprocessing.Process`). | Host PID table exhaustion, freezing the host operating system. | Linux control group PID ceiling (`pids_limit=64`). Process creation fails once 64 PIDs are reached. | None on host; container processes capped. | Maintain current PID ceiling. |
| **T-05: Host Filesystem Access** | Script attempts to read host files outside container. | Data theft, exposure of database (`testpilot.db`) or secrets (`.env`). | No host paths mounted except the project folder, which is mounted strictly **read-only (`:ro`)**. Docker Manager validates volume mounts to block `/var/run/docker.sock` and sensitive files. | Misconfigured volume mount (mitigated by strict validator). | Periodic audit of volume mount arguments. |
| **T-06: Network Exploitation** | Script initiates reverse shell, attacks LAN services, or exfiltrates data. | Remote Code Execution (RCE) on student machines, data theft, or university network compromise. | Total network isolation (`network_mode="none"`). Container has zero network interfaces except loopback. | None; sockets cannot establish connections. | Maintain immutable `"none"` network mode. |
| **T-07: Environment Secret Theft** | Code inspects `os.environ` to steal database passwords or JWT secret keys. | Platform account takeover or database manipulation. | Backend environment variables are **never** passed to execution containers. Container environment only has non-sensitive variables (`PYTHONDONTWRITEBYTECODE=1`). | None inside container. | Continue excluding host env vars. |
| **T-08: Cross-Tenant Project Access** | Malicious student requests another student's test execution or files. | Academic integrity violation, unauthorized project modification. | SQLAlchemy multi-tenant authorization filters projects by authenticated `user_id`. Unauthorized cross-user requests return `403 Forbidden`. | Broken access control bugs in new endpoints. | Comprehensive automated authorization test suite (`test_auth.py`). |
| **T-09: Zip Slip & Archive Bombs** | Malicious ZIP contains `../../etc/passwd` or 100GB decompressed size. | Host filesystem overwrite or host disk exhaustion. | Bounded streaming (10MB upload ceiling, 50MB uncompressed ceiling, 500 file ceiling, 100:1 ratio ceiling), path traversal validation via `Path.relative_to()`, and symlink rejection. | Zero-day decompression flaws in standard libraries. | Keep Python runtime updated. |
| **T-10: Malicious Dependencies** | Student `requirements.txt` specifies malicious PyPI package with setup hooks. | Host arbitrary code execution during `pip install`. | **No pip install is executed at runtime.** Testing runner image uses pre-compiled, pinned libraries (`pytest==8.1.1`). Requirements are only analyzed statically via regex (Day 7). | Untrusted third-party libraries needed by tests won't run until containerized dependency building is added. | Sandboxed offline wheel cache in future phases. |
| **T-11: Container Cleanup Leaks** | Failed or timed-out execution leaves zombie containers and orphaned storage. | Host disk and Docker daemon resource exhaustion. | Guaranteed container removal (`remove_container(force=True)`) wrapped in Python `finally` blocks. | Host reboot during active execution. | Periodic background pruning daemon (`docker container prune`). |

---

## 3. Defense-in-Depth Container Sandboxing Matrix

The container isolation model applies multiple interlocking controls:

```
[Untrusted Code]
       │
       ▼
[Layer 1: Unprivileged User] UID 1000:1000 (No root access)
       │
       ▼
[Layer 2: Network None] Zero network interfaces (No egress/ingress)
       │
       ▼
[Layer 3: Resource Quotas] 128MB RAM | 0.5 CPU | 64 PIDs | 10s Watchdog
       │
       ▼
[Layer 4: Capability Stripping] --cap-drop ALL | no-new-privileges
       │
       ▼
[Layer 5: Filesystem Immutability] Read-only root | Read-only project (:ro) | tmpfs /tmp (noexec)
       │
       ▼
[Layer 6: Guaranteed Cleanup] Ephemeral container destroyed in finally block
```

### Detailed Security Controls

1. **User Identity Isolation:**
   - Container process runs as `sandboxuser` (`UID 1000:1000`).
   - Root execution is strictly prohibited by `DockerSandboxSecurityConfig` validation.
2. **Network Isolation:**
   - Network mode is locked to `none`.
   - Outbound socket connections fail immediately with `Network is unreachable`.
3. **Privilege Reduction:**
   - `--cap-drop ALL`: All 41+ Linux capabilities (e.g. `CAP_SYS_ADMIN`, `CAP_NET_RAW`) are dropped.
   - `no-new-privileges`: Enforced kernel flag preventing setuid binaries from escalating privileges.
4. **Filesystem Immutability:**
   - Root filesystem is mounted read-only (`read_only=True`).
   - Temporary scratch space `/tmp` is mounted via in-memory `tmpfs` marked `rw,noexec,nosuid,size=64m`.
   - Code cannot drop executable binaries into `/tmp` and execute them.
   - Project directory is mounted strictly read-only (`:ro`).
5. **Daemon & Host Protection:**
   - `/var/run/docker.sock` is blocked by volume validation.
   - Application secrets (`.env`) and database (`testpilot.db`) cannot be mounted.

---

## 4. Why Docker Containers Are Not Full Virtual Machines

It is vital to understand that a Docker container is **not** an impenetrable security boundary:
- Containers share the **host Linux kernel**.
- Isolation is achieved via Linux kernel primitives (`namespaces`, `cgroups`, `seccomp`).
- If an attacker discovers and exploits a zero-day vulnerability in the host Linux kernel (such as a privilege escalation in kernel memory management), they could escape the container.

### Future Isolation Enhancements (Evaluated for Production)
For production environments beyond university assignments, platforms running untrusted code can adopt:
1. **gVisor (`runsc`):** Google's application kernel that intercepts syscalls in userspace, providing an architectural boundary between container and host kernel.
2. **Kata Containers:** Lightweight hardware-isolated microVMs using QEMU/Firecracker.
3. **Dedicated Ephemeral Worker Nodes:** Running test executions on isolated cloud VMs that are destroyed after each run.

---

## 5. Security Verification Status Matrix

| Security Control | Implementation Location | Verification Method | Status |
|---|---|---|---|
| **Non-root container user** | `docker/runner/Dockerfile`, `docker_config.py` | `test_sandbox_security.py` + `test_live_docker.py` | ✅ Verified (Config + Live `UID=1000`) |
| **Network mode 'none'** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + `test_live_docker.py` | ✅ Verified (Config + Live `NET=BLOCKED:OSError`) |
| **Privileged mode disabled** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + live `HostConfig` inspect | ✅ Verified (Config + Live `HostConfig`) |
| **Capability dropping (ALL)** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + live `HostConfig` inspect | ✅ Verified (Config + Live `HostConfig`) |
| **no-new-privileges active** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + live `HostConfig` inspect | ✅ Verified (Config + Live `HostConfig`) |
| **Read-only root filesystem** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + `test_live_docker.py` | ✅ Verified (Config + Live `RO=True`, `NOEXEC=True`) |
| **Memory cap (128 MB)** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + live `HostConfig` inspect | ✅ Verified (Config + Live `HostConfig`; no OOM stress run) |
| **CPU quota (0.5 core)** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + live `HostConfig` inspect | ✅ Verified (Config + Live `HostConfig`) |
| **PID limit (64 processes)** | `docker_config.py`, `docker_manager.py` | `test_sandbox_security.py` + live `HostConfig` inspect | ✅ Verified (Config + Live `HostConfig`; no fork stress run) |
| **Execution watchdog (10s)** | `docker_manager.py` | `test_docker.py` + `test_live_docker.py` + `test_live_e2e.py` | ✅ Verified (Mock + Live timeout) |
| **Docker socket block** | `docker_manager.py` (`_validate_volume_mounts`) | Automated test `test_sandbox_security.py` | ✅ Verified |
| **Sensitive file mount block** | `docker_manager.py` (`_validate_volume_mounts`) | Automated test `test_sandbox_security.py` | ✅ Verified |
| **Read-only workspace block** | `docker_manager.py` (`_validate_volume_mounts`) | Automated test `test_sandbox_security.py` | ✅ Verified |
| **Cleanup on success/failure**| `docker_manager.py` (try/finally) | Automated test `test_sandbox_security.py` | ✅ Verified (Mock) |
| **Config override protection**| `docker_config.py` (Pydantic field validators)| Automated test `test_sandbox_security.py` | ✅ Verified |
| **Zip Slip path traversal** | `upload_service.py` | Automated test `test_upload.py` (Tests 11-13) | ✅ Verified |
| **Symlink rejection** | `upload_service.py` | Automated test `test_upload.py` (Test 14) | ✅ Verified |
| **Zip bomb limits** | `upload_service.py` | Automated test `test_upload.py` (Tests 7, 15) | ✅ Verified |
| **Ephemeral workspace sanitization** | `execution_service.py` (`prepare_execution_workspace`) | Automated test `test_execution.py` (Test 13) | ✅ Verified |
| **Workspace read-only mount** | `execution_service.py` (`extra_volumes`) | Automated test `test_execution.py` (Tests 6-8, 13) | ✅ Verified |
| **Sentinel report extraction** | `result_parser.py` (`extract_report_from_stdout`) | Automated test `test_execution.py` (Tests 4, 5) | ✅ Verified |
| **Execution watchdog timeout** | `execution_service.py`, `docker_manager.py` | Automated test `test_execution.py` (Test 11) | ✅ Verified |
| **Host workspace & container cleanup** | `execution_service.py` (try/finally block) | Automated test `test_execution.py` (Tests 12, 13) | ✅ Verified |
| **Cross-tenant execution authorization** | `projects.py` (`POST /run-tests` 403 Forbidden) | Automated test `test_execution.py` (Tests 15, 16) | ✅ Verified |
| **Report size & path traversal guard** | `result_parser.py` (`MAX_REPORT_SIZE_BYTES`, `resolve()`) | Automated test `test_result_processing.py` (Test 12) | ✅ Verified |
| **Bounded traceback persistence** | `result_parser.py`, `projects.py` (`_truncate`) | Automated test `test_result_processing.py` (Test 20) | ✅ Verified |
| **Execution history ownership** | `projects.py` (`GET /executions` 403 Forbidden) | Automated test `test_result_processing.py` (Test 19) & `test_execution_history.py` (Test 12) | ✅ Verified |
| **Cross-project execution isolation** | `projects.py` (`GET /executions/{exec_id}` 404) | Automated test `test_execution_history.py` (Test 13) | ✅ Verified |
| **Container cleanup retry** | `execution_service.py` (`finally` block) | Automated test `test_qa_verification.py` (Test 11) | ✅ Verified (Mock) |
| **Live cgroup & container enforcement** | Docker Desktop `29.10.1` (`desktop-linux` WSL2) | `test_live_docker.py` (8/8) + `test_live_e2e.py` (6/6) + `HostConfig` inspect | ✅ Verified (`UID=1000`, `NET=BLOCKED`, `RO=True`, `NOEXEC=True`, timeout, cleanup; active OOM/fork stress probes not run) |
