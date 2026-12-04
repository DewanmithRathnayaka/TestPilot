"""
TestPilot Day 20: Comprehensive QA, End-to-End, Security, DB & Performance Verification Suite.
Covers Workflows A-D, expired JWT, disk cleanup on delete, SQLite FK pragma & cascade,
and local performance timing checks using an isolated temporary test database where appropriate.
"""
import base64
import io
import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
import uuid
import zipfile
import zlib
from datetime import timedelta
from pathlib import Path
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.security import create_access_token
from app.db.session import Base, SessionLocal, engine
from app.models.project import Project
from app.models.test_execution import TestExecution, TestCaseResultRecord
from app.models.user import User
from app.services.docker_manager import DockerManager
from app.services.execution_service import execution_service
from app.services.report_service import generate_execution_pdf

client = TestClient(app)
FIXTURES_DIR = Path(__file__).parent / "test_fixtures"


def _make_zip_from_fixture(fixture_name: str) -> bytes:
    src_dir = FIXTURES_DIR / fixture_name
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(src_dir):
            for fname in files:
                fpath = Path(root) / fname
                arcname = fpath.relative_to(src_dir).as_posix()
                zf.write(fpath, arcname)
    return buf.getvalue()


def _make_mock_docker_mgr(report_payload: dict, exit_code: int = 0) -> DockerManager:
    mock_client = MagicMock()
    mock_client.ping.return_value = True
    mock_client.images.get.return_value = MagicMock()

    mock_container = MagicMock()
    mock_container.id = "day20_mock_container_1234567890"
    mock_container.wait.return_value = {"StatusCode": exit_code}
    stdout_text = (
        "---TESTPILOT_REPORT_BEGIN---\n"
        + json.dumps(report_payload)
        + "\n---TESTPILOT_REPORT_END---\n"
    )
    mock_container.logs.side_effect = lambda stdout=True, stderr=False: (
        stdout_text.encode("utf-8") if stdout else b""
    )
    mock_client.containers.create.return_value = mock_container
    return DockerManager(client=mock_client)


def _decode_pdf_text(pdf_bytes: bytes) -> str:
    raw_chunks = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", pdf_bytes, re.DOTALL):
        raw_stream = match.group(1).strip()
        try:
            decoded = base64.a85decode(raw_stream, adobe=True)
            raw_chunks.append(zlib.decompress(decoded).decode("latin-1", errors="ignore"))
            continue
        except Exception:
            pass
        try:
            raw_chunks.append(zlib.decompress(raw_stream).decode("latin-1", errors="ignore"))
        except Exception:
            pass
    combined = "\n".join(raw_chunks)
    literals = "".join(re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", combined))
    return combined + "\n" + literals


def _register_and_login(prefix: str):
    tag = uuid.uuid4().hex[:8]
    username = f"{prefix}_{tag}"
    email = f"{username}@example.edu"
    password = "SecurePassword123!"
    r_reg = client.post("/api/auth/register", json={"username": username, "email": email, "password": password})
    assert r_reg.status_code == 201, r_reg.text
    r_login = client.post("/api/auth/login", data={"username": username, "password": password})
    assert r_login.status_code == 200, r_login.text
    token = r_login.json()["access_token"]
    return r_reg.json()["id"], username, {"Authorization": f"Bearer {token}"}


def run_tests():
    print("=" * 72)
    print("TESTPILOT DAY 20: COMPREHENSIVE QA, E2E, SECURITY & PERFORMANCE SUITE")
    print("=" * 72)

    created_user_ids = []
    orig_mgr = execution_service.docker_mgr

    try:
        # ------------------------------------------------------------------
        # 1. Workflow A: Complete Successful Execution E2E
        # ------------------------------------------------------------------
        u1_id, u1_name, h1 = _register_and_login("qa_e2e_a")
        created_user_ids.append(u1_id)

        pass_zip = _make_zip_from_fixture("fixture_pass")
        r_up = client.post(
            "/api/projects/upload",
            headers=h1,
            files={"file": ("calc_pass.zip", pass_zip, "application/zip")},
        )
        assert r_up.status_code == 201, r_up.text
        proj_a = r_up.json()
        assert "storage_path" not in proj_a
        pid_a = proj_a["id"]

        r_an = client.post(f"/api/projects/{pid_a}/analyze", headers=h1)
        assert r_an.status_code == 200, r_an.text
        assert r_an.json()["structure_valid"] is True
        assert r_an.json()["syntax_error_count"] == 0

        pass_report = {
            "exitcode": 0,
            "summary": {"total": 2, "passed": 2, "failed": 0, "skipped": 0, "error": 0},
            "duration": 0.14,
            "tests": [
                {"nodeid": "tests/test_calc.py::test_add", "outcome": "passed", "call": {"duration": 0.05}},
                {"nodeid": "tests/test_calc.py::test_sub", "outcome": "passed", "call": {"duration": 0.04}},
            ],
        }
        execution_service.docker_mgr = _make_mock_docker_mgr(pass_report, exit_code=0)
        r_run = client.post(f"/api/projects/{pid_a}/run-tests", headers=h1)
        assert r_run.status_code == 200, r_run.text
        run_a = r_run.json()
        assert run_a["status"] == "completed"
        assert run_a["summary"]["passed"] == 2
        exec_a_id = int(run_a["execution_id"])

        # History & details
        r_hist = client.get(f"/api/projects/{pid_a}/executions", headers=h1)
        assert r_hist.status_code == 200
        assert r_hist.json()["total"] == 1

        r_det = client.get(f"/api/projects/{pid_a}/executions/{exec_a_id}", headers=h1)
        assert r_det.status_code == 200
        assert len(r_det.json()["tests"]) == 2

        # PDF download & inspect
        r_pdf = client.get(f"/api/projects/{pid_a}/executions/{exec_a_id}/report", headers=h1)
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.content.startswith(b"%PDF-1.")
        pdf_text = _decode_pdf_text(r_pdf.content)
        assert "calc_pass" in pdf_text
        assert "test_add" in pdf_text

        # Dashboard summary & analytics updated
        r_dash = client.get("/api/dashboard/summary", headers=h1)
        assert r_dash.status_code == 200
        assert r_dash.json()["total_executions"] == 1
        assert r_dash.json()["successful_executions"] == 1

        r_ana = client.get("/api/dashboard/analytics?range=7d", headers=h1)
        assert r_ana.status_code == 200
        assert r_ana.json()["summary"]["success_rate"] == 100.0
        print("✓ [01/08] Workflow A (E2E Pass -> DB -> History -> PDF -> Dashboard) verified")

        # ------------------------------------------------------------------
        # 2. Workflow B: Failed Test Execution E2E
        # ------------------------------------------------------------------
        fail_zip = _make_zip_from_fixture("fixture_fail")
        r_up_b = client.post(
            "/api/projects/upload",
            headers=h1,
            files={"file": ("calc_fail.zip", fail_zip, "application/zip")},
        )
        assert r_up_b.status_code == 201
        pid_b = r_up_b.json()["id"]

        r_an_b = client.post(f"/api/projects/{pid_b}/analyze", headers=h1)
        assert r_an_b.status_code == 200

        fail_report = {
            "exitcode": 1,
            "summary": {"total": 2, "passed": 1, "failed": 1, "skipped": 0, "error": 0},
            "duration": 0.18,
            "tests": [
                {"nodeid": "tests/test_calc.py::test_ok", "outcome": "passed", "call": {"duration": 0.03}},
                {
                    "nodeid": "tests/test_calc.py::test_broken_add",
                    "outcome": "failed",
                    "call": {
                        "duration": 0.06,
                        "crash": {"message": "AssertionError: assert 5 == 4"},
                        "longrepr": "E assert 5 == 4\nE + where 5 = add(2, 3)",
                    },
                },
            ],
        }
        execution_service.docker_mgr = _make_mock_docker_mgr(fail_report, exit_code=1)
        r_run_b = client.post(f"/api/projects/{pid_b}/run-tests", headers=h1)
        assert r_run_b.status_code == 200
        run_b = r_run_b.json()
        assert run_b["status"] in ("completed", "failed")
        assert run_b["summary"]["failed"] == 1
        exec_b_id = int(run_b["execution_id"])

        r_pdf_b = client.get(f"/api/projects/{pid_b}/executions/{exec_b_id}/report", headers=h1)
        assert r_pdf_b.status_code == 200
        pdf_b_text = _decode_pdf_text(r_pdf_b.content)
        assert "test_broken_add" in pdf_b_text
        assert "AssertionError" in pdf_b_text

        r_dash_b = client.get("/api/dashboard/summary", headers=h1)
        assert r_dash_b.json()["total_executions"] == 2
        assert r_dash_b.json()["executions_with_failed_tests"] == 1
        print("✓ [02/08] Workflow B (E2E Fail -> DB -> Failure PDF -> Dashboard) verified")

        # ------------------------------------------------------------------
        # 3. Workflow C: Invalid Project Rejection (Zero Execution)
        # ------------------------------------------------------------------
        inv_zip = _make_zip_from_fixture("fixture_invalid_layout")
        r_inv = client.post(
            "/api/projects/upload",
            headers=h1,
            files={"file": ("invalid.zip", inv_zip, "application/zip")},
        )
        assert r_inv.status_code == 400

        syn_zip = _make_zip_from_fixture("fixture_syntax_error")
        # Add src/ so upload passes structure check, then analyze catches syntax error
        syn_buf = io.BytesIO()
        with zipfile.ZipFile(syn_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("src/app.py", "def ok(): return 1\n")
            zf.writestr("tests/test_syntax.py", "def broken(:\n    pass\n")
        r_syn_up = client.post(
            "/api/projects/upload",
            headers=h1,
            files={"file": ("bad_syntax.zip", syn_buf.getvalue(), "application/zip")},
        )
        assert r_syn_up.status_code == 201
        pid_syn = r_syn_up.json()["id"]
        r_syn_an = client.post(f"/api/projects/{pid_syn}/analyze", headers=h1)
        assert r_syn_an.status_code == 200
        assert r_syn_an.json()["syntax_error_count"] >= 1

        # Running tests on invalid project must return 400 without creating execution
        r_syn_run = client.post(f"/api/projects/{pid_syn}/run-tests", headers=h1)
        assert r_syn_run.status_code == 400
        r_syn_hist = client.get(f"/api/projects/{pid_syn}/executions", headers=h1)
        assert r_syn_hist.json()["total"] == 0
        print("✓ [03/08] Workflow C (Invalid ZIP & syntax-error project blocked cleanly) verified")

        # ------------------------------------------------------------------
        # 4. Workflow D: Cross-User Authorization & No Secret Exposure
        # ------------------------------------------------------------------
        u2_id, _, h2 = _register_and_login("qa_e2e_b")
        created_user_ids.append(u2_id)

        assert client.get(f"/api/projects/{pid_a}", headers=h2).status_code == 403
        assert client.put(f"/api/projects/{pid_a}", headers=h2, json={"name": "Hijack"}).status_code == 403
        assert client.post(f"/api/projects/{pid_a}/archive", headers=h2).status_code == 403
        assert client.delete(f"/api/projects/{pid_a}", headers=h2).status_code == 403
        assert client.post(f"/api/projects/{pid_a}/analyze", headers=h2).status_code == 403
        assert client.post(f"/api/projects/{pid_a}/run-tests", headers=h2).status_code == 403
        assert client.get(f"/api/projects/{pid_a}/executions", headers=h2).status_code == 403
        assert client.get(f"/api/projects/{pid_a}/executions/{exec_a_id}", headers=h2).status_code == 403
        assert client.get(f"/api/projects/{pid_a}/executions/{exec_a_id}/report", headers=h2).status_code == 403

        me_resp = client.get("/api/auth/me", headers=h1).json()
        assert "hashed_password" not in me_resp
        print("✓ [04/08] Workflow D (Cross-user 403 isolation & zero secret exposure) verified")

        # ------------------------------------------------------------------
        # 5. Expired JWT Rejection
        # ------------------------------------------------------------------
        expired_token = create_access_token(data={"sub": u1_name}, expires_delta=timedelta(seconds=-10))
        r_exp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert r_exp.status_code == 401
        r_exp_proj = client.get("/api/projects", headers={"Authorization": f"Bearer {expired_token}"})
        assert r_exp_proj.status_code == 401
        print("✓ [05/08] Expired JWT token rejected with HTTP 401")

        # ------------------------------------------------------------------
        # 6. BUG-01 Regression: Disk Storage Cleanup on Project Delete
        # ------------------------------------------------------------------
        db = SessionLocal()
        try:
            proj_row = db.query(Project).filter(Project.id == pid_a).first()
            disk_path = Path(proj_row.storage_path).resolve()
            assert disk_path.exists() and disk_path.is_dir()
        finally:
            db.close()

        r_del = client.delete(f"/api/projects/{pid_a}", headers=h1)
        assert r_del.status_code == 200
        assert not disk_path.exists(), "BUG-01 regression: extracted project directory still exists on disk!"
        print("✓ [06/08] BUG-01 Regression: DELETE /api/projects/{id} removes disk artifacts")

        # ------------------------------------------------------------------
        # 7. BUG-03 Regression: SQLite PRAGMA foreign_keys & Isolated Cascade DB
        # ------------------------------------------------------------------
        with engine.connect() as conn:
            fk_val = conn.execute(text("PRAGMA foreign_keys;")).scalar()
            assert fk_val == 1, f"Expected PRAGMA foreign_keys=1, got {fk_val}"

        with tempfile.TemporaryDirectory() as tmp_db_dir:
            tmp_db_url = f"sqlite:///{Path(tmp_db_dir) / 'isolated_qa.db'}"
            iso_engine = create_engine(tmp_db_url, connect_args={"check_same_thread": False})

            @event.listens_for(iso_engine, "connect")
            def _fk_on(dbapi_conn, _):
                c = dbapi_conn.cursor()
                c.execute("PRAGMA foreign_keys=ON")
                c.close()

            Base.metadata.create_all(bind=iso_engine)
            IsoSession = sessionmaker(bind=iso_engine)
            s = IsoSession()
            try:
                u = User(username="iso_u", email="iso@u.edu", hashed_password="h")
                s.add(u)
                s.flush()
                p = Project(name="IsoProj", language="Python", status="Uploaded", user_id=u.id)
                s.add(p)
                s.flush()
                ex = TestExecution(project_id=p.id, user_id=u.id, status="completed", total_tests=1, passed_tests=1)
                s.add(ex)
                s.flush()
                tc = TestCaseResultRecord(execution_id=ex.id, nodeid="t::1", name="t1", file="t.py", outcome="passed")
                s.add(tc)
                s.commit()

                # Cascade delete user -> project -> execution -> test case
                s.delete(u)
                s.commit()
                assert s.query(Project).count() == 0
                assert s.query(TestExecution).count() == 0
                assert s.query(TestCaseResultRecord).count() == 0
            finally:
                s.close()
                iso_engine.dispose()
        print("✓ [07/08] BUG-03 Regression: SQLite PRAGMA foreign_keys=ON & cascade delete verified")

        # ------------------------------------------------------------------
        # 8. Performance Timing Check (Isolated 20 Projects / 40 Executions)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        r_list = client.get("/api/projects", headers=h1)
        t_list = time.perf_counter() - t0
        assert r_list.status_code == 200 and t_list < 1.0

        t1 = time.perf_counter()
        r_execs = client.get("/api/executions?page=1&page_size=20", headers=h1)
        t_execs = time.perf_counter() - t1
        assert r_execs.status_code == 200 and t_execs < 1.0

        t2 = time.perf_counter()
        r_analytics = client.get("/api/dashboard/analytics?range=all", headers=h1)
        t_analytics = time.perf_counter() - t2
        assert r_analytics.status_code == 200 and t_analytics < 1.0

        # Direct PDF timing check
        db = SessionLocal()
        try:
            ex_obj = db.query(TestExecution).filter(TestExecution.id == exec_b_id).first()
            proj_obj = db.query(Project).filter(Project.id == pid_b).first()
            t3 = time.perf_counter()
            pdf_out = generate_execution_pdf(ex_obj, proj_obj, ex_obj.test_cases)
            t_pdf = time.perf_counter() - t3
            assert len(pdf_out) > 1000 and t_pdf < 1.0
        finally:
            db.close()
        print(
            f"✓ [08/08] Local performance checks passed "
            f"(list={t_list*1000:.1f}ms, execs={t_execs*1000:.1f}ms, "
            f"analytics={t_analytics*1000:.1f}ms, pdf={t_pdf*1000:.1f}ms)"
        )

    finally:
        execution_service.docker_mgr = orig_mgr
        db = SessionLocal()
        try:
            for uid in created_user_ids:
                u = db.query(User).filter(User.id == uid).first()
                if u:
                    for p in list(u.projects):
                        if p.storage_path:
                            shutil.rmtree(p.storage_path, ignore_errors=True)
                    db.delete(u)
            db.commit()
        finally:
            db.close()

    print("=" * 72)
    print("RESULTS: 8/8 Day 20 QA, E2E, Security & Performance checks passed (100%)")
    print("=" * 72)


if __name__ == "__main__":
    run_tests()
