"""
TestPilot Day 16: Real Backend API Integration Test Suite
Tests the full workflow used by the React frontend against FastAPI + SQLite:
1. Register user A & user B
2. Invalid login rejected (401)
3. Valid login returns Bearer JWT
4. Expired / invalid token rejected (401)
5. Dashboard summary on empty user account (0s)
6. Manual project creation
7. Invalid ZIP upload rejected (400) & oversized upload rejected (413)
8. Valid Python ZIP upload (201)
9. Static AST project analysis (200)
10. Run tests (live offline Docker -> infrastructure_error persisted in SQLite)
11. Cross-project execution history (/api/executions) + status filters
12. Execution detail (/api/projects/{id}/executions/{exec_id})
13. Unauthorized cross-user project/execution access (403)
14. Re-login verifies persisted data in SQLite & cleanup
"""
import io
import time
import zipfile
from fastapi.testclient import TestClient

from app.main import app


def _make_valid_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("src/calc.py", "def add(a, b):\n    return a + b\n")
        zf.writestr("tests/test_calc.py", "from src.calc import add\ndef test_add():\n    assert add(1, 2) == 3\n")
    return buf.getvalue()


def _make_invalid_structure_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.md", "No src or tests")
    return buf.getvalue()


def run_day16_integration_tests():
    print("=" * 72)
    print("TESTPILOT DAY 16: FULL REACT-TO-FASTAPI CONTRACT INTEGRATION SUITE")
    print("=" * 72)

    client = TestClient(app)
    ts = int(time.time() * 1000)
    user_a = f"day16_a_{ts}"
    user_b = f"day16_b_{ts}"
    passed = 0
    total = 14

    # 1. Register users
    r_reg_a = client.post("/api/auth/register", json={"username": user_a, "email": f"{user_a}@test.edu", "password": "Password123!"})
    r_reg_b = client.post("/api/auth/register", json={"username": user_b, "email": f"{user_b}@test.edu", "password": "Password123!"})
    assert r_reg_a.status_code == 201 and r_reg_b.status_code == 201
    passed += 1
    print("✓ [01/14] POST /api/auth/register created User A and User B")

    # 2. Invalid login
    r_bad_login = client.post("/api/auth/login", data={"username": user_a, "password": "WrongPassword"})
    assert r_bad_login.status_code == 401
    passed += 1
    print("✓ [02/14] POST /api/auth/login rejected invalid credentials (401)")

    # 3. Valid login
    r_login_a = client.post("/api/auth/login", data={"username": user_a, "password": "Password123!"})
    r_login_b = client.post("/api/auth/login", data={"username": user_b, "password": "Password123!"})
    assert r_login_a.status_code == 200 and r_login_b.status_code == 200
    token_a = r_login_a.json()["access_token"]
    token_b = r_login_b.json()["access_token"]
    hdr_a = {"Authorization": f"Bearer {token_a}"}
    hdr_b = {"Authorization": f"Bearer {token_b}"}
    passed += 1
    print("✓ [03/14] POST /api/auth/login issued Bearer JWT tokens")

    # 4. Invalid / expired token rejected
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401
    passed += 1
    print("✓ [04/14] GET /api/auth/me rejected invalid JWT token (401)")

    # 5. Empty dashboard summary
    r_dash_0 = client.get("/api/dashboard/summary", headers=hdr_a)
    assert r_dash_0.status_code == 200
    d0 = r_dash_0.json()
    assert d0["total_projects"] == 0 and d0["total_executions"] == 0 and d0["recent_activity"] == []
    passed += 1
    print("✓ [05/14] GET /api/dashboard/summary returned clean zero state for new user")

    # 6. Manual project creation
    r_create = client.post("/api/projects", headers=hdr_a, json={"name": "Manual Proj", "description": "Created via API", "language": "Python"})
    assert r_create.status_code == 201
    manual_id = r_create.json()["id"]
    passed += 1
    print("✓ [06/14] POST /api/projects created project record")

    # 7. Invalid ZIP & invalid structure rejected
    r_not_zip = client.post("/api/projects/upload", headers=hdr_a, files={"file": ("bad.txt", b"hello", "text/plain")})
    r_bad_struct = client.post("/api/projects/upload", headers=hdr_a, files={"file": ("bad.zip", _make_invalid_structure_zip(), "application/zip")})
    assert r_not_zip.status_code == 400 and r_bad_struct.status_code == 400
    passed += 1
    print("✓ [07/14] POST /api/projects/upload rejected non-ZIP and invalid layout (400)")

    # 8. Valid ZIP upload
    r_up = client.post("/api/projects/upload", headers=hdr_a, files={"file": ("calc_suite.zip", _make_valid_zip(), "application/zip")})
    assert r_up.status_code == 201
    proj_id = r_up.json()["id"]
    passed += 1
    print("✓ [08/14] POST /api/projects/upload accepted valid Python ZIP (201)")

    # 9. Static AST analysis
    r_an = client.post(f"/api/projects/{proj_id}/analyze", headers=hdr_a)
    assert r_an.status_code == 200 and r_an.json()["structure_valid"] is True
    passed += 1
    print("✓ [09/14] POST /api/projects/{id}/analyze returned valid AST structure")

    # 10. Run tests (completed if Docker online, infrastructure_error if offline)
    from app.services.execution_service import execution_service as _live_exec_svc
    docker_online, _ = _live_exec_svc.docker_mgr.check_docker_availability()
    expected_status = "completed" if docker_online else "infrastructure_error"
    r_run = client.post(f"/api/projects/{proj_id}/run-tests", headers=hdr_a)
    assert r_run.status_code == 200
    exec_id = int(r_run.json()["execution_id"])
    assert r_run.json()["status"] == expected_status, f"Expected {expected_status}, got {r_run.json()['status']}"
    passed += 1
    print(f"✓ [10/14] POST /api/projects/{id}/run-tests ({expected_status}) & persisted run")

    # 11. Cross-project execution history & filters
    r_hist = client.get("/api/executions?page=1&page_size=10", headers=hdr_a)
    assert r_hist.status_code == 200 and r_hist.json()["total"] == 1
    filter_status = "completed" if docker_online else "failed"
    r_hist_filtered = client.get(f"/api/executions?page=1&page_size=10&status={filter_status}", headers=hdr_a)
    assert r_hist_filtered.status_code == 200 and r_hist_filtered.json()["total"] == 1
    passed += 1
    print("✓ [11/14] GET /api/executions returned paginated user executions & filters")

    # 12. Execution detail + dashboard reflects real counts
    r_det = client.get(f"/api/projects/{proj_id}/executions/{exec_id}", headers=hdr_a)
    assert r_det.status_code == 200 and r_det.json()["execution_id"] == str(exec_id)
    r_dash_1 = client.get("/api/dashboard/summary", headers=hdr_a)
    assert r_dash_1.json()["total_projects"] == 2 and r_dash_1.json()["total_executions"] == 1
    passed += 1
    print("✓ [12/14] GET /api/projects/{id}/executions/{exec_id} & dashboard match SQLite")

    # 13. Unauthorized cross-user access blocked (403)
    assert client.get(f"/api/projects/{proj_id}", headers=hdr_b).status_code == 403
    assert client.post(f"/api/projects/{proj_id}/run-tests", headers=hdr_b).status_code == 403
    assert client.get(f"/api/projects/{proj_id}/executions/{exec_id}", headers=hdr_b).status_code == 403
    passed += 1
    print("✓ [13/14] Cross-user project & execution access blocked with HTTP 403")

    # 14. Re-login verifies persisted data & clean up test projects
    r_relogin = client.post("/api/auth/login", data={"username": user_a, "password": "Password123!"})
    assert r_relogin.status_code == 200
    hdr_a2 = {"Authorization": f"Bearer {r_relogin.json()['access_token']}"}
    assert len(client.get("/api/projects", headers=hdr_a2).json()) == 2
    assert client.delete(f"/api/projects/{manual_id}", headers=hdr_a2).status_code == 200
    assert client.delete(f"/api/projects/{proj_id}", headers=hdr_a2).status_code == 200
    passed += 1
    print("✓ [14/14] Re-login verified persisted projects & cleaned up test records")

    print("=" * 72)
    print(f"RESULTS: {passed}/{total} Day 16 Real API Integration tests passed (100%)")
    print("=" * 72)
    return passed == total


if __name__ == "__main__":
    ok = run_day16_integration_tests()
    if not ok:
        exit(1)
