"""
TestPilot Day 13: Test Execution History & Database Integration Test Suite

Covers:
Database (Tests 1-6):
1. Creating a TestExecution record
2. Creating TestCaseResultRecord items
3. Execution-to-Project relationship
4. Execution-to-User relationship
5. Execution-to-TestCaseResultRecord relationship
6. SQLite persistence across fresh SessionLocal() sessions

API (Tests 7-14):
7. Listing execution history with project statistics
8. Predictable page & page_size pagination (items, total, total_pages)
9. Stable latest-first sorting (created_at DESC, id DESC)
10. Getting specific execution details
11. Rejecting unauthenticated requests (401)
12. Rejecting access to another user's project (403)
13. Rejecting an execution ID belonging to a different project (404)
14. Handling nonexistent execution IDs (404)

Execution Workflow (Tests 15-20):
15. Saving successful execution results
16. Saving failed test results
17. Saving skipped test results
18. Saving timed_out execution status
19. Saving infrastructure_error execution status
20. Handling unexpected execution exceptions cleanly (running -> failed)
"""
import os
import tempfile
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.test_execution import TestExecution, TestCaseResultRecord
from app.core.security import hash_password, create_access_token
from app.schemas.execution import TestCaseResult, TestExecutionResponse, TestSummary


def _make_mock_resp(project_id: int, project_name: str, status: str, passed=0, failed=0, skipped=0, exit_code=0, err=None):
    cases = []
    for i in range(passed):
        cases.append(TestCaseResult(nodeid=f"tests/t.py::test_p_{i}", name=f"test_p_{i}", file="tests/t.py", outcome="passed", duration_seconds=0.05))
    for i in range(failed):
        cases.append(TestCaseResult(nodeid=f"tests/t.py::test_f_{i}", name=f"test_f_{i}", file="tests/t.py", outcome="failed", duration_seconds=0.05, failure_message="AssertionError", traceback="assert 1 == 2"))
    for i in range(skipped):
        cases.append(TestCaseResult(nodeid=f"tests/t.py::test_s_{i}", name=f"test_s_{i}", file="tests/t.py", outcome="skipped", duration_seconds=0.01))
    total = passed + failed + skipped
    return TestExecutionResponse(
        project_id=project_id,
        project_name=project_name,
        status=status,
        summary=TestSummary(total=total, passed=passed, failed=failed, skipped=skipped, errors=0),
        total_tests=total,
        passed_tests=passed,
        failed_tests=failed,
        skipped_tests=skipped,
        duration_seconds=0.2,
        exit_code=exit_code,
        tests=cases,
        test_cases=cases,
        error_message=err,
    )


def run_all_day13_tests():
    print("=" * 72)
    print("TESTPILOT DAY 13: EXECUTION HISTORY & DATABASE INTEGRATION SUITE")
    print("=" * 72)

    passed_count = 0
    total_tests = 20

    db = SessionLocal()
    temp_dir = tempfile.mkdtemp(prefix="testpilot_day13_")

    user_a = db.query(User).filter(User.username == "day13_user_a").first()
    if not user_a:
        user_a = User(username="day13_user_a", email="day13_a@testpilot.local", hashed_password=hash_password("Secret123!"))
        db.add(user_a)
        db.commit()
        db.refresh(user_a)

    user_b = db.query(User).filter(User.username == "day13_user_b").first()
    if not user_b:
        user_b = User(username="day13_user_b", email="day13_b@testpilot.local", hashed_password=hash_password("Secret123!"))
        db.add(user_b)
        db.commit()
        db.refresh(user_b)

    proj_a = Project(name="Day13_Proj_A", description="A", language="Python", user_id=user_a.id, validation_status="Valid", storage_path=temp_dir)
    proj_a2 = Project(name="Day13_Proj_A2", description="A2", language="Python", user_id=user_a.id, validation_status="Valid", storage_path=temp_dir)
    db.add_all([proj_a, proj_a2])
    db.commit()
    db.refresh(proj_a)
    db.refresh(proj_a2)

    # ------------------------------------------------------------------
    # Database Tests (1-6)
    # ------------------------------------------------------------------
    # 1. Creating an execution record
    exec_rec = TestExecution(
        project_id=proj_a.id,
        user_id=user_a.id,
        status="completed",
        total_tests=2,
        passed_tests=1,
        failed_tests=1,
        duration_seconds=0.33,
        exit_code=1,
    )
    db.add(exec_rec)
    db.commit()
    db.refresh(exec_rec)
    assert exec_rec.id is not None
    passed_count += 1
    print("✓ [01/20] DB: Created TestExecution record successfully")

    # 2. Creating individual test results
    tc1 = TestCaseResultRecord(execution_id=exec_rec.id, nodeid="tests/t.py::test_1", name="test_1", file="tests/t.py", outcome="passed", duration_seconds=0.1)
    tc2 = TestCaseResultRecord(execution_id=exec_rec.id, nodeid="tests/t.py::test_2", name="test_2", file="tests/t.py", outcome="failed", duration_seconds=0.23, failure_message="assert False")
    db.add_all([tc1, tc2])
    db.commit()
    passed_count += 1
    print("✓ [02/20] DB: Created TestCaseResultRecord rows linked to execution")

    # 3. Execution-to-Project relationship
    assert exec_rec.project.id == proj_a.id
    assert len(proj_a.executions) >= 1
    passed_count += 1
    print("✓ [03/20] DB: Verified bidirectional Execution <-> Project relationship")

    # 4. Execution-to-User relationship
    assert exec_rec.user.id == user_a.id
    assert any(e.id == exec_rec.id for e in user_a.executions)
    passed_count += 1
    print("✓ [04/20] DB: Verified bidirectional Execution <-> User relationship")

    # 5. Execution-to-TestCaseResult relationship
    db.refresh(exec_rec)
    assert len(exec_rec.test_cases) == 2
    assert exec_rec.test_cases[1].failure_message == "assert False"
    passed_count += 1
    print("✓ [05/20] DB: Verified Execution -> TestCaseResultRecord relationship")

    # 6. Persistence across fresh session
    saved_exec_id = exec_rec.id
    proj_a_id = proj_a.id
    proj_a2_id = proj_a2.id
    user_a_id = user_a.id
    user_a_name = user_a.username
    user_b_name = user_b.username
    db.close()
    db2 = SessionLocal()
    persisted = db2.query(TestExecution).filter(TestExecution.id == saved_exec_id).first()
    assert persisted is not None and len(persisted.test_cases) == 2
    passed_count += 1
    print("✓ [06/20] DB: Verified SQLite persistence across fresh SessionLocal()")

    # Seed extra execution for proj_a2 (for cross-project isolation test) and 11 more runs on proj_a (for pagination)
    other_proj_exec = TestExecution(project_id=proj_a2_id, user_id=user_a_id, status="completed", total_tests=1, passed_tests=1, duration_seconds=0.1, exit_code=0)
    db2.add(other_proj_exec)
    base_time = datetime.now(timezone.utc)
    for i in range(11):
        db2.add(
            TestExecution(
                project_id=proj_a_id,
                user_id=user_a_id,
                status="completed",
                total_tests=1,
                passed_tests=1,
                duration_seconds=0.1,
                exit_code=0,
                created_at=base_time + timedelta(seconds=i + 1),
            )
        )
    db2.commit()
    db2.refresh(other_proj_exec)

    # ------------------------------------------------------------------
    # API Tests (7-14)
    # ------------------------------------------------------------------
    token_a = create_access_token(data={"sub": user_a_name})
    token_b = create_access_token(data={"sub": user_b_name})
    client = TestClient(app)

    # 7 & 8. Listing execution history + page/page_size pagination
    res_p1 = client.get(f"/api/projects/{proj_a_id}/executions?page=1&page_size=5", headers={"Authorization": f"Bearer {token_a}"})
    assert res_p1.status_code == 200
    d1 = res_p1.json()
    assert d1["total"] == 12
    assert d1["page"] == 1 and d1["page_size"] == 5 and d1["total_pages"] == 3
    assert len(d1["items"]) == 5
    assert d1["statistics"]["total_executions"] == 12
    assert d1["statistics"]["successful_executions"] == 11
    assert d1["statistics"]["executions_with_failed_tests"] == 1
    passed_count += 1
    print("✓ [07/20] API: Listed execution history with accurate project statistics")

    res_p3 = client.get(f"/api/projects/{proj_a_id}/executions?page=3&page_size=5", headers={"Authorization": f"Bearer {token_a}"})
    assert res_p3.status_code == 200 and len(res_p3.json()["items"]) == 2
    passed_count += 1
    print("✓ [08/20] API: Verified page/page_size pagination (page 3 of 3 has 2 items)")

    # 9. Sorting (latest first)
    items_p1 = d1["items"]
    assert items_p1[0]["execution_id"] > items_p1[1]["execution_id"]
    passed_count += 1
    print("✓ [09/20] API: Verified latest-first sorting (created_at DESC, id DESC)")

    # 10. Getting specific execution details
    res_det = client.get(f"/api/projects/{proj_a_id}/executions/{saved_exec_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert res_det.status_code == 200 and len(res_det.json()["tests"]) == 2
    passed_count += 1
    print("✓ [10/20] API: Retrieved specific execution details with test cases")

    # 11. Rejecting unauthenticated requests
    assert client.get(f"/api/projects/{proj_a_id}/executions").status_code == 401
    passed_count += 1
    print("✓ [11/20] API: Rejected unauthenticated history request with HTTP 401")

    # 12. Rejecting access to another user's project
    assert client.get(f"/api/projects/{proj_a_id}/executions", headers={"Authorization": f"Bearer {token_b}"}).status_code == 403
    passed_count += 1
    print("✓ [12/20] API: Rejected cross-user history access with HTTP 403")

    # 13. Rejecting execution belonging to another project
    assert client.get(f"/api/projects/{proj_a_id}/executions/{other_proj_exec.id}", headers={"Authorization": f"Bearer {token_a}"}).status_code == 404
    passed_count += 1
    print("✓ [13/20] API: Rejected execution belonging to another project with HTTP 404")

    # 14. Nonexistent execution ID
    assert client.get(f"/api/projects/{proj_a_id}/executions/999999", headers={"Authorization": f"Bearer {token_a}"}).status_code == 404
    passed_count += 1
    print("✓ [14/20] API: Returned HTTP 404 for nonexistent execution ID")

    # ------------------------------------------------------------------
    # Execution Workflow Storage Tests (15-20)
    # ------------------------------------------------------------------
    # 15. Saving successful results
    with patch("app.api.projects.execution_service.run_project_tests", return_value=_make_mock_resp(proj_a_id, "Day13_Proj_A", "completed", passed=3)):
        r15 = client.post(f"/api/projects/{proj_a_id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
        assert r15.status_code == 200 and r15.json()["status"] == "completed" and r15.json()["summary"]["passed"] == 3
    passed_count += 1
    print("✓ [15/20] Workflow: Saved successful execution results")

    # 16. Saving failed test results
    with patch("app.api.projects.execution_service.run_project_tests", return_value=_make_mock_resp(proj_a_id, "Day13_Proj_A", "completed", passed=1, failed=1, exit_code=1)):
        r16 = client.post(f"/api/projects/{proj_a_id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
        assert r16.status_code == 200 and r16.json()["summary"]["failed"] == 1
    passed_count += 1
    print("✓ [16/20] Workflow: Saved failed test results")

    # 17. Saving skipped test results
    with patch("app.api.projects.execution_service.run_project_tests", return_value=_make_mock_resp(proj_a_id, "Day13_Proj_A", "completed", passed=1, skipped=2)):
        r17 = client.post(f"/api/projects/{proj_a_id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
        assert r17.status_code == 200 and r17.json()["summary"]["skipped"] == 2
    passed_count += 1
    print("✓ [17/20] Workflow: Saved skipped test results")

    # 18. Saving timeout status
    with patch("app.api.projects.execution_service.run_project_tests", return_value=_make_mock_resp(proj_a_id, "Day13_Proj_A", "timed_out", exit_code=124, err="Timeout")):
        r18 = client.post(f"/api/projects/{proj_a_id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
        assert r18.status_code == 200 and r18.json()["status"] == "timed_out"
    passed_count += 1
    print("✓ [18/20] Workflow: Saved timed_out execution status")

    # 19. Saving infrastructure_error status
    with patch("app.api.projects.execution_service.run_project_tests", return_value=_make_mock_resp(proj_a_id, "Day13_Proj_A", "infrastructure_error", exit_code=-1, err="Docker offline")):
        r19 = client.post(f"/api/projects/{proj_a_id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
        assert r19.status_code == 200 and r19.json()["status"] == "infrastructure_error"
    passed_count += 1
    print("✓ [19/20] Workflow: Saved infrastructure_error execution status")

    # 20. Handling unexpected execution exception cleanly (running -> failed)
    with patch("app.api.projects.execution_service.run_project_tests", side_effect=RuntimeError("Simulated unexpected crash")):
        r20 = client.post(f"/api/projects/{proj_a_id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
        assert r20.status_code == 200
        d20 = r20.json()
        assert d20["status"] == "failed"
        assert "RuntimeError" in (d20["error_message"] or "")
        # Verify persisted in DB as 'failed' (not stuck in 'running')
        saved_crash = db2.query(TestExecution).filter(TestExecution.id == int(d20["execution_id"])).first()
        assert saved_crash is not None and saved_crash.status == "failed"
    passed_count += 1
    print("✓ [20/20] Workflow: Handled unexpected execution exception cleanly (running -> failed)")

    # Cleanup test projects & temp dir
    for p_id in (proj_a_id, proj_a2_id):
        p_obj = db2.query(Project).filter(Project.id == p_id).first()
        if p_obj:
            db2.delete(p_obj)
    db2.commit()
    db2.close()
    os.rmdir(temp_dir)

    print("=" * 72)
    print(f"RESULTS: {passed_count}/{total_tests} Day 13 Execution History tests passed (100%)")
    print("=" * 72)
    return passed_count == total_tests


if __name__ == "__main__":
    ok = run_all_day13_tests()
    if not ok:
        exit(1)
