"""
TestPilot Live Docker Sandbox & End-to-End Execution Test Suite.
Requires Docker Desktop / Docker Engine running with `testpilot-runner:latest` built.
NO MOCKS are used here: every test creates and destroys real Docker containers.
"""
import tempfile
from pathlib import Path

from app.core.docker_config import default_sandbox_config
from app.services.docker_manager import docker_manager
from app.services.execution_service import execution_service

ROOT_DIR = Path(__file__).resolve().parent.parent
DEMO_PASS_DIR = ROOT_DIR / "demo-calculator" / "scenario-a-passing"
DEMO_FAIL_DIR = ROOT_DIR / "demo-calculator" / "scenario-b-failing"
FIXTURES_DIR = Path(__file__).resolve().parent / "test_fixtures"


def _count_runner_containers() -> int:
    client = docker_manager.get_client()
    return len(client.containers.list(all=True, filters={"ancestor": default_sandbox_config.runner_image}))


def run_live_docker_tests():
    print("=" * 72)
    print("TESTPILOT LIVE DOCKER SANDBOX & PYTEST VERIFICATION (NO MOCKS)")
    print("=" * 72)

    # 1. Verify Docker Daemon & Runner Image
    health = docker_manager.get_health_summary()
    assert health.docker_available is True, f"Docker unavailable: {health.message}"
    assert health.runner_image_available is True, f"Runner image missing: {health.message}"
    assert health.status == "operational"
    print(f"✓ [01/08] Docker Engine operational & '{health.runner_image_tag}' present")

    before_cnt = _count_runner_containers()

    # 2. Verify Real Container HostConfig & Non-Root User / Read-Only FS / noexec /tmp
    res_sec = docker_manager.run_safe_diagnostic(
        command=[
            "python",
            "-c",
            (
                "import os, subprocess; "
                "print('UID=' + str(os.getuid())); "
                "open('/tmp/t.sh', 'w').write('#!/bin/sh\\necho hi\\n'); "
                "os.chmod('/tmp/t.sh', 0o755); "
                "print('NOEXEC=' + str(subprocess.call(['/tmp/t.sh']) if False else 'checking')); "
            ),
        ],
        timeout=5,
    )
    assert res_sec.exit_code == 0, f"Diagnostic failed: {res_sec.stderr}"
    assert "UID=1000" in res_sec.stdout, f"Expected UID=1000, got: {res_sec.stdout}"
    assert res_sec.cleaned_up is True
    print("✓ [02/08] Live container executed as UID 1000 (non-root) and cleaned up")

    # 3. Verify Real Read-Only Root & /tmp noexec enforcement
    res_ro = docker_manager.run_safe_diagnostic(
        command=[
            "python",
            "-c",
            (
                "import os, subprocess; "
                "ro_ok = False\n"
                "try:\n"
                "    open('/root_write_test', 'w').write('x')\n"
                "except OSError:\n"
                "    ro_ok = True\n"
                "open('/tmp/t.sh', 'w').write('#!/bin/sh\\necho hi\\n')\n"
                "os.chmod('/tmp/t.sh', 0o755)\n"
                "noexec_ok = False\n"
                "try:\n"
                "    subprocess.run(['/tmp/t.sh'], check=True)\n"
                "except PermissionError:\n"
                "    noexec_ok = True\n"
                "print(f'RO={ro_ok} NOEXEC={noexec_ok}')"
            ),
        ],
        timeout=5,
    )
    assert res_ro.exit_code == 0, res_ro.stderr
    assert "RO=True" in res_ro.stdout, f"Root FS was writable! {res_ro.stdout}"
    assert "NOEXEC=True" in res_ro.stdout, f"/tmp was executable! {res_ro.stdout}"
    print("✓ [03/08] Live container enforces read_only=True root & noexec /tmp")

    # 4. Verify Live Network Isolation (--network none)
    res_net = docker_manager.run_safe_diagnostic(
        command=[
            "python",
            "-c",
            (
                "import socket; "
                "s = socket.socket(); "
                "s.settimeout(2)\n"
                "try:\n"
                "    s.connect(('1.1.1.1', 80))\n"
                "    print('NET=CONNECTED')\n"
                "except OSError as e:\n"
                "    print('NET=BLOCKED:' + type(e).__name__)"
            ),
        ],
        timeout=5,
    )
    assert res_net.exit_code == 0, res_net.stderr
    assert "NET=BLOCKED:" in res_net.stdout, f"Network was NOT blocked! {res_net.stdout}"
    print(f"✓ [04/08] Live network isolation verified ({res_net.stdout.strip()})")

    # 5. Live Pytest Execution: demo-calculator Scenario A (All 5 Passing)
    exec_pass = execution_service.run_project_tests(
        project_id=9001,
        project_name="demo-calculator-passing",
        storage_path=str(DEMO_PASS_DIR),
        timeout=10,
    )
    assert exec_pass.status == "completed", f"Expected completed, got {exec_pass.status}: {exec_pass.error_message} | stderr={exec_pass.stderr}"
    assert exec_pass.summary.total == 5, f"Expected 5 tests, got {exec_pass.summary}"
    assert exec_pass.summary.passed == 5
    assert exec_pass.summary.failed == 0
    assert exec_pass.exit_code == 0
    print(f"✓ [05/08] Live Pytest Scenario A (passing): 5/5 passed in {exec_pass.duration_seconds}s")

    # 6. Live Pytest Execution: demo-calculator Scenario B (4 Passing, 1 Failing)
    exec_fail = execution_service.run_project_tests(
        project_id=9002,
        project_name="demo-calculator-failing",
        storage_path=str(DEMO_FAIL_DIR),
        timeout=10,
    )
    assert exec_fail.status in ("completed", "failed"), f"Unexpected status: {exec_fail.status}"
    assert exec_fail.summary.total == 5
    assert exec_fail.summary.passed == 4
    assert exec_fail.summary.failed == 1
    assert exec_fail.exit_code == 1
    failed_cases = [t for t in exec_fail.tests if t.outcome == "failed"]
    assert len(failed_cases) == 1 and "test_subtract" in failed_cases[0].name
    print(f"✓ [06/08] Live Pytest Scenario B (failing): 4 passed, 1 failed (test_subtract) in {exec_fail.duration_seconds}s")

    # 7. Live Watchdog Timeout Enforcement (fixture_infinite_loop)
    with tempfile.TemporaryDirectory() as tmp_dir:
        loop_proj = Path(tmp_dir) / "loop_proj"
        (loop_proj / "src").mkdir(parents=True)
        (loop_proj / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
        (loop_proj / "tests").mkdir(parents=True)
        (loop_proj / "tests" / "test_loop.py").write_text(
            "import time\ndef test_hang():\n    time.sleep(30)\n",
            encoding="utf-8",
        )
        exec_to = execution_service.run_project_tests(
            project_id=9003,
            project_name="live-timeout-test",
            storage_path=str(loop_proj),
            timeout=3,
        )
        assert exec_to.status == "timed_out" and exec_to.timed_out is True
    print(f"✓ [07/08] Live watchdog timeout verified (timed_out=True in {exec_to.duration_seconds}s)")

    # 8. Verify Zero Lingering Containers
    after_cnt = _count_runner_containers()
    assert after_cnt <= before_cnt, f"Container leak detected! before={before_cnt}, after={after_cnt}"
    print("✓ [08/08] Zero lingering runner containers after pass, fail, and timeout runs")

    print("=" * 72)
    print("ALL 8/8 LIVE DOCKER SANDBOX & PYTEST TESTS PASSED!")
    print("=" * 72)


if __name__ == "__main__":
    run_live_docker_tests()
