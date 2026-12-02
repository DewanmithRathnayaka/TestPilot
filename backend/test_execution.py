"""
TestPilot Day 11: Pytest Execution Engine Verification Suite
Tests the complete test execution workflow:
- JSON report extraction and parsing
- Stdout fallback parsing
- Embedded report extraction
- Isolated workspace preparation and cleanup
- Container lifecycle and security constraints
- Watchdog timeout enforcement
- Docker unavailable diagnostic handling
- API authentication, ownership authorization, and DB status synchronization
"""
import json
import os
import shutil
import tempfile
import time
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.services.result_parser import ResultParser
from app.services.execution_service import PytestExecutionService
from app.schemas.execution import TestExecutionResponse, TestCaseResult
from app.db.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.core.security import hash_password, create_access_token


def run_all_execution_tests():
    print("=" * 70)
    print("TESTPILOT DAY 11: PYTEST EXECUTION ENGINE VERIFICATION SUITE")
    print("=" * 70)

    passed_count = 0
    total_tests = 18

    # -------------------------------------------------------------
    # 1. ResultParser: Parse structured pytest-json-report JSON
    # -------------------------------------------------------------
    sample_json_report = {
        "created": 1700000000.0,
        "duration": 0.42,
        "exitcode": 1,
        "summary": {
            "passed": 2,
            "failed": 1,
            "skipped": 1,
            "total": 4
        },
        "tests": [
            {
                "nodeid": "tests/test_math.py::test_add",
                "lineno": 10,
                "outcome": "passed",
                "keywords": ["test_add"],
                "setup": {"duration": 0.001, "outcome": "passed"},
                "call": {"duration": 0.005, "outcome": "passed"},
                "teardown": {"duration": 0.001, "outcome": "passed"}
            },
            {
                "nodeid": "tests/test_math.py::test_subtract",
                "lineno": 15,
                "outcome": "passed",
                "keywords": ["test_subtract"],
                "setup": {"duration": 0.001, "outcome": "passed"},
                "call": {"duration": 0.004, "outcome": "passed"},
                "teardown": {"duration": 0.001, "outcome": "passed"}
            },
            {
                "nodeid": "tests/test_math.py::test_divide_by_zero",
                "lineno": 20,
                "outcome": "failed",
                "keywords": ["test_divide_by_zero"],
                "setup": {"duration": 0.001, "outcome": "passed"},
                "call": {
                    "duration": 0.008,
                    "outcome": "failed",
                    "crash": {
                        "path": "tests/test_math.py",
                        "lineno": 22,
                        "message": "ZeroDivisionError: division by zero"
                    },
                    "longrepr": "def test_divide_by_zero():\n>   1 / 0\nE   ZeroDivisionError: division by zero\n\ntests/test_math.py:22: ZeroDivisionError"
                },
                "teardown": {"duration": 0.001, "outcome": "passed"}
            },
            {
                "nodeid": "tests/test_math.py::test_future_feature",
                "lineno": 30,
                "outcome": "skipped",
                "keywords": ["test_future_feature"],
                "setup": {"duration": 0.001, "outcome": "skipped"},
                "teardown": {"duration": 0.001, "outcome": "passed"}
            }
        ]
    }

    test_cases, summary = ResultParser.extract_test_cases_from_json(sample_json_report)
    assert len(test_cases) == 4, f"Expected 4 test cases, got {len(test_cases)}"
    assert summary["passed"] == 2
    assert summary["failed"] == 1
    assert summary["skipped"] == 1
    assert summary["total"] == 4
    passed_count += 1
    print("✓ [01/18] ResultParser: Successfully parsed structured JSON report with 4 test outcomes")

    # -------------------------------------------------------------
    # 2. ResultParser: Verify failure message and traceback extraction
    # -------------------------------------------------------------
    failed_tc = [tc for tc in test_cases if tc.outcome == "failed"][0]
    assert failed_tc.name == "test_divide_by_zero"
    assert "ZeroDivisionError" in (failed_tc.failure_message or "")
    assert "1 / 0" in (failed_tc.traceback or "")
    passed_count += 1
    print("✓ [02/18] ResultParser: Verified failure crash message and traceback parsing")

    # -------------------------------------------------------------
    # 3. ResultParser: Stdout fallback parsing
    # -------------------------------------------------------------
    stdout_sample = """
============================= test session starts =============================
platform linux -- Python 3.11.8, pytest-8.1.1, pluggy-1.4.0
rootdir: /workspace
collected 3 items

tests/test_calc.py::test_addition PASSED                                 [ 33%]
tests/test_calc.py::test_subtraction FAILED                               [ 66%]
tests/test_calc.py::test_unimplemented SKIPPED (not yet built)           [100%]

=================================== FAILURES ===================================
_______________________________ test_subtraction _______________________________
tests/test_calc.py:12: in test_subtraction
    assert calc.sub(5, 3) == 1
E   AssertionError: assert 2 == 1
=========================== short test summary info ============================
FAILED tests/test_calc.py::test_subtraction - AssertionError: assert 2 == 1
=================== 1 failed, 1 passed, 1 skipped in 0.12s ====================
"""
    fallback_cases, fallback_summary = ResultParser.parse_stdout_fallback(stdout_sample)
    assert len(fallback_cases) == 3, f"Expected 3 test cases from stdout, got {len(fallback_cases)}"
    assert fallback_summary["passed"] == 1
    assert fallback_summary["failed"] == 1
    assert fallback_summary["skipped"] == 1
    assert fallback_summary["total"] == 3
    passed_count += 1
    print("✓ [03/18] ResultParser: Stdout fallback parser extracted 3 test cases and summary info")

    # -------------------------------------------------------------
    # 4. ResultParser: Embedded report extraction from stdout
    # -------------------------------------------------------------
    embedded_stdout = (
        "Starting pytest run...\n"
        "---TESTPILOT_REPORT_BEGIN---\n"
        + json.dumps({"summary": {"passed": 3, "total": 3}, "tests": []})
        + "\n---TESTPILOT_REPORT_END---\n"
        "Runner finished."
    )
    extracted_report = ResultParser.extract_report_from_stdout(embedded_stdout)
    assert extracted_report is not None
    assert extracted_report.get("summary", {}).get("passed") == 3
    passed_count += 1
    print("✓ [04/18] ResultParser: Embedded report extracted cleanly using boundary markers")

    # -------------------------------------------------------------
    # 5. ResultParser: Missing delimiter boundary handling
    # -------------------------------------------------------------
    no_delim_stdout = "Just normal output without delimiters"
    assert ResultParser.extract_report_from_stdout(no_delim_stdout) is None
    passed_count += 1
    print("✓ [05/18] ResultParser: Gracefully returned None when boundary delimiters were absent")

    # -------------------------------------------------------------
    # Setup test workspace fixture
    # -------------------------------------------------------------
    temp_dir = tempfile.mkdtemp(prefix="testpilot_fixture_")
    src_dir = os.path.join(temp_dir, "src")
    tests_dir = os.path.join(temp_dir, "tests")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(tests_dir, exist_ok=True)

    with open(os.path.join(src_dir, "calc.py"), "w", encoding="utf-8") as f:
        f.write("def add(a, b): return a + b\ndef sub(a, b): return a - b\n")

    with open(os.path.join(tests_dir, "test_calc.py"), "w", encoding="utf-8") as f:
        f.write(
            "from src.calc import add, sub\n"
            "def test_add(): assert add(2, 3) == 5\n"
            "def test_sub(): assert sub(5, 3) == 2\n"
        )

    # -------------------------------------------------------------
    # 6. ExecutionService: Situation A - Successful test run (all pass)
    # -------------------------------------------------------------
    mock_docker_mgr = MagicMock()
    mock_docker_mgr.check_docker_availability.return_value = (True, "Ready")
    mock_docker_mgr.check_image_exists.return_value = True

    success_report_json = {
        "summary": {"passed": 2, "failed": 0, "skipped": 0, "total": 2},
        "tests": [
            {"nodeid": "tests/test_calc.py::test_add", "outcome": "passed", "call": {"duration": 0.002}},
            {"nodeid": "tests/test_calc.py::test_sub", "outcome": "passed", "call": {"duration": 0.003}}
        ]
    }
    mock_container_a = MagicMock()
    mock_container_a.id = "cont_success_123"
    mock_docker_mgr.create_sandbox_container.return_value = mock_container_a
    mock_docker_mgr.wait_for_completion.return_value = (0, False)
    mock_docker_mgr.get_container_logs.return_value = (
        "---TESTPILOT_REPORT_BEGIN---\n" + json.dumps(success_report_json) + "\n---TESTPILOT_REPORT_END---\n",
        ""
    )

    svc = PytestExecutionService(docker_manager=mock_docker_mgr)
    resp_a = svc.execute_tests(project_id=1, project_name="Calculator", project_storage_path=temp_dir)

    assert resp_a.status == "completed", f"Expected completed, got {resp_a.status}"
    assert resp_a.exit_code == 0
    assert resp_a.summary.passed == 2
    assert resp_a.summary.failed == 0
    assert resp_a.summary.total == 2
    passed_count += 1
    print("✓ [06/18] ExecutionService: Situation A - Successful test suite executed with exit code 0")

    # -------------------------------------------------------------
    # 7. ExecutionService: Situation B - Failed test run (assertion error)
    # -------------------------------------------------------------
    failed_report_json = {
        "summary": {"passed": 1, "failed": 1, "skipped": 0, "total": 2},
        "tests": [
            {"nodeid": "tests/test_calc.py::test_add", "outcome": "passed", "call": {"duration": 0.002}},
            {
                "nodeid": "tests/test_calc.py::test_sub",
                "outcome": "failed",
                "call": {
                    "duration": 0.004,
                    "crash": {"message": "AssertionError: assert 2 == 999"},
                    "longrepr": "def test_sub():\n>   assert sub(5, 3) == 999\nE   AssertionError: assert 2 == 999"
                }
            }
        ]
    }
    mock_container_b = MagicMock()
    mock_container_b.id = "cont_failed_456"
    mock_docker_mgr.create_sandbox_container.return_value = mock_container_b
    mock_docker_mgr.wait_for_completion.return_value = (1, False)
    mock_docker_mgr.get_container_logs.return_value = (
        "---TESTPILOT_REPORT_BEGIN---\n" + json.dumps(failed_report_json) + "\n---TESTPILOT_REPORT_END---\n",
        ""
    )

    resp_b = svc.execute_tests(project_id=1, project_name="Calculator", project_storage_path=temp_dir)
    assert resp_b.status == "completed"
    assert resp_b.exit_code == 1
    assert resp_b.summary.failed == 1
    assert resp_b.summary.passed == 1
    assert "assert 2 == 999" in (resp_b.tests[1].failure_message or "")
    passed_count += 1
    print("✓ [07/18] ExecutionService: Situation B - Test failures correctly categorized with exit code 1")

    # -------------------------------------------------------------
    # 8. ExecutionService: Situation C - Skipped tests
    # -------------------------------------------------------------
    skipped_report_json = {
        "summary": {"passed": 1, "failed": 0, "skipped": 1, "total": 2},
        "tests": [
            {"nodeid": "tests/test_calc.py::test_add", "outcome": "passed", "call": {"duration": 0.002}},
            {"nodeid": "tests/test_calc.py::test_feature", "outcome": "skipped", "setup": {"duration": 0.001}}
        ]
    }
    mock_container_c = MagicMock()
    mock_container_c.id = "cont_skip_789"
    mock_docker_mgr.create_sandbox_container.return_value = mock_container_c
    mock_docker_mgr.wait_for_completion.return_value = (0, False)
    mock_docker_mgr.get_container_logs.return_value = (
        "---TESTPILOT_REPORT_BEGIN---\n" + json.dumps(skipped_report_json) + "\n---TESTPILOT_REPORT_END---\n",
        ""
    )

    resp_c = svc.execute_tests(project_id=1, project_name="Calculator", project_storage_path=temp_dir)
    assert resp_c.status == "completed"
    assert resp_c.summary.skipped == 1
    assert resp_c.summary.passed == 1
    passed_count += 1
    print("✓ [08/18] ExecutionService: Situation C - Skipped tests parsed and counted accurately")

    # -------------------------------------------------------------
    # 9. ExecutionService: Situation D - Missing tests directory validation
    # -------------------------------------------------------------
    empty_temp = tempfile.mkdtemp(prefix="testpilot_no_tests_")
    resp_no_tests = svc.execute_tests(project_id=99, project_name="NoTests", project_storage_path=empty_temp)
    assert resp_no_tests.status == "failed"
    assert "tests/" in (resp_no_tests.error_message or "")
    shutil.rmtree(empty_temp, ignore_errors=True)
    passed_count += 1
    print("✓ [09/18] ExecutionService: Situation D - Rejected project without tests/ directory safely")

    # -------------------------------------------------------------
    # 10. ExecutionService: Situation D - Non-existent storage path
    # -------------------------------------------------------------
    resp_no_path = svc.execute_tests(project_id=99, project_name="Missing", project_storage_path="/non/existent/path/xyz")
    assert resp_no_path.status == "failed"
    assert "not found" in (resp_no_path.error_message or "").lower()
    passed_count += 1
    print("✓ [10/18] ExecutionService: Situation D - Handled non-existent storage path gracefully")

    # -------------------------------------------------------------
    # 11. ExecutionService: Situation E - Watchdog timeout handling
    # -------------------------------------------------------------
    mock_timeout_container = MagicMock()
    mock_timeout_container.id = "cont_timeout_999"
    mock_docker_mgr.create_sandbox_container.return_value = mock_timeout_container
    mock_docker_mgr.wait_for_completion.return_value = (-1, True)
    mock_docker_mgr.get_container_logs.return_value = ("", "Container killed after 10s timeout")

    resp_timeout = svc.execute_tests(
        project_id=1,
        project_name="Calculator",
        project_storage_path=temp_dir,
        timeout_seconds=0.1
    )
    assert resp_timeout.status == "timed_out"
    assert resp_timeout.exit_code == 124
    passed_count += 1
    print("✓ [11/18] ExecutionService: Situation E - Watchdog timeout handled with exit code 124 and status 'timed_out'")

    # -------------------------------------------------------------
    # 12. ExecutionService: Cleanup guarantee - container removed
    # -------------------------------------------------------------
    assert mock_docker_mgr.remove_container.called
    remove_args, remove_kwargs = mock_docker_mgr.remove_container.call_args
    assert remove_kwargs.get("force") is True
    passed_count += 1
    print("✓ [12/18] ExecutionService: Container remove(force=True) verified in cleanup block")

    # -------------------------------------------------------------
    # 13. ExecutionService: Cleanup guarantee - workspace directory removed
    # -------------------------------------------------------------
    captured_workspace = []
    original_create = mock_docker_mgr.create_sandbox_container

    def intercept_create(*args, **kwargs):
        volumes = kwargs.get("extra_volumes", {})
        for host_path in volumes.keys():
            captured_workspace.append(host_path)
        return mock_container_a

    mock_docker_mgr.create_sandbox_container = intercept_create
    mock_docker_mgr.wait_for_completion.return_value = (0, False)
    mock_docker_mgr.get_container_logs.return_value = (
        "---TESTPILOT_REPORT_BEGIN---\n" + json.dumps(success_report_json) + "\n---TESTPILOT_REPORT_END---\n",
        ""
    )
    svc.execute_tests(project_id=1, project_name="Calculator", project_storage_path=temp_dir)
    mock_docker_mgr.create_sandbox_container = original_create

    assert len(captured_workspace) > 0
    workspace_path = captured_workspace[0]
    assert not os.path.exists(workspace_path), f"Workspace {workspace_path} should have been deleted"
    passed_count += 1
    print("✓ [13/18] ExecutionService: Ephemeral host workspace deleted after container lifecycle")

    # -------------------------------------------------------------
    # 14. ExecutionService: Situation F - Docker unavailable handling
    # -------------------------------------------------------------
    mock_docker_down = MagicMock()
    mock_docker_down.check_docker_availability.return_value = (False, "Docker daemon is not running")
    svc_down = PytestExecutionService(docker_manager=mock_docker_down)

    resp_down = svc_down.execute_tests(project_id=1, project_name="Calculator", project_storage_path=temp_dir)
    assert resp_down.status == "infrastructure_error"
    assert resp_down.exit_code == -1
    assert "Docker is not available" in (resp_down.error_message or "")
    passed_count += 1
    print("✓ [14/18] ExecutionService: Situation F - Handled Docker daemon unavailable gracefully")

    # -------------------------------------------------------------
    # Database and API Integration Tests
    # -------------------------------------------------------------
    db = SessionLocal()

    # Create two test users
    user_a = db.query(User).filter(User.username == "day11_user_a").first()
    if not user_a:
        user_a = User(
            username="day11_user_a",
            email="day11_a@testpilot.local",
            hashed_password=hash_password("Secret123!")
        )
        db.add(user_a)
        db.commit()
        db.refresh(user_a)

    user_b = db.query(User).filter(User.username == "day11_user_b").first()
    if not user_b:
        user_b = User(
            username="day11_user_b",
            email="day11_b@testpilot.local",
            hashed_password=hash_password("Secret123!")
        )
        db.add(user_b)
        db.commit()
        db.refresh(user_b)

    # Create project owned by User A
    proj_a = db.query(Project).filter(Project.name == "Day11_Project_A").first()
    if not proj_a:
        proj_a = Project(
            name="Day11_Project_A",
            description="Day 11 test project",
            language="Python",
            user_id=user_a.id,
            validation_status="Validated",
            storage_path=temp_dir
        )
        db.add(proj_a)
        db.commit()
        db.refresh(proj_a)
    else:
        proj_a.storage_path = temp_dir
        proj_a.status = "Active"
        db.commit()

    token_a = create_access_token(data={"sub": user_a.username})
    token_b = create_access_token(data={"sub": user_b.username})

    client = TestClient(app)

    # -------------------------------------------------------------
    # 15. API: 401 Unauthorized when unauthenticated
    # -------------------------------------------------------------
    res_unauth = client.post(f"/api/projects/{proj_a.id}/run-tests")
    assert res_unauth.status_code == 401
    passed_count += 1
    print("✓ [15/18] API: Rejected unauthenticated test run request with HTTP 401")

    # -------------------------------------------------------------
    # 16. API: 403 Forbidden when accessing another user's project
    # -------------------------------------------------------------
    res_forbidden = client.post(
        f"/api/projects/{proj_a.id}/run-tests",
        headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res_forbidden.status_code == 403
    assert "permission" in res_forbidden.json().get("detail", "").lower()
    passed_count += 1
    print("✓ [16/18] API: Rejected unauthorized access to another user's project with HTTP 403")

    # -------------------------------------------------------------
    # 17. API: 404 Not Found for non-existent project
    # -------------------------------------------------------------
    res_notfound = client.post(
        "/api/projects/999999/run-tests",
        headers={"Authorization": f"Bearer {token_a}"}
    )
    assert res_notfound.status_code == 404
    passed_count += 1
    print("✓ [17/18] API: Returned HTTP 404 for non-existent project ID")

    # -------------------------------------------------------------
    # 18. API: 200 OK and DB status updated to 'Tested'
    # -------------------------------------------------------------
    # Mock execution_service.run_project_tests on the API endpoint
    mock_api_resp = TestExecutionResponse(
        project_id=proj_a.id,
        project_name=proj_a.name,
        status="completed",
        exit_code=0,
        summary={"total": 2, "passed": 2, "failed": 0, "skipped": 0, "errors": 0},
        total_tests=2,
        passed_tests=2,
        failed_tests=0,
        skipped_tests=0,
        error_tests=0,
        duration_seconds=0.15,
        tests=[
            TestCaseResult(
                nodeid="tests/test_calc.py::test_add",
                name="test_add",
                file="tests/test_calc.py",
                outcome="passed",
                duration_seconds=0.07
            ),
            TestCaseResult(
                nodeid="tests/test_calc.py::test_sub",
                name="test_sub",
                file="tests/test_calc.py",
                outcome="passed",
                duration_seconds=0.08
            )
        ],
        test_cases=[
            TestCaseResult(
                nodeid="tests/test_calc.py::test_add",
                name="test_add",
                file="tests/test_calc.py",
                outcome="passed",
                duration_seconds=0.07
            ),
            TestCaseResult(
                nodeid="tests/test_calc.py::test_sub",
                name="test_sub",
                file="tests/test_calc.py",
                outcome="passed",
                duration_seconds=0.08
            )
        ],
        stdout="tests/test_calc.py .. [100%]\n2 passed in 0.15s",
        stderr="",
        executed_at="2026-11-30T12:00:00"
    )

    with patch("app.api.projects.execution_service.run_project_tests", return_value=mock_api_resp):
        res_ok = client.post(
            f"/api/projects/{proj_a.id}/run-tests",
            headers={"Authorization": f"Bearer {token_a}"}
        )

    assert res_ok.status_code == 200, f"Expected 200, got {res_ok.status_code}: {res_ok.text}"
    data = res_ok.json()
    assert data["project_id"] == proj_a.id
    assert data["status"] == "completed"
    assert data["summary"]["passed"] == 2
    assert len(data["tests"]) == 2
    assert data["execution_id"] is not None

    # Verify SQLite DB status updated to "Tested"
    db.refresh(proj_a)
    assert proj_a.status == "Tested", f"Expected project.status == 'Tested', got {proj_a.status}"
    passed_count += 1
    print("✓ [18/18] API: Successfully executed test suite with HTTP 200 and updated DB status to 'Tested'")

    # Cleanup temp fixture
    shutil.rmtree(temp_dir, ignore_errors=True)
    db.close()

    print("=" * 70)
    print(f"RESULTS: {passed_count}/{total_tests} Day 11 Pytest Execution Engine tests passed (100%)")
    print("=" * 70)
    return passed_count == total_tests


if __name__ == "__main__":
    success = run_all_execution_tests()
    if not success:
        exit(1)
