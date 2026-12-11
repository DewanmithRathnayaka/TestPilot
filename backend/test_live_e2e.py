"""
TestPilot Stage 5: Real End-to-End Execution Suite (NO MOCKS).
Tests Register -> Login -> Upload demo-calculator ZIP -> AST Analyze ->
Live Docker Pytest Execution -> SQLite Persistence -> History -> PDF Report
for both passing and failing scenarios, plus live 10s watchdog timeout.
"""
import base64
import io
import re
import shutil
import uuid
import zipfile
import zlib
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.core.docker_config import default_sandbox_config
from app.db.session import SessionLocal
from app.models.user import User
from app.services.docker_manager import docker_manager

client = TestClient(app)
ROOT_DIR = Path(__file__).resolve().parent.parent
PASS_ZIP = ROOT_DIR / "demo-calculator" / "demo-calculator-passing.zip"
FAIL_ZIP = ROOT_DIR / "demo-calculator" / "demo-calculator-failing.zip"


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


def run_live_e2e():
    print("=" * 72)
    print("TESTPILOT STAGE 5: LIVE END-TO-END EXECUTION (REAL DOCKER + API + DB)")
    print("=" * 72)

    dk_client = docker_manager.get_client()
    before_cnt = len(
        dk_client.containers.list(all=True, filters={"ancestor": default_sandbox_config.runner_image})
    )

    tag = uuid.uuid4().hex[:8]
    username = f"live_e2e_{tag}"
    email = f"{username}@uni.edu"
    password = "LiveE2EPassword123!"
    user_id = None

    try:
        # 1. Register & Login
        r_reg = client.post(
            "/api/auth/register",
            json={"username": username, "email": email, "password": password},
        )
        assert r_reg.status_code == 201, r_reg.text
        user_id = r_reg.json()["id"]

        r_login = client.post("/api/auth/login", data={"username": username, "password": password})
        assert r_login.status_code == 200, r_login.text
        headers = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
        print("✓ [01/06] Registered and logged in real E2E test user")

        # 2. Upload, Analyze & Run Passing Demo Calculator (Real Docker)
        r_up_pass = client.post(
            "/api/projects/upload",
            headers=headers,
            files={"file": ("demo-calculator-passing.zip", PASS_ZIP.read_bytes(), "application/zip")},
        )
        assert r_up_pass.status_code == 201, r_up_pass.text
        pid_pass = r_up_pass.json()["id"]

        r_an_pass = client.post(f"/api/projects/{pid_pass}/analyze", headers=headers)
        assert r_an_pass.status_code == 200 and r_an_pass.json()["structure_valid"] is True

        r_run_pass = client.post(f"/api/projects/{pid_pass}/run-tests", headers=headers)
        assert r_run_pass.status_code == 200, r_run_pass.text
        run_pass = r_run_pass.json()
        assert run_pass["status"] == "completed", run_pass
        assert run_pass["summary"]["total"] == 5
        assert run_pass["summary"]["passed"] == 5
        assert run_pass["summary"]["failed"] == 0
        exec_pass_id = int(run_pass["execution_id"])
        print(f"✓ [02/06] Live Docker passing demo-calculator: 5/5 passed (exec #{exec_pass_id})")

        # 3. Verify History & Passing PDF Download
        r_hist = client.get(f"/api/projects/{pid_pass}/executions", headers=headers)
        assert r_hist.status_code == 200 and r_hist.json()["total"] == 1
        r_pdf = client.get(f"/api/projects/{pid_pass}/executions/{exec_pass_id}/report", headers=headers)
        assert r_pdf.status_code == 200 and r_pdf.content.startswith(b"%PDF-1.")
        pdf_txt = _decode_pdf_text(r_pdf.content)
        assert "demo-calculator-passing" in pdf_txt and "test_add" in pdf_txt
        print("✓ [03/06] Execution history & passing PDF verified")

        # 4. Upload, Analyze & Run Failing Demo Calculator (Real Docker)
        r_up_fail = client.post(
            "/api/projects/upload",
            headers=headers,
            files={"file": ("demo-calculator-failing.zip", FAIL_ZIP.read_bytes(), "application/zip")},
        )
        assert r_up_fail.status_code == 201, r_up_fail.text
        pid_fail = r_up_fail.json()["id"]

        r_an_fail = client.post(f"/api/projects/{pid_fail}/analyze", headers=headers)
        assert r_an_fail.status_code == 200

        r_run_fail = client.post(f"/api/projects/{pid_fail}/run-tests", headers=headers)
        assert r_run_fail.status_code == 200, r_run_fail.text
        run_fail = r_run_fail.json()
        assert run_fail["summary"]["total"] == 5
        assert run_fail["summary"]["passed"] == 4
        assert run_fail["summary"]["failed"] == 1
        exec_fail_id = int(run_fail["execution_id"])

        r_pdf_fail = client.get(f"/api/projects/{pid_fail}/executions/{exec_fail_id}/report", headers=headers)
        assert r_pdf_fail.status_code == 200
        pdf_fail_txt = _decode_pdf_text(r_pdf_fail.content)
        assert "test_subtract" in pdf_fail_txt, f"test_subtract missing in PDF"
        assert ("AssertionError" in pdf_fail_txt or "14 == 6" in pdf_fail_txt), f"Failure detail missing in PDF"
        print(f"✓ [04/06] Live Docker failing demo-calculator: 4 passed, 1 failed + failure PDF verified")

        # 5. Live 10s Timeout via API
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("src/app.py", "def ok(): return 1\n")
            zf.writestr("tests/test_hang.py", "import time\ndef test_hang():\n    time.sleep(25)\n")
        r_up_to = client.post(
            "/api/projects/upload",
            headers=headers,
            files={"file": ("hang_proj.zip", buf.getvalue(), "application/zip")},
        )
        assert r_up_to.status_code == 201
        pid_to = r_up_to.json()["id"]

        r_run_to = client.post(f"/api/projects/{pid_to}/run-tests", headers=headers)
        assert r_run_to.status_code == 200
        run_to = r_run_to.json()
        assert run_to["status"] == "timed_out" and run_to["timed_out"] is True
        print(f"✓ [05/06] Live API 10s watchdog timeout verified ({run_to['duration_seconds']}s)")

        # 6. Dashboard Summary & Zero Lingering Containers
        r_dash = client.get("/api/dashboard/summary", headers=headers)
        assert r_dash.status_code == 200
        d = r_dash.json()
        assert d["total_projects"] == 3
        assert d["total_executions"] == 3
        assert d["successful_executions"] == 1
        assert d["executions_with_failed_tests"] == 1
        assert len(d["recent_activity"]) == 3
        assert d["recent_activity"][0]["status"] == "timed_out"

        after_cnt = len(
            dk_client.containers.list(all=True, filters={"ancestor": default_sandbox_config.runner_image})
        )
        assert after_cnt <= before_cnt, f"Container leak: before={before_cnt}, after={after_cnt}"
        print("✓ [06/06] Dashboard counts & zero lingering containers verified")

    finally:
        if user_id is not None:
            db = SessionLocal()
            try:
                u = db.query(User).filter(User.id == user_id).first()
                if u:
                    for p in list(u.projects):
                        if p.storage_path:
                            shutil.rmtree(p.storage_path, ignore_errors=True)
                    db.delete(u)
                db.commit()
            finally:
                db.close()

    print("=" * 72)
    print("ALL 6/6 LIVE E2E WORKFLOW TESTS PASSED!")
    print("=" * 72)


if __name__ == "__main__":
    run_live_e2e()
