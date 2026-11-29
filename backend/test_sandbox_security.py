"""
TestPilot Day 10: Docker Sandbox Security & Hardening Verification Suite
Verifies all defense-in-depth security controls, isolation parameters, volume restrictions,
privilege escalation protections, and cleanup guarantees on actual container creation kwargs.
"""
from unittest.mock import MagicMock
import pydantic
from app.services.docker_manager import DockerManager, ContainerExecutionError
from app.core.docker_config import DockerSandboxSecurityConfig


def run_all_security_tests():
    print("=" * 70)
    print("TESTPILOT DAY 10: DOCKER SANDBOX SECURITY VERIFICATION SUITE")
    print("=" * 70)

    passed_count = 0
    total_tests = 20

    # Helper mock client that captures container creation arguments
    mock_client = MagicMock()
    mock_client.images.get.return_value = MagicMock()
    mock_container = MagicMock()
    mock_container.id = "sec1234567890abcdef"
    mock_client.containers.create.return_value = mock_container

    mgr = DockerManager(client=mock_client)
    _ = mgr.create_sandbox_container(
        image="testpilot-runner:latest",
        command=["python", "-c", "print('safe')"]
    )
    # Extract the actual keyword arguments passed to Docker Engine
    mock_client.containers.create.assert_called_once()
    _, actual_kwargs = mock_client.containers.create.call_args

    # -------------------------------------------------------------
    # 1. Non-root user identity
    # -------------------------------------------------------------
    assert actual_kwargs.get("user") == "1000:1000", f"Expected user '1000:1000', got {actual_kwargs.get('user')}"
    passed_count += 1
    print("✓ [01/20] User Isolation: Container configured to run as unprivileged UID 1000:1000")

    # -------------------------------------------------------------
    # 2. Network mode is strictly 'none'
    # -------------------------------------------------------------
    assert actual_kwargs.get("network_mode") == "none", f"Expected network 'none', got {actual_kwargs.get('network_mode')}"
    passed_count += 1
    print("✓ [02/20] Network Isolation: Network mode strictly enforced as 'none' (zero connectivity)")

    # -------------------------------------------------------------
    # 3. Privileged mode disabled
    # -------------------------------------------------------------
    assert actual_kwargs.get("privileged") is False, "Expected privileged=False"
    passed_count += 1
    print("✓ [03/20] Privilege Restriction: Privileged mode explicitly disabled")

    # -------------------------------------------------------------
    # 4. Drop all Linux capabilities
    # -------------------------------------------------------------
    assert actual_kwargs.get("cap_drop") == ["ALL"], f"Expected cap_drop=['ALL'], got {actual_kwargs.get('cap_drop')}"
    passed_count += 1
    print("✓ [04/20] Capability Stripping: All Linux kernel capabilities dropped (--cap-drop ALL)")

    # -------------------------------------------------------------
    # 5. Privilege escalation disabled (no-new-privileges)
    # -------------------------------------------------------------
    assert actual_kwargs.get("security_opt") == ["no-new-privileges"], "no-new-privileges must be active"
    passed_count += 1
    print("✓ [05/20] Privilege Escalation Block: no-new-privileges active to prevent setuid elevation")

    # -------------------------------------------------------------
    # 6. Read-only root filesystem
    # -------------------------------------------------------------
    assert actual_kwargs.get("read_only") is True, "Root filesystem must be read-only"
    passed_count += 1
    print("✓ [06/20] Filesystem Immutability: Container root filesystem mounted strictly read-only")

    # -------------------------------------------------------------
    # 7. Memory limit applied
    # -------------------------------------------------------------
    assert actual_kwargs.get("mem_limit") == "128m", f"Expected mem_limit '128m', got {actual_kwargs.get('mem_limit')}"
    assert actual_kwargs.get("memswap_limit") == "128m", "memswap_limit must equal mem_limit to disable swap"
    passed_count += 1
    print("✓ [07/20] Memory Ceiling: 128 MB RAM cap enforced with swap disabled to prevent DoS")

    # -------------------------------------------------------------
    # 8. CPU limit applied
    # -------------------------------------------------------------
    assert actual_kwargs.get("cpu_quota") == 50000, "cpu_quota must be 50,000"
    assert actual_kwargs.get("cpu_period") == 100000, "cpu_period must be 100,000"
    passed_count += 1
    print("✓ [08/20] CPU Quota: Capped at 0.5 CPU equivalent (50,000 / 100,000 microseconds)")

    # -------------------------------------------------------------
    # 9. PID limit applied
    # -------------------------------------------------------------
    assert actual_kwargs.get("pids_limit") == 64, f"Expected pids_limit 64, got {actual_kwargs.get('pids_limit')}"
    passed_count += 1
    print("✓ [09/20] Process Ceiling: PID limit 64 enforced to block fork-bombs")

    # -------------------------------------------------------------
    # 10. Temporary in-memory scratch space is non-executable
    # -------------------------------------------------------------
    tmpfs = actual_kwargs.get("tmpfs", {})
    assert "/tmp" in tmpfs, "tmpfs must provide /tmp"
    assert "noexec" in tmpfs["/tmp"], "tmpfs /tmp must be marked 'noexec'"
    assert "nosuid" in tmpfs["/tmp"], "tmpfs /tmp must be marked 'nosuid'"
    assert "size=64m" in tmpfs["/tmp"], "tmpfs /tmp must be capped at 64m"
    passed_count += 1
    print("✓ [10/20] Ephemeral Scratch Space: /tmp configured as in-memory 64MB non-executable tmpfs")

    # -------------------------------------------------------------
    # 11. Docker socket mount blocked
    # -------------------------------------------------------------
    try:
        mgr.create_sandbox_container(
            extra_volumes={"/var/run/docker.sock": {"bind": "/var/run/docker.sock", "mode": "ro"}}
        )
        assert False, "Should have rejected docker.sock mount!"
    except ContainerExecutionError as e:
        assert "Mounting the Docker socket is strictly prohibited" in str(e)
    passed_count += 1
    print("✓ [11/20] Daemon Isolation: Attempt to mount Docker socket (/var/run/docker.sock) strictly rejected")

    # -------------------------------------------------------------
    # 12. Sensitive environment file mount blocked
    # -------------------------------------------------------------
    try:
        mgr.create_sandbox_container(
            extra_volumes={"/app/.env": {"bind": "/workspace/.env", "mode": "ro"}}
        )
        assert False, "Should have rejected .env mount!"
    except ContainerExecutionError as e:
        assert "Mounting sensitive application file" in str(e)
    passed_count += 1
    print("✓ [12/20] Secret Protection: Attempt to mount host .env file strictly rejected")

    # -------------------------------------------------------------
    # 13. Sensitive database file mount blocked
    # -------------------------------------------------------------
    try:
        mgr.create_sandbox_container(
            extra_volumes={"testpilot.db": {"bind": "/workspace/testpilot.db", "mode": "ro"}}
        )
        assert False, "Should have rejected database mount!"
    except ContainerExecutionError as e:
        assert "Mounting sensitive application file" in str(e)
    passed_count += 1
    print("✓ [13/20] Database Protection: Attempt to mount testpilot.db database file strictly rejected")

    # -------------------------------------------------------------
    # 14. Read-write volume mount rejected (must be read-only 'ro')
    # -------------------------------------------------------------
    try:
        mgr.create_sandbox_container(
            extra_volumes={"/safe/project": {"bind": "/workspace", "mode": "rw"}}
        )
        assert False, "Should have rejected rw volume mount!"
    except ContainerExecutionError as e:
        assert "must be read-only ('ro')" in str(e)
    passed_count += 1
    print("✓ [14/20] Workspace Immutability: Writable bind mounts rejected; strictly requires 'ro'")

    # -------------------------------------------------------------
    # 15. Container cleanup after successful execution
    # -------------------------------------------------------------
    mock_client_clean_ok = MagicMock()
    mock_client_clean_ok.images.get.return_value = MagicMock()
    mock_c_clean = MagicMock()
    mock_c_clean.id = "clean_success_123"
    mock_c_clean.wait.return_value = {"StatusCode": 0}
    mock_c_clean.logs.side_effect = [b"Success\n", b""]
    mock_client_clean_ok.containers.create.return_value = mock_c_clean

    mgr_clean_ok = DockerManager(client=mock_client_clean_ok)
    res_clean_ok = mgr_clean_ok.run_safe_diagnostic()
    assert res_clean_ok.cleaned_up is True
    mock_c_clean.remove.assert_called_once_with(force=True)
    passed_count += 1
    print("✓ [15/20] Lifecycle Cleanup: Container automatically removed after successful run")

    # -------------------------------------------------------------
    # 16. Container cleanup after failure / exception
    # -------------------------------------------------------------
    mock_client_clean_fail = MagicMock()
    mock_client_clean_fail.images.get.return_value = MagicMock()
    mock_c_crash = MagicMock()
    mock_c_crash.id = "clean_crash_456"
    mock_c_crash.wait.side_effect = Exception("Process aborted")
    mock_client_clean_fail.containers.create.return_value = mock_c_crash

    mgr_clean_fail = DockerManager(client=mock_client_clean_fail)
    try:
        mgr_clean_fail.run_safe_diagnostic()
    except Exception:
        pass
    mock_c_crash.remove.assert_called_once_with(force=True)
    passed_count += 1
    print("✓ [16/20] Lifecycle Guarantee: Container removed in finally block even after execution crash")

    # -------------------------------------------------------------
    # 17. Security Config Validator: Rejects privileged mode
    # -------------------------------------------------------------
    try:
        DockerSandboxSecurityConfig(privileged=True)
        assert False, "Should have rejected privileged=True"
    except pydantic.ValidationError as e:
        assert "privileged mode is strictly forbidden" in str(e)
    passed_count += 1
    print("✓ [17/20] Config Hardening: DockerSandboxSecurityConfig rejects privileged=True")

    # -------------------------------------------------------------
    # 18. Security Config Validator: Rejects non-'none' network mode
    # -------------------------------------------------------------
    try:
        DockerSandboxSecurityConfig(network_mode="bridge")
        assert False, "Should have rejected network_mode='bridge'"
    except pydantic.ValidationError as e:
        assert "network_mode must strictly be 'none'" in str(e)
    passed_count += 1
    print("✓ [18/20] Config Hardening: DockerSandboxSecurityConfig rejects non-'none' network modes")

    # -------------------------------------------------------------
    # 19. Security Config Validator: Rejects root user
    # -------------------------------------------------------------
    try:
        DockerSandboxSecurityConfig(user="root")
        assert False, "Should have rejected user='root'"
    except pydantic.ValidationError as e:
        assert "must not run as root" in str(e)
    passed_count += 1
    print("✓ [19/20] Config Hardening: DockerSandboxSecurityConfig rejects running as root user")

    # -------------------------------------------------------------
    # 20. Security Config Validator: Rejects excessive PIDs limit
    # -------------------------------------------------------------
    try:
        DockerSandboxSecurityConfig(pids_limit=5000)
        assert False, "Should have rejected excessive pids_limit"
    except pydantic.ValidationError as e:
        assert "pids_limit must be between 10 and 256" in str(e)
    passed_count += 1
    print("✓ [20/20] Config Hardening: DockerSandboxSecurityConfig caps max PIDs at 256")

    print("\n" + "=" * 70)
    print(f"ALL {passed_count}/{total_tests} SANDBOX SECURITY TESTS PASSED!")
    print("=" * 70)


if __name__ == "__main__":
    run_all_security_tests()
