"""
TestPilot Day 19: Project Management, Search, Filtering, Sorting & Archival Suite

Tests:
1. Project update (PUT) & validation (422 on invalid name)
2. Project ownership enforcement on update, archive, delete (403)
3. Project search (case-insensitive, whitespace trimmed)
4. Project language & status filtering
5. Project sorting (newest, oldest, name_asc, name_desc)
6. Enriched total_executions & latest_execution_status on project responses
7. Project archival (POST /archive) preserves execution history
8. Execution history search by project name and execution ID (#id)
9. Execution history status filters (completed, failed_tests, timed_out, infrastructure_error)
10. Execution history date range filtering (7d, 30d, all) & invalid range/sort (422)
11. Execution history sorting (newest, oldest) & pagination
12. Project permanent deletion cleans up remaining records
"""
import time
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.test_execution import TestExecution
from app.core.security import hash_password, create_access_token


def run_day19_tests():
    print("=" * 72)
    print("TESTPILOT DAY 19: PROJECT MANAGEMENT, SEARCH & FILTERING SUITE")
    print("=" * 72)

    client = TestClient(app)
    db = SessionLocal()
    ts = int(time.time() * 1000)

    user_a = User(username=f"day19_a_{ts}", email=f"day19_a_{ts}@test.edu", hashed_password=hash_password("Secret123!"))
    user_b = User(username=f"day19_b_{ts}", email=f"day19_b_{ts}@test.edu", hashed_password=hash_password("Secret123!"))
    db.add_all([user_a, user_b])
    db.commit()
    db.refresh(user_a)
    db.refresh(user_b)

    hdr_a = {"Authorization": f"Bearer {create_access_token({'sub': user_a.username})}"}
    hdr_b = {"Authorization": f"Bearer {create_access_token({'sub': user_b.username})}"}

    now = datetime.now(timezone.utc)
    p_alpha = Project(name="Alpha Calc", description="Arithmetic module", language="Python", status="Tested", user_id=user_a.id, created_at=now - timedelta(days=2))
    p_beta = Project(name="Beta Graph", description="BFS and DFS", language="Python", status="Uploaded", user_id=user_a.id, created_at=now - timedelta(days=1))
    p_gamma = Project(name="Gamma Tool", description="CLI helper", language="Go", status="Validated", user_id=user_a.id, created_at=now)
    db.add_all([p_alpha, p_beta, p_gamma])
    db.commit()
    db.refresh(p_alpha)
    db.refresh(p_beta)
    db.refresh(p_gamma)

    # Seed executions on p_alpha
    e1 = TestExecution(project_id=p_alpha.id, user_id=user_a.id, status="completed", total_tests=2, passed_tests=2, failed_tests=0, duration_seconds=0.2, exit_code=0, created_at=now - timedelta(days=15))
    e2 = TestExecution(project_id=p_alpha.id, user_id=user_a.id, status="completed", total_tests=2, passed_tests=1, failed_tests=1, duration_seconds=0.3, exit_code=1, created_at=now - timedelta(days=1))
    e3 = TestExecution(project_id=p_alpha.id, user_id=user_a.id, status="timed_out", total_tests=0, duration_seconds=10.0, exit_code=124, created_at=now)
    e4 = TestExecution(project_id=p_beta.id, user_id=user_a.id, status="infrastructure_error", total_tests=0, duration_seconds=0.0, exit_code=-1, created_at=now)
    db.add_all([e1, e2, e3, e4])
    db.commit()
    for ex in (e1, e2, e3, e4):
        db.refresh(ex)

    passed = 0
    total = 12

    # 1. Project update & invalid name validation
    r_upd = client.put(f"/api/projects/{p_alpha.id}", headers=hdr_a, json={"name": "Alpha Calc v2", "description": "Updated desc"})
    assert r_upd.status_code == 200 and r_upd.json()["name"] == "Alpha Calc v2"
    assert client.put(f"/api/projects/{p_alpha.id}", headers=hdr_a, json={"name": "X"}).status_code == 422
    passed += 1
    print("✓ [01/12] Project update & 422 input validation verified")

    # 2. Ownership enforcement
    assert client.put(f"/api/projects/{p_alpha.id}", headers=hdr_b, json={"name": "Hack"}).status_code == 403
    assert client.post(f"/api/projects/{p_alpha.id}/archive", headers=hdr_b).status_code == 403
    assert client.delete(f"/api/projects/{p_alpha.id}", headers=hdr_b).status_code == 403
    passed += 1
    print("✓ [02/12] Cross-user update, archive, and delete blocked (403)")

    # 3. Project search (case-insensitive + whitespace)
    r_search = client.get("/api/projects?search=%20%20alpha%20%20", headers=hdr_a)
    assert r_search.status_code == 200 and len(r_search.json()) == 1
    assert r_search.json()[0]["id"] == p_alpha.id
    passed += 1
    print("✓ [03/12] Case-insensitive & trimmed project search verified")

    # 4. Language & status filtering
    r_lang = client.get("/api/projects?language=Go", headers=hdr_a)
    assert r_lang.status_code == 200 and len(r_lang.json()) == 1 and r_lang.json()[0]["id"] == p_gamma.id
    r_stat = client.get("/api/projects?status=Tested", headers=hdr_a)
    assert r_stat.status_code == 200 and len(r_stat.json()) == 1 and r_stat.json()[0]["id"] == p_alpha.id
    passed += 1
    print("✓ [04/12] Language and status filters verified")

    # 5. Project sorting
    r_asc = client.get("/api/projects?sort=name_asc", headers=hdr_a).json()
    assert [x["name"] for x in r_asc] == ["Alpha Calc v2", "Beta Graph", "Gamma Tool"]
    r_desc = client.get("/api/projects?sort=name_desc", headers=hdr_a).json()
    assert [x["name"] for x in r_desc] == ["Gamma Tool", "Beta Graph", "Alpha Calc v2"]
    r_old = client.get("/api/projects?sort=oldest", headers=hdr_a).json()
    assert r_old[0]["id"] == p_alpha.id
    passed += 1
    print("✓ [05/12] Project sorting (name_asc, name_desc, oldest) verified")

    # 6. Enriched total_executions & latest_execution_status
    r_det = client.get(f"/api/projects/{p_alpha.id}", headers=hdr_a).json()
    assert r_det["total_executions"] == 3 and r_det["latest_execution_status"] == "timed_out"
    passed += 1
    print("✓ [06/12] Enriched total_executions & latest_execution_status verified")

    # 7. Archive project preserves execution history
    r_arch = client.post(f"/api/projects/{p_alpha.id}/archive", headers=hdr_a)
    assert r_arch.status_code == 200 and r_arch.json()["status"] == "Archived"
    r_hist_after_arch = client.get(f"/api/projects/{p_alpha.id}/executions", headers=hdr_a)
    assert r_hist_after_arch.status_code == 200 and r_hist_after_arch.json()["total"] == 3
    passed += 1
    print("✓ [07/12] Project archival preserved all 3 historical execution records")

    # 8. Execution history search by project name and #id
    r_es1 = client.get("/api/executions?search=Beta", headers=hdr_a).json()
    assert r_es1["total"] == 1 and r_es1["items"][0]["execution_id"] == e4.id
    r_es2 = client.get(f"/api/executions?search=%23{e2.id}", headers=hdr_a).json()
    assert r_es2["total"] == 1 and r_es2["items"][0]["execution_id"] == e2.id
    passed += 1
    print("✓ [08/12] Execution history search by project name and #ID verified")

    # 9. Execution history status filters
    assert client.get("/api/executions?status=completed", headers=hdr_a).json()["total"] == 1
    assert client.get("/api/executions?status=failed_tests", headers=hdr_a).json()["total"] == 1
    assert client.get("/api/executions?status=timed_out", headers=hdr_a).json()["total"] == 1
    assert client.get("/api/executions?status=infrastructure_error", headers=hdr_a).json()["total"] == 1
    passed += 1
    print("✓ [09/12] Execution history status filters (completed/failed_tests/timed_out/infra) verified")

    # 10. Date range filtering & invalid parameter validation
    assert client.get("/api/executions?range=7d", headers=hdr_a).json()["total"] == 3
    assert client.get("/api/executions?range=30d", headers=hdr_a).json()["total"] == 4
    assert client.get("/api/executions?range=invalid", headers=hdr_a).status_code == 422
    assert client.get("/api/executions?sort=invalid", headers=hdr_a).status_code == 422
    passed += 1
    print("✓ [10/12] Execution date range filtering & 422 validation verified")

    # 11. Execution history sorting (oldest vs newest) & pagination
    r_ex_old = client.get("/api/executions?sort=oldest&page=1&page_size=2", headers=hdr_a).json()
    assert r_ex_old["items"][0]["execution_id"] == e1.id and r_ex_old["total_pages"] == 2
    passed += 1
    print("✓ [11/12] Execution history oldest-first sorting & pagination verified")

    # 12. Permanent deletion cleans up
    assert client.delete(f"/api/projects/{p_alpha.id}", headers=hdr_a).status_code == 200
    assert client.delete(f"/api/projects/{p_beta.id}", headers=hdr_a).status_code == 200
    assert client.delete(f"/api/projects/{p_gamma.id}", headers=hdr_a).status_code == 200
    assert len(client.get("/api/projects", headers=hdr_a).json()) == 0
    passed += 1
    print("✓ [12/12] Permanent deletion cleaned up test projects")

    db.close()
    print("=" * 72)
    print(f"RESULTS: {passed}/{total} Day 19 Project Management tests passed (100%)")
    print("=" * 72)
    return passed == total


if __name__ == "__main__":
    ok = run_day19_tests()
    if not ok:
        exit(1)
