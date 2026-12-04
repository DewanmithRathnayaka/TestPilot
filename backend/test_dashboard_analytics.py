"""
TestPilot Day 17: Dashboard Analytics & Data Visualization Test Suite

Tests:
1. Unauthenticated request rejected (401)
2. Invalid range query parameter rejected (422)
3. Empty user dataset returns 0s, 0.0% success_rate (no division-by-zero), and 7 zero-filled trend days
4. 30d range returns 30 chronologically sorted days
5. Multiple projects & executions with passed/failed/skipped/error outcomes:
   - Exact summary counts & success_rate = passed / (passed + failed) * 100
   - Exact test_distribution matching TestCaseResultRecord rows
   - Date filtering (7d excludes 15-day-old run; 30d includes it; all includes 60-day-old run)
   - Accurate per-project activity aggregation & latest status
6. Multi-tenant ownership isolation (User B sees 0 of User A's projects/executions)
"""
import time
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.test_execution import TestExecution, TestCaseResultRecord
from app.core.security import hash_password, create_access_token


def run_day17_analytics_tests():
    print("=" * 72)
    print("TESTPILOT DAY 17: DASHBOARD ANALYTICS & VISUALIZATION SUITE")
    print("=" * 72)

    client = TestClient(app)
    db = SessionLocal()
    ts = int(time.time() * 1000)

    user_a = User(username=f"day17_a_{ts}", email=f"day17_a_{ts}@test.edu", hashed_password=hash_password("Secret123!"))
    user_b = User(username=f"day17_b_{ts}", email=f"day17_b_{ts}@test.edu", hashed_password=hash_password("Secret123!"))
    db.add_all([user_a, user_b])
    db.commit()
    db.refresh(user_a)
    db.refresh(user_b)

    hdr_a = {"Authorization": f"Bearer {create_access_token({'sub': user_a.username})}"}
    hdr_b = {"Authorization": f"Bearer {create_access_token({'sub': user_b.username})}"}

    passed = 0
    total = 10

    # 1. Unauthenticated rejected
    assert client.get("/api/dashboard/analytics").status_code == 401
    passed += 1
    print("✓ [01/10] Unauthenticated /api/dashboard/analytics rejected (401)")

    # 2. Invalid range rejected
    assert client.get("/api/dashboard/analytics?range=invalid_range", headers=hdr_a).status_code == 422
    passed += 1
    print("✓ [02/10] Invalid date range parameter rejected (422)")

    # 3. Empty dataset -> no division by zero & 7 zero-filled days
    r_empty = client.get("/api/dashboard/analytics?range=7d", headers=hdr_a)
    assert r_empty.status_code == 200
    d_empty = r_empty.json()
    assert d_empty["summary"]["total_executions"] == 0
    assert d_empty["summary"]["success_rate"] == 0.0
    assert len(d_empty["execution_trends"]) == 7
    assert all(pt["executions"] == 0 for pt in d_empty["execution_trends"])
    passed += 1
    print("✓ [03/10] Empty dataset handled with 0.0% success_rate and 7 zero-filled days")

    # 4. 30d range returns 30 chronologically sorted days
    r_30 = client.get("/api/dashboard/analytics?range=30d", headers=hdr_a)
    assert r_30.status_code == 200
    trends_30 = r_30.json()["execution_trends"]
    assert len(trends_30) == 30
    dates_30 = [t["date"] for t in trends_30]
    assert dates_30 == sorted(dates_30)
    passed += 1
    print("✓ [04/10] 30d range returned 30 chronologically sorted trend points")

    # Seed 2 projects & 3 executions at different dates (today, 15 days ago, 60 days ago)
    p1 = Project(name="Day17_Calc", language="Python", user_id=user_a.id, validation_status="Valid")
    p2 = Project(name="Day17_Sort", language="Python", user_id=user_a.id, validation_status="Valid")
    db.add_all([p1, p2])
    db.commit()
    db.refresh(p1)
    db.refresh(p2)

    now = datetime.now(timezone.utc)
    # Run 1 (today on p1): 3 passed, 1 failed, 1 skipped, 0 error
    e1 = TestExecution(
        project_id=p1.id, user_id=user_a.id, status="completed",
        total_tests=5, passed_tests=3, failed_tests=1, skipped_tests=1, error_tests=0,
        duration_seconds=0.5, exit_code=1, created_at=now,
    )
    # Run 2 (15 days ago on p2): 2 passed, 0 failed, 0 skipped, 1 error
    e2 = TestExecution(
        project_id=p2.id, user_id=user_a.id, status="completed",
        total_tests=3, passed_tests=2, failed_tests=0, skipped_tests=0, error_tests=1,
        duration_seconds=0.3, exit_code=1, created_at=now - timedelta(days=15),
    )
    # Run 3 (60 days ago on p1): 4 passed, 0 failed
    e3 = TestExecution(
        project_id=p1.id, user_id=user_a.id, status="completed",
        total_tests=4, passed_tests=4, failed_tests=0, skipped_tests=0, error_tests=0,
        duration_seconds=0.4, exit_code=0, created_at=now - timedelta(days=60),
    )
    db.add_all([e1, e2, e3])
    db.commit()
    db.refresh(e1)
    db.refresh(e2)
    db.refresh(e3)

    # Add corresponding TestCaseResultRecord rows
    for i in range(3):
        db.add(TestCaseResultRecord(execution_id=e1.id, nodeid=f"t::p{i}", name=f"p{i}", file="t.py", outcome="passed", duration_seconds=0.1))
    db.add(TestCaseResultRecord(execution_id=e1.id, nodeid="t::f0", name="f0", file="t.py", outcome="failed", duration_seconds=0.1))
    db.add(TestCaseResultRecord(execution_id=e1.id, nodeid="t::s0", name="s0", file="t.py", outcome="skipped", duration_seconds=0.0))

    for i in range(2):
        db.add(TestCaseResultRecord(execution_id=e2.id, nodeid=f"t2::p{i}", name=f"p{i}", file="t2.py", outcome="passed", duration_seconds=0.1))
    db.add(TestCaseResultRecord(execution_id=e2.id, nodeid="t2::e0", name="e0", file="t2.py", outcome="error", duration_seconds=0.0))

    for i in range(4):
        db.add(TestCaseResultRecord(execution_id=e3.id, nodeid=f"t3::p{i}", name=f"p{i}", file="t3.py", outcome="passed", duration_seconds=0.1))
    db.commit()

    # 5. Verify 7d summary & success_rate (excludes 15d and 60d runs)
    r_7d = client.get("/api/dashboard/analytics?range=7d", headers=hdr_a)
    assert r_7d.status_code == 200
    s7 = r_7d.json()["summary"]
    assert s7["total_projects"] == 2
    assert s7["total_executions"] == 1
    assert s7["passed_tests"] == 3 and s7["failed_tests"] == 1 and s7["skipped_tests"] == 1
    assert s7["success_rate"] == 75.0  # 3 / (3 + 1) * 100
    passed += 1
    print("✓ [05/10] 7d summary & success_rate (75.0%) verified against DB")

    # 6. Verify 30d includes 15-day-old run (5 passed, 1 failed => 83.3%)
    r_30d = client.get("/api/dashboard/analytics?range=30d", headers=hdr_a)
    s30 = r_30d.json()["summary"]
    assert s30["total_executions"] == 2
    assert s30["passed_tests"] == 5 and s30["failed_tests"] == 1 and s30["error_tests"] == 1
    assert s30["success_rate"] == 83.3
    passed += 1
    print("✓ [06/10] 30d summary & success_rate (83.3%) verified with date filtering")

    # 7. Verify 'all' range includes 60-day-old run (9 passed, 1 failed => 90.0%)
    r_all = client.get("/api/dashboard/analytics?range=all", headers=hdr_a)
    d_all = r_all.json()
    s_all = d_all["summary"]
    assert s_all["total_executions"] == 3
    assert s_all["passed_tests"] == 9 and s_all["failed_tests"] == 1
    assert s_all["success_rate"] == 90.0
    passed += 1
    print("✓ [07/10] 'all' range summary & success_rate (90.0%) verified")

    # 8. Verify test_distribution matches TestCaseResultRecord rows
    dist = {item["outcome"]: item["count"] for item in d_all["test_distribution"]}
    assert dist == {"passed": 9, "failed": 1, "skipped": 1, "error": 1}
    passed += 1
    print("✓ [08/10] test_distribution matches actual TestCaseResultRecord counts")

    # 9. Verify project_activity aggregation
    pa = {item["project_name"]: item for item in d_all["project_activity"]}
    assert pa["Day17_Calc"]["execution_count"] == 2 and pa["Day17_Calc"]["passed_tests"] == 7
    assert pa["Day17_Sort"]["execution_count"] == 1 and pa["Day17_Sort"]["passed_tests"] == 2
    passed += 1
    print("✓ [09/10] project_activity aggregated per project accurately")

    # 10. Multi-tenant isolation: User B sees 0 of User A's data
    r_b = client.get("/api/dashboard/analytics?range=all", headers=hdr_b)
    assert r_b.status_code == 200
    assert r_b.json()["summary"]["total_projects"] == 0
    assert r_b.json()["summary"]["total_executions"] == 0
    assert r_b.json()["project_activity"] == []
    passed += 1
    print("✓ [10/10] Multi-tenant isolation: User B sees zero of User A's analytics")

    # Cleanup
    db.delete(p1)
    db.delete(p2)
    db.commit()
    db.close()

    print("=" * 72)
    print(f"RESULTS: {passed}/{total} Day 17 Dashboard Analytics tests passed (100%)")
    print("=" * 72)
    return passed == total


if __name__ == "__main__":
    ok = run_day17_analytics_tests()
    if not ok:
        exit(1)
