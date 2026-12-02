"""
TestPilot Day 12: Result Processing, Structured Reporting & Execution History Suite

Covers all 15 required parser scenarios (using controlled mocked report fixtures):
1. All tests passing
2. One failed test
3. Multiple failed tests
4. Skipped tests
5. Test collection errors
6. Invalid Python syntax during collection
7. Empty test suite (exit code 5)
8. Timeout (timed_out)
9. Docker infrastructure failure (infrastructure_error)
10. Missing report
11. Malformed JSON report
12. Oversized report (> 2 MB)
13. Inconsistent summary counts (recomputed from individual tests)
14. Unexpected test status normalization
15. Missing traceback information

Plus SQLite execution history persistence & API integration tests:
16. Execution history persisted on POST /run-tests
17. GET /api/projects/{id}/executions returns latest-first paginated history
18. GET /api/projects/{id}/executions/{exec_id} returns full structured result
19. Ownership (403) & Not Found (404) & Unauthenticated (401) enforcement
20. Failure message & traceback truncation limits enforced
"""
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.test_execution import TestExecution
from app.core.security import hash_password, create_access_token
from app.schemas.execution import TestCaseResult, TestExecutionResponse, TestSummary
from app.services.result_parser import (
    MAX_FAILURE_MESSAGE_CHARS,
    MAX_REPORT_SIZE_BYTES,
    MAX_TRACEBACK_CHARS,
    SENTINEL_BEGIN,
    SENTINEL_END,
    parse_execution_result,
)


def _wrap_report(report: dict) -> str:
    return f"pytest output\n{SENTINEL_BEGIN}\n{json.dumps(report)}\n{SENTINEL_END}\n"


def run_all_result_processing_tests():
    print("=" * 72)
    print("TESTPILOT DAY 12: RESULT PROCESSING & EXECUTION HISTORY TEST SUITE")
    print("=" * 72)

    passed_count = 0
    total_tests = 20

    # 1. All tests passing
    rep1 = {
        "duration": 0.25,
        "tests": [
            {"nodeid": "tests/test_a.py::test_1", "outcome": "passed", "call": {"duration": 0.1}},
            {"nodeid": "tests/test_a.py::test_2", "outcome": "passed", "call": {"duration": 0.15}},
        ],
    }
    r1 = parse_execution_result(1, "P1", 0, _wrap_report(rep1), "", False, 0.3)
    assert r1.status == "completed"
    assert r1.summary.total == 2 and r1.summary.passed == 2 and r1.summary.failed == 0
    passed_count += 1
    print("✓ [01/20] All tests passing -> status='completed', 2/2 passed")

    # 2. One failed test (execution status MUST still be 'completed')
    rep2 = {
        "duration": 0.3,
        "tests": [
            {"nodeid": "tests/test_a.py::test_1", "outcome": "passed", "call": {"duration": 0.1}},
            {
                "nodeid": "tests/test_a.py::test_2",
                "outcome": "failed",
                "call": {
                    "duration": 0.2,
                    "crash": {"message": "AssertionError: 2 != 3"},
                    "longrepr": "assert 2 == 3",
                },
            },
        ],
    }
    r2 = parse_execution_result(1, "P1", 1, _wrap_report(rep2), "", False, 0.35)
    assert r2.status == "completed"
    assert r2.exit_code == 1
    assert r2.summary.total == 2 and r2.summary.passed == 1 and r2.summary.failed == 1
    passed_count += 1
    print("✓ [02/20] One failed test -> status='completed' (separated from test outcome), failed=1")

    # 3. Multiple failed tests
    rep3 = {
        "duration": 0.4,
        "tests": [
            {"nodeid": "tests/test_a.py::test_1", "outcome": "failed", "call": {"crash": {"message": "err1"}}},
            {"nodeid": "tests/test_a.py::test_2", "outcome": "failed", "call": {"crash": {"message": "err2"}}},
            {"nodeid": "tests/test_a.py::test_3", "outcome": "passed", "call": {"duration": 0.05}},
        ],
    }
    r3 = parse_execution_result(1, "P1", 1, _wrap_report(rep3), "", False, 0.45)
    assert r3.status == "completed"
    assert r3.summary.total == 3 and r3.summary.failed == 2 and r3.summary.passed == 1
    passed_count += 1
    print("✓ [03/20] Multiple failed tests -> status='completed', failed=2, passed=1")

    # 4. Skipped tests
    rep4 = {
        "duration": 0.1,
        "tests": [
            {"nodeid": "tests/test_a.py::test_1", "outcome": "passed"},
            {"nodeid": "tests/test_a.py::test_2", "outcome": "skipped"},
        ],
    }
    r4 = parse_execution_result(1, "P1", 0, _wrap_report(rep4), "", False, 0.15)
    assert r4.status == "completed"
    assert r4.summary.skipped == 1 and r4.summary.passed == 1 and r4.summary.total == 2
    passed_count += 1
    print("✓ [04/20] Skipped tests -> status='completed', skipped=1, passed=1")

    # 5. Test collection errors
    rep5 = {
        "duration": 0.05,
        "collectors": [
            {
                "nodeid": "tests/test_broken.py",
                "outcome": "failed",
                "longrepr": "ImportError: No module named 'nonexistent'",
            }
        ],
        "tests": [],
    }
    r5 = parse_execution_result(1, "P1", 2, _wrap_report(rep5), "", False, 0.1)
    assert r5.status == "failed"
    assert r5.exit_code == 2
    assert r5.summary.errors >= 1
    assert len(r5.tests) == 1 and r5.tests[0].outcome == "error"
    passed_count += 1
    print("✓ [05/20] Test collection errors -> status='failed', exit_code=2, collector error captured")

    # 6. Invalid Python syntax during collection
    rep6 = {
        "duration": 0.02,
        "collectors": [
            {
                "nodeid": "tests/test_syntax.py",
                "outcome": "failed",
                "longrepr": "SyntaxError: invalid syntax (test_syntax.py, line 4)",
            }
        ],
        "tests": [],
    }
    r6 = parse_execution_result(1, "P1", 2, _wrap_report(rep6), "", False, 0.05)
    assert r6.status == "failed"
    assert r6.summary.errors == 1
    assert "SyntaxError" in (r6.tests[0].failure_message or "")
    passed_count += 1
    print("✓ [06/20] Invalid Python syntax -> status='failed', SyntaxError captured")

    # 7. Empty test suite (Pytest exit code 5)
    rep7 = {"duration": 0.01, "tests": []}
    r7 = parse_execution_result(1, "P1", 5, _wrap_report(rep7), "", False, 0.02)
    assert r7.status == "failed"
    assert r7.exit_code == 5
    assert r7.summary.total == 0
    assert "Empty test suite" in (r7.error_message or "")
    passed_count += 1
    print("✓ [07/20] Empty test suite (exit code 5) -> status='failed', never reported as passing")

    # 8. Timeout
    r8 = parse_execution_result(1, "P1", -1, "", "Killed", True, 10.0)
    assert r8.status == "timed_out"
    assert r8.exit_code == 124
    assert r8.timed_out is True
    passed_count += 1
    print("✓ [08/20] Timeout -> status='timed_out', exit_code=124")

    # 9. Docker infrastructure failure
    r9 = parse_execution_result(
        1, "P1", None, "", "", False, 0.0,
        error_message="Docker daemon is not available: Connection refused"
    )
    assert r9.status == "infrastructure_error"
    assert r9.exit_code == -1
    assert "Docker" in (r9.error_message or "")
    passed_count += 1
    print("✓ [09/20] Docker infrastructure failure -> status='infrastructure_error'")

    # 10. Missing report
    r10 = parse_execution_result(1, "P1", 0, "No report markers or test lines", "", False, 0.1)
    assert r10.status == "failed"
    assert "missing" in (r10.error_message or "").lower()
    passed_count += 1
    print("✓ [10/20] Missing report -> status='failed' (never reports 0 tests passed)")

    # 11. Malformed JSON report
    malformed_stdout = f"{SENTINEL_BEGIN}\n{{not valid json: [\n{SENTINEL_END}\n"
    r11 = parse_execution_result(1, "P1", 0, malformed_stdout, "", False, 0.1)
    assert r11.status == "failed"
    assert "malformed" in (r11.error_message or "").lower()
    passed_count += 1
    print("✓ [11/20] Malformed JSON report -> status='failed' (detected cleanly without crash)")

    # 12. Oversized report (> 2 MB)
    huge_payload = "x" * (MAX_REPORT_SIZE_BYTES + 100)
    oversized_stdout = f"{SENTINEL_BEGIN}\n{{\"data\": \"{huge_payload}\"}}\n{SENTINEL_END}\n"
    r12 = parse_execution_result(1, "P1", 0, oversized_stdout, "", False, 0.2)
    assert r12.status == "failed"
    assert "size limit" in (r12.error_message or "").lower()
    passed_count += 1
    print("✓ [12/20] Oversized report (>2MB) -> status='failed', rejected before JSON parse")

    # 13. Inconsistent summary counts (report claims 99 passed, but tests array has 1 passed + 1 failed)
    rep13 = {
        "duration": 0.2,
        "summary": {"passed": 99, "failed": 0, "total": 99},
        "tests": [
            {"nodeid": "tests/test_a.py::test_1", "outcome": "passed"},
            {"nodeid": "tests/test_a.py::test_2", "outcome": "failed", "call": {"crash": {"message": "fail"}}},
        ],
    }
    r13 = parse_execution_result(1, "P1", 1, _wrap_report(rep13), "", False, 0.25)
    assert r13.summary.total == 2 and r13.summary.passed == 1 and r13.summary.failed == 1
    passed_count += 1
    print("✓ [13/20] Inconsistent summary counts -> recomputed accurately from individual tests (2 total)")

    # 14. Unexpected test status
    rep14 = {
        "duration": 0.1,
        "tests": [
            {"nodeid": "tests/test_a.py::test_x", "outcome": "weird_custom_status"},
            {"nodeid": "tests/test_a.py::test_xf", "outcome": "xfailed"},
        ],
    }
    r14 = parse_execution_result(1, "P1", 0, _wrap_report(rep14), "", False, 0.1)
    assert r14.tests[0].outcome == "error"
    assert r14.tests[1].outcome == "skipped"
    assert r14.summary.total == 2
    passed_count += 1
    print("✓ [14/20] Unexpected test status -> normalized safely into canonical outcomes")

    # 15. Missing traceback information on failed test
    rep15 = {
        "duration": 0.1,
        "tests": [
            {"nodeid": "tests/test_a.py::test_no_tb", "outcome": "failed", "call": {}},
        ],
    }
    r15 = parse_execution_result(1, "P1", 1, _wrap_report(rep15), "", False, 0.1)
    assert r15.tests[0].outcome == "failed"
    assert r15.tests[0].failure_message is not None
    assert r15.tests[0].traceback is None
    passed_count += 1
    print("✓ [15/20] Missing traceback information -> fallback failure_message set, no crash")

    # ------------------------------------------------------------------
    # Database Persistence & Execution History API Tests (16-20)
    # ------------------------------------------------------------------
    db = SessionLocal()
    temp_dir = tempfile.mkdtemp(prefix="testpilot_day12_")
    user_a = db.query(User).filter(User.username == "day12_user_a").first()
    if not user_a:
        user_a = User(
            username="day12_user_a",
            email="day12_a@testpilot.local",
            hashed_password=hash_password("Secret123!"),
        )
        db.add(user_a)
        db.commit()
        db.refresh(user_a)

    user_b = db.query(User).filter(User.username == "day12_user_b").first()
    if not user_b:
        user_b = User(
            username="day12_user_b",
            email="day12_b@testpilot.local",
            hashed_password=hash_password("Secret123!"),
        )
        db.add(user_b)
        db.commit()
        db.refresh(user_b)

    proj = Project(
        name="Day12_History_Proj",
        description="Day 12 history test",
        language="Python",
        user_id=user_a.id,
        validation_status="Valid",
        storage_path=temp_dir,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)

    token_a = create_access_token(data={"sub": user_a.username})
    token_b = create_access_token(data={"sub": user_b.username})
    client = TestClient(app)

    # 16 & 20. Persist two runs (including oversized traceback truncation check)
    long_tb = "T" * (MAX_TRACEBACK_CHARS + 500)
    long_msg = "M" * (MAX_FAILURE_MESSAGE_CHARS + 200)
    mock_run_1 = TestExecutionResponse(
        project_id=proj.id,
        project_name=proj.name,
        status="completed",
        summary=TestSummary(total=2, passed=1, failed=1, skipped=0, errors=0),
        total_tests=2,
        passed_tests=1,
        failed_tests=1,
        duration_seconds=0.45,
        exit_code=1,
        tests=[
            TestCaseResult(nodeid="tests/test_x.py::test_ok", name="test_ok", file="tests/test_x.py", outcome="passed", duration_seconds=0.1),
            TestCaseResult(
                nodeid="tests/test_x.py::test_fail",
                name="test_fail",
                file="tests/test_x.py",
                outcome="failed",
                duration_seconds=0.35,
                failure_message=long_msg,
                traceback=long_tb,
            ),
        ],
        test_cases=[],
    )
    mock_run_2 = TestExecutionResponse(
        project_id=proj.id,
        project_name=proj.name,
        status="completed",
        summary=TestSummary(total=2, passed=2, failed=0, skipped=0, errors=0),
        total_tests=2,
        passed_tests=2,
        failed_tests=0,
        duration_seconds=0.22,
        exit_code=0,
        tests=[
            TestCaseResult(nodeid="tests/test_x.py::test_ok", name="test_ok", file="tests/test_x.py", outcome="passed", duration_seconds=0.1),
            TestCaseResult(nodeid="tests/test_x.py::test_ok2", name="test_ok2", file="tests/test_x.py", outcome="passed", duration_seconds=0.12),
        ],
        test_cases=[],
    )

    with patch("app.api.projects.execution_service.run_project_tests", side_effect=[mock_run_1, mock_run_2]):
        res1 = client.post(f"/api/projects/{proj.id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
        res2 = client.post(f"/api/projects/{proj.id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})

    assert res1.status_code == 200 and res2.status_code == 200
    exec_id_1 = int(res1.json()["execution_id"])
    exec_id_2 = int(res2.json()["execution_id"])
    assert exec_id_2 > exec_id_1
    passed_count += 1
    print("✓ [16/20] Execution history persisted on POST /run-tests with unique execution IDs")

    # 17. GET /api/projects/{id}/executions (latest first + pagination)
    hist_res = client.get(f"/api/projects/{proj.id}/executions?skip=0&limit=1", headers={"Authorization": f"Bearer {token_a}"})
    assert hist_res.status_code == 200
    hist_data = hist_res.json()
    assert hist_data["total"] == 2
    assert len(hist_data["executions"]) == 1
    assert hist_data["executions"][0]["execution_id"] == exec_id_2  # Latest first!
    passed_count += 1
    print("✓ [17/20] GET /executions returns latest-first paginated execution history")

    # 18. GET /api/projects/{id}/executions/{exec_id}
    detail_res = client.get(f"/api/projects/{proj.id}/executions/{exec_id_1}", headers={"Authorization": f"Bearer {token_a}"})
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["execution_id"] == str(exec_id_1)
    assert detail["summary"]["failed"] == 1
    assert len(detail["tests"]) == 2
    passed_count += 1
    print("✓ [18/20] GET /executions/{id} returns full structured result & test cases")

    # 19. Auth & Ownership & 404 checks
    assert client.get(f"/api/projects/{proj.id}/executions").status_code == 401
    assert client.get(f"/api/projects/{proj.id}/executions", headers={"Authorization": f"Bearer {token_b}"}).status_code == 403
    assert client.get(f"/api/projects/{proj.id}/executions/{exec_id_1}", headers={"Authorization": f"Bearer {token_b}"}).status_code == 403
    assert client.get(f"/api/projects/{proj.id}/executions/999999", headers={"Authorization": f"Bearer {token_a}"}).status_code == 404
    passed_count += 1
    print("✓ [19/20] Execution history endpoints enforce 401, 403 ownership, and 404")

    # 20. Truncation limits enforced in DB
    failed_case = [t for t in detail["tests"] if t["outcome"] == "failed"][0]
    assert len(failed_case["failure_message"]) <= MAX_FAILURE_MESSAGE_CHARS
    assert len(failed_case["traceback"]) <= MAX_TRACEBACK_CHARS
    assert "[truncated]" in failed_case["traceback"]
    passed_count += 1
    print("✓ [20/20] Stored failure messages & tracebacks safely truncated to bounded limits")

    # Cleanup test project & temp dir
    db.delete(proj)
    db.commit()
    db.close()
    os.rmdir(temp_dir)

    print("=" * 72)
    print(f"RESULTS: {passed_count}/{total_tests} Day 12 Result Processing tests passed (100%)")
    print("=" * 72)
    return passed_count == total_tests


if __name__ == "__main__":
    ok = run_all_result_processing_tests()
    if not ok:
        exit(1)
