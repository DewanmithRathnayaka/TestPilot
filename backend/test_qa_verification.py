"""
TestPilot Day 14: QA Verification & Reliability Test Suite
Runs controlled fixtures from backend/test_fixtures/ through the actual TestPilot
validation, AST analysis, ZIP upload, execution service (with mocked Docker SDK),
result parser, SQLite execution history, and API authorization pipeline.
"""
import io
import json
import os
import zipfile
from pathlib import Path
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.test_execution import TestExecution
from app.core.security import hash_password, create_access_token
from app.services.execution_service import ExecutionService
from app.services.project_analyzer import analyze_extracted_project
from app.services.result_parser import SENTINEL_BEGIN, SENTINEL_END

FIXTURES_DIR = Path(__file__).resolve().parent / "test_fixtures"


def _zip_directory(folder: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in folder.rglob("*"):
            if p.is_file():
                zf.write(p, arcname=str(p.relative_to(folder)).replace("\\", "/"))
    return buf.getvalue()


def _wrap(report: dict) -> str:
    return f"pytest session\n{SENTINEL_BEGIN}\n{json.dumps(report)}\n{SENTINEL_END}\n"


def run_qa_verification():
    print("=" * 72)
    print("TESTPILOT DAY 14: QA VERIFICATION & RELIABILITY SUITE")
    print("=" * 72)

    passed = 0
    total = 15

    db = SessionLocal()
    user_a = db.query(User).filter(User.username == "day14_qa_a").first()
    if not user_a:
        user_a = User(username="day14_qa_a", email="day14_a@testpilot.local", hashed_password=hash_password("Secret123!"))
        db.add(user_a)
        db.commit()
        db.refresh(user_a)

    user_b = db.query(User).filter(User.username == "day14_qa_b").first()
    if not user_b:
        user_b = User(username="day14_qa_b", email="day14_b@testpilot.local", hashed_password=hash_password("Secret123!"))
        db.add(user_b)
        db.commit()
        db.refresh(user_b)

    token_a = create_access_token(data={"sub": user_a.username})
    token_b = create_access_token(data={"sub": user_b.username})
    client = TestClient(app)

    # 1. E2E Upload + AST Analysis of fixture_pass
    zip_pass = _zip_directory(FIXTURES_DIR / "fixture_pass")
    up_res = client.post(
        "/api/projects/upload",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("fixture_pass.zip", zip_pass, "application/zip")},
    )
    assert up_res.status_code == 201, up_res.text
    proj_id = up_res.json()["id"]
    an_res = client.post(f"/api/projects/{proj_id}/analyze", headers={"Authorization": f"Bearer {token_a}"})
    assert an_res.status_code == 200 and an_res.json()["structure_valid"] is True
    passed += 1
    print("✓ [01/15] E2E Upload & AST Analysis: fixture_pass validated cleanly")

    # 2. Invalid project layout rejected before execution (HTTP 400)
    zip_invalid = _zip_directory(FIXTURES_DIR / "fixture_invalid_layout")
    inv_res = client.post(
        "/api/projects/upload",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("fixture_invalid.zip", zip_invalid, "application/zip")},
    )
    assert inv_res.status_code == 400
    passed += 1
    print("✓ [02/15] Negative Upload: fixture_invalid_layout rejected with HTTP 400")

    # 3. Fixture with no test_*.py files rejected by ExecutionService
    mock_mgr = MagicMock()
    mock_mgr.check_docker_availability.return_value = (True, "Ready")
    mock_mgr.check_image_exists.return_value = True
    svc = ExecutionService(docker_mgr=mock_mgr)
    r_no_tests = svc.run_project_tests(1, "NoTests", str(FIXTURES_DIR / "fixture_no_tests"))
    assert r_no_tests.status == "failed" and "no Pytest test files" in (r_no_tests.error_message or "")
    passed += 1
    print("✓ [03/15] ExecutionService: fixture_no_tests rejected safely before container start")

    # 4. Static AST analysis detects Python syntax error in fixture_syntax_error
    ast_syn = analyze_extracted_project(
        FIXTURES_DIR / "fixture_syntax_error",
        project_id=999,
        project_name="SyntaxErr",
    )
    assert ast_syn.syntax_error_count >= 1
    passed += 1
    print("✓ [04/15] AST Analyzer: fixture_syntax_error detected syntax error statically")

    # 5. Fixture pass (mocked Docker container output)
    mock_mgr.create_sandbox_container.return_value = MagicMock(id="qa_pass_1")
    mock_mgr.wait_for_completion.return_value = (0, False)
    mock_mgr.get_container_logs.return_value = (
        _wrap({"duration": 0.12, "tests": [{"nodeid": "tests/test_calc.py::test_add", "outcome": "passed"}, {"nodeid": "tests/test_calc.py::test_subtract", "outcome": "passed"}]}),
        "",
    )
    r_pass = svc.run_project_tests(proj_id, "Pass", str(FIXTURES_DIR / "fixture_pass"))
    assert r_pass.status == "completed" and r_pass.summary.passed == 2 and r_pass.summary.failed == 0
    passed += 1
    print("✓ [05/15] ExecutionService (Mocked Docker): fixture_pass -> completed, 2/2 passed")

    # 6. Fixture fail (mocked Docker container output)
    mock_mgr.wait_for_completion.return_value = (1, False)
    mock_mgr.get_container_logs.return_value = (
        _wrap({"duration": 0.15, "tests": [{"nodeid": "tests/test_calc.py::test_add_passes", "outcome": "passed"}, {"nodeid": "tests/test_calc.py::test_subtract_fails", "outcome": "failed", "call": {"crash": {"message": "AssertionError: 6 != 999"}}}]}),
        "",
    )
    r_fail = svc.run_project_tests(proj_id, "Fail", str(FIXTURES_DIR / "fixture_fail"))
    assert r_fail.status == "completed" and r_fail.summary.failed == 1 and r_fail.summary.passed == 1
    passed += 1
    print("✓ [06/15] ExecutionService (Mocked Docker): fixture_fail -> completed, 1 failed recorded")

    # 7. Fixture skip (mocked Docker container output)
    mock_mgr.wait_for_completion.return_value = (0, False)
    mock_mgr.get_container_logs.return_value = (
        _wrap({"duration": 0.1, "tests": [{"nodeid": "tests/test_skip.py::test_ready", "outcome": "passed"}, {"nodeid": "tests/test_skip.py::test_skipped", "outcome": "skipped"}]}),
        "",
    )
    r_skip = svc.run_project_tests(proj_id, "Skip", str(FIXTURES_DIR / "fixture_skip"))
    assert r_skip.status == "completed" and r_skip.summary.skipped == 1 and r_skip.summary.passed == 1
    passed += 1
    print("✓ [07/15] ExecutionService (Mocked Docker): fixture_skip -> completed, 1 skipped recorded")

    # 8. Missing import / collection error (exit code 2)
    mock_mgr.wait_for_completion.return_value = (2, False)
    mock_mgr.get_container_logs.return_value = (
        _wrap({"duration": 0.05, "collectors": [{"nodeid": "tests/test_import.py", "outcome": "failed", "longrepr": "ModuleNotFoundError: No module named 'nonexistent_package_xyz_123'"}], "tests": []}),
        "",
    )
    r_imp = svc.run_project_tests(proj_id, "ImportErr", str(FIXTURES_DIR / "fixture_missing_import"))
    assert r_imp.status == "failed" and r_imp.exit_code == 2 and r_imp.summary.errors == 1
    passed += 1
    print("✓ [08/15] ExecutionService (Mocked Docker): fixture_missing_import -> failed, exit_code=2")

    # 9. Infinite loop timeout (mocked watchdog)
    mock_mgr.wait_for_completion.return_value = (-1, True)
    mock_mgr.get_container_logs.return_value = ("", "Timed out")
    r_to = svc.run_project_tests(proj_id, "Timeout", str(FIXTURES_DIR / "fixture_infinite_loop"))
    assert r_to.status == "timed_out" and r_to.exit_code == 124
    passed += 1
    print("✓ [09/15] ExecutionService (Mocked Docker): fixture_infinite_loop -> timed_out (124)")

    # 10. Runner image missing -> infrastructure_error
    mock_no_img = MagicMock()
    mock_no_img.check_docker_availability.return_value = (True, "Ready")
    mock_no_img.check_image_exists.return_value = False
    mock_no_img._config = MagicMock(runner_image="testpilot-runner:latest")
    r_img = ExecutionService(docker_mgr=mock_no_img).run_project_tests(proj_id, "NoImg", str(FIXTURES_DIR / "fixture_pass"))
    assert r_img.status == "infrastructure_error" and "not found" in (r_img.error_message or "")
    passed += 1
    print("✓ [10/15] ExecutionService: Runner image missing -> infrastructure_error")

    # 11. Container cleanup failure -> logged and retried safely
    mock_cleanup_mgr = MagicMock()
    mock_cleanup_mgr.check_docker_availability.return_value = (True, "Ready")
    mock_cleanup_mgr.check_image_exists.return_value = True
    mock_cleanup_mgr.create_sandbox_container.return_value = MagicMock(id="qa_cleanup_fail")
    mock_cleanup_mgr.wait_for_completion.return_value = (0, False)
    mock_cleanup_mgr.get_container_logs.return_value = (
        _wrap({"duration": 0.1, "tests": [{"nodeid": "tests/test_calc.py::test_add", "outcome": "passed"}]}),
        "",
    )
    mock_cleanup_mgr.remove_container.side_effect = [RuntimeError("Transient remove error"), True]
    r_clean = ExecutionService(docker_mgr=mock_cleanup_mgr).run_project_tests(proj_id, "CleanRetry", str(FIXTURES_DIR / "fixture_pass"))
    assert r_clean.status == "completed"
    assert mock_cleanup_mgr.remove_container.call_count == 2
    passed += 1
    print("✓ [11/15] ExecutionService: Container cleanup failure retried safely (2 calls)")

    # 12. Real API run-tests (completed if Docker online, infrastructure_error if offline)
    from app.services.execution_service import execution_service as _live_exec_svc
    docker_online, _ = _live_exec_svc.docker_mgr.check_docker_availability()
    expected_status = "completed" if docker_online else "infrastructure_error"
    real_run = client.post(f"/api/projects/{proj_id}/run-tests", headers={"Authorization": f"Bearer {token_a}"})
    assert real_run.status_code == 200
    run_data = real_run.json()
    assert run_data["status"] == expected_status, f"Expected {expected_status}, got {run_data['status']}"
    assert run_data["execution_id"] is not None
    passed += 1
    print(f"✓ [12/15] Live API (Docker {'online' if docker_online else 'offline'}): Recorded {expected_status} cleanly in SQLite")

    # 13. Execution history API reflects persisted run & matches DB
    hist_res = client.get(f"/api/projects/{proj_id}/executions?page=1&page_size=10", headers={"Authorization": f"Bearer {token_a}"})
    assert hist_res.status_code == 200
    assert hist_res.json()["total"] >= 1
    stat_key = "successful_executions" if docker_online else "infrastructure_error_executions"
    assert hist_res.json()["statistics"][stat_key] >= 1
    passed += 1
    print("✓ [13/15] Live API History: Persisted execution matches DB & statistics")

    # 14. Unauthorized user (User B) cannot run tests or read User A's history
    assert client.post(f"/api/projects/{proj_id}/run-tests", headers={"Authorization": f"Bearer {token_b}"}).status_code == 403
    assert client.get(f"/api/projects/{proj_id}/executions", headers={"Authorization": f"Bearer {token_b}"}).status_code == 403
    passed += 1
    print("✓ [14/15] Security: Cross-user run-tests and execution history blocked with HTTP 403")

    # 15. Clean up test project created during QA
    del_res = client.delete(f"/api/projects/{proj_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert del_res.status_code == 200
    # Verify cascade deleted TestExecution rows
    remaining_execs = db.query(TestExecution).filter(TestExecution.project_id == proj_id).count()
    assert remaining_execs == 0
    passed += 1
    print("✓ [15/15] Retention Policy: Project deletion cascaded cleanly to TestExecution rows")

    db.close()
    print("=" * 72)
    print(f"RESULTS: {passed}/{total} Day 14 QA Verification tests passed (100%)")
    print("=" * 72)
    return passed == total


if __name__ == "__main__":
    ok = run_qa_verification()
    if not ok:
        exit(1)
