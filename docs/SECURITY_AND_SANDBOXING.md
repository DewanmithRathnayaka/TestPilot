# TestPilot – Security and Sandboxing

TestPilot operates under a **Zero-Trust** model for all student-submitted code: uploaded projects are never executed directly on the host machine and third-party dependencies are never installed at runtime.

---

## 1. Upload & Archive Protections (`backend/app/services/upload_service.py`)

| Control | Implementation | Verification Status |
|---|---|---|
| **Max Upload Size** | Streamed 64 KB read loop rejects uploads `> 10 MB` (`HTTP 413`) | ✅ Verified (`test_upload.py`) |
| **Extension & Magic Bytes** | Requires `.zip` extension and `PK` header prefix | ✅ Verified (`test_upload.py`) |
| **Zip Slip Prevention** | Rejects `..`, leading `/`, `\`, drive letters (`C:`), and validates `dest_path.resolve().relative_to(target_dir_resolved)` | ✅ Verified (`test_upload.py`) |
| **ZIP Bomb Protection** | Enforces `<= 500` entries, `<= 100:1` compression ratio, `<= 10 MB` per file and `<= 50 MB` total on **both header metadata and actual decompressed bytes** | ✅ Verified (`test_upload.py`, Day 20 `BUG-02` fix) |
| **Symlink Rejection** | Rejects POSIX symlink mode `0o120000` | ✅ Verified (`test_upload.py`) |
| **Static Layout Check** | Verifies `src/*.py` and `tests/test_*.py` without executing code | ✅ Verified (`test_upload.py`) |

---

## 2. Static Analysis Boundary (`backend/app/services/project_analyzer.py`)
- Parses Python files in memory using `ast.parse()` (never `exec()`, `eval()`, `importlib`, or `subprocess`).
- Enforces `1 MB` per-file inspection limit and skips symlinks.
- Parses `requirements.txt` with text/regex only — **never invokes `pip`**.

---

## 3. Docker Sandbox Isolation (`backend/app/core/docker_config.py`, `docker_manager.py`, `docker/runner/Dockerfile`)

| Control | Configured Value | Verification Status |
|---|---|---|
| **Network Isolation** | `network_mode="none"` (validated immutable) | ✅ **Live Docker Verified** (`NET=BLOCKED:OSError`, `test_live_docker.py`) |
| **Memory Limit** | `mem_limit="128m"`, `memswap_limit="128m"` | ✅ **Live HostConfig Verified** (`134217728` bytes) |
| **CPU Limit** | `cpu_quota=50000`, `cpu_period=100000` (0.5 vCPU) | ✅ **Live HostConfig Verified** (`50000 / 100000`) |
| **PID Limit** | `pids_limit=64` (blocks fork bombs) | ✅ **Live HostConfig Verified** (`64`) |
| **Execution Timeout** | `10s` watchdog in `wait_for_completion()` | ✅ **Live Docker Verified** (`test_live_docker.py`, `test_live_e2e.py`) |
| **Non-Root User** | `user="1000:1000"` (`sandboxuser` in Dockerfile) | ✅ **Live Docker Verified** (`UID=1000`) |
| **Privileges & Capabilities** | `privileged=False`, `cap_drop=["ALL"]`, `security_opt=["no-new-privileges"]` | ✅ **Live HostConfig Verified** |
| **Filesystem Immutability** | `read_only=True` root, `/tmp` mounted `rw,noexec,nosuid,size=64m`, project mounted `:ro` | ✅ **Live Docker Verified** (`RO=True`, `NOEXEC=True`) |
| **Volume Mount Guards** | `_validate_volume_mounts()` blocks `docker.sock`, `.env`, `testpilot.db`, and non-`ro` mounts | ✅ Verified (`test_sandbox_security.py`) |
| **Container & Workspace Cleanup** | `finally` block retries `remove_container(force=True)` and deletes temp workspace | ✅ **Live Docker Verified** (`0` lingering containers) |

---

## 4. Authentication, Authorization & Data Privacy
- Passwords hashed with **Argon2id** (`pwdlib`).
- JWT tokens signed with **HS256** (`60` min default expiry); expired/invalid tokens return `401`.
- Multi-tenant ownership enforced on every project, execution, and PDF endpoint (`403 Forbidden` across users).
- `storage_path` and `hashed_password` are never exposed in API responses or PDFs.
- Permanent project deletion removes extracted files inside `BASE_UPLOAD_DIR` (`BUG-01` fix).

---

## 5. Remaining Security Limitations
1. **No Dedicated OOM / Fork-Bomb Stress Probes:** Live Docker controls (`UID 1000`, `network_mode="none"`, `read_only=True`, `noexec /tmp`, `10s` timeout, and cleanup) are actively verified on Docker Desktop `29.10.1` (WSL2); memory (`128m`) and PID (`64`) limits are verified via live container `HostConfig` inspection rather than active OOM (`exit_code=137`) or fork-bomb stress tests.
2. **Default Dev JWT Secret:** `config.py` contains a fallback `JWT_SECRET_KEY` for local development; production deployments must set a strong random `JWT_SECRET_KEY`.
3. **Container vs. VM Boundary:** Docker containers share the host Linux kernel; production multi-tenant hosting should use gVisor (`runsc`), Kata Containers, or isolated VMs.
