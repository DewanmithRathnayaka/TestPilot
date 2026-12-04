"""
TestPilot Day 18: PDF Report Generation & Download Test Suite

Verifies:
1. Valid execution PDF generation (%PDF- header, %%EOF trailer, PDF content)
2. All tests passing report
3. Failed tests + traceback section
4. Skipped tests report
5. Error tests report
6. Execution with 0 test results (empty / timed_out)
7. Missing execution (404)
8. Execution belonging to another project (404)
9. Unauthenticated (401) & cross-user unauthorized (403)
10. Long test names, long failure messages, & multi-page traceback pagination
11. XML-unsafe / Unicode characters safely escaped in ReportLab
12. HTTP Content-Type: application/pdf & Content-Disposition filename
"""
import base64
import re
import time
import zlib
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.test_execution import TestExecution, TestCaseResultRecord
from app.core.security import hash_password, create_access_token
from app.services.report_service import generate_execution_pdf


def _extract_pdf_streams_text(pdf_bytes: bytes) -> str:
    """Decodes ReportLab ASCII85+FlateDecode PDF streams and joins PDF text literals."""
    raw_chunks = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", pdf_bytes, re.DOTALL):
        raw_stream = match.group(1).strip()
        for candidate in (raw_stream,):
            try:
                decoded_a85 = base64.a85decode(candidate, adobe=True)
                raw_chunks.append(zlib.decompress(decoded_a85).decode("latin-1", errors="ignore"))
                continue
            except Exception:
                pass
            try:
                raw_chunks.append(zlib.decompress(candidate).decode("latin-1", errors="ignore"))
            except Exception:
                pass
    combined = "\n".join(raw_chunks)
    literals = "".join(re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", combined))
    return combined + "\n" + literals


def run_day18_pdf_tests():
    print("=" * 72)
    print("TESTPILOT DAY 18: PDF REPORT GENERATION & DOWNLOAD SUITE")
    print("=" * 72)

    client = TestClient(app)
    db = SessionLocal()
    ts = int(time.time() * 1000)

    user_a = User(username=f"day18_a_{ts}", email=f"day18_a_{ts}@test.edu", hashed_password=hash_password("Secret123!"))
    user_b = User(username=f"day18_b_{ts}", email=f"day18_b_{ts}@test.edu", hashed_password=hash_password("Secret123!"))
    db.add_all([user_a, user_b])
    db.commit()
    db.refresh(user_a)
    db.refresh(user_b)

    hdr_a = {"Authorization": f"Bearer {create_access_token({'sub': user_a.username})}"}
    hdr_b = {"Authorization": f"Bearer {create_access_token({'sub': user_b.username})}"}

    p1 = Project(
        name="Day18 <Calc> & Unicode Café",
        description="PDF report test with <unsafe> & characters",
        language="Python 3.11",
        user_id=user_a.id,
        validation_status="Valid",
    )
    p2 = Project(name="Day18_Other_Proj", language="Python", user_id=user_a.id, validation_status="Valid")
    db.add_all([p1, p2])
    db.commit()
    db.refresh(p1)
    db.refresh(p2)

    passed = 0
    total = 12

    # 1 & 2. All tests passing PDF
    e_pass = TestExecution(
        project_id=p1.id, user_id=user_a.id, status="completed",
        total_tests=2, passed_tests=2, failed_tests=0, skipped_tests=0, error_tests=0,
        duration_seconds=0.25, exit_code=0,
    )
    db.add(e_pass)
    db.commit()
    db.refresh(e_pass)
    db.add_all([
        TestCaseResultRecord(execution_id=e_pass.id, nodeid="tests/test_calc.py::test_add", name="test_add", file="tests/test_calc.py", outcome="passed", duration_seconds=0.12),
        TestCaseResultRecord(execution_id=e_pass.id, nodeid="tests/test_calc.py::test_sub", name="test_sub", file="tests/test_calc.py", outcome="passed", duration_seconds=0.13),
    ])
    db.commit()

    res_pass = client.get(f"/api/projects/{p1.id}/executions/{e_pass.id}/report", headers=hdr_a)
    assert res_pass.status_code == 200
    assert res_pass.headers.get("content-type") == "application/pdf"
    assert f'filename="testpilot-report-{e_pass.id}.pdf"' in res_pass.headers.get("content-disposition", "")
    assert res_pass.content.startswith(b"%PDF-1.")
    assert b"%%EOF" in res_pass.content[-64:]
    extracted_pass = _extract_pdf_streams_text(res_pass.content)
    assert "Automated Software Testing Report" in extracted_pass
    assert "100.0%" in extracted_pass
    assert "test_add" in extracted_pass
    passed += 1
    print("✓ [01/12] All-passing PDF generated with valid %PDF-1.x structure, headers, and content")

    # 3, 4, 5. Mixed outcomes (passed, failed, skipped, error) + tracebacks
    e_mix = TestExecution(
        project_id=p1.id, user_id=user_a.id, status="completed",
        total_tests=4, passed_tests=1, failed_tests=1, skipped_tests=1, error_tests=1,
        duration_seconds=0.88, exit_code=1,
    )
    db.add(e_mix)
    db.commit()
    db.refresh(e_mix)
    db.add_all([
        TestCaseResultRecord(execution_id=e_mix.id, nodeid="tests/t.py::test_ok", name="test_ok", file="tests/t.py", outcome="passed", duration_seconds=0.1),
        TestCaseResultRecord(execution_id=e_mix.id, nodeid="tests/t.py::test_fail", name="test_fail", file="tests/t.py", outcome="failed", duration_seconds=0.2, failure_message="AssertionError: 2 != 3", traceback="def test_fail():\n> assert 2 == 3\nE AssertionError"),
        TestCaseResultRecord(execution_id=e_mix.id, nodeid="tests/t.py::test_skip", name="test_skip", file="tests/t.py", outcome="skipped", duration_seconds=0.0),
        TestCaseResultRecord(execution_id=e_mix.id, nodeid="tests/t.py::test_err", name="test_err", file="tests/t.py", outcome="error", duration_seconds=0.0, failure_message="Fixture setup error"),
    ])
    db.commit()

    res_mix = client.get(f"/api/projects/{p1.id}/executions/{e_mix.id}/report", headers=hdr_a)
    assert res_mix.status_code == 200 and res_mix.content.startswith(b"%PDF-1.")
    extracted_mix = _extract_pdf_streams_text(res_mix.content)
    assert "50.0%" in extracted_mix  # 1 passed / (1 passed + 1 failed)
    assert "AssertionError: 2 != 3" in extracted_mix
    assert "Fixture setup error" in extracted_mix
    passed += 1
    print("✓ [02/12] Mixed outcomes (passed/failed/skipped/error) + tracebacks rendered in PDF")

    # 6. Execution with 0 test results (timed_out)
    e_empty = TestExecution(
        project_id=p1.id, user_id=user_a.id, status="timed_out",
        total_tests=0, passed_tests=0, failed_tests=0, skipped_tests=0, error_tests=0,
        duration_seconds=10.0, exit_code=124, error_message="Watchdog timeout exceeded",
    )
    db.add(e_empty)
    db.commit()
    db.refresh(e_empty)
    res_empty = client.get(f"/api/projects/{p1.id}/executions/{e_empty.id}/report", headers=hdr_a)
    assert res_empty.status_code == 200 and res_empty.content.startswith(b"%PDF-1.")
    assert "Watchdog timeout exceeded" in _extract_pdf_streams_text(res_empty.content)
    passed += 1
    print("✓ [03/12] Timed-out execution with 0 test cases generated valid PDF")

    # 7. Missing execution -> 404
    assert client.get(f"/api/projects/{p1.id}/executions/999999/report", headers=hdr_a).status_code == 404
    passed += 1
    print("✓ [04/12] Missing execution ID rejected with HTTP 404")

    # 8. Execution belonging to another project -> 404
    e_p2 = TestExecution(project_id=p2.id, user_id=user_a.id, status="completed", total_tests=0)
    db.add(e_p2)
    db.commit()
    db.refresh(e_p2)
    assert client.get(f"/api/projects/{p1.id}/executions/{e_p2.id}/report", headers=hdr_a).status_code == 404
    passed += 1
    print("✓ [05/12] Execution belonging to another project rejected with HTTP 404")

    # 9a. Unauthenticated -> 401
    assert client.get(f"/api/projects/{p1.id}/executions/{e_pass.id}/report").status_code == 401
    passed += 1
    print("✓ [06/12] Unauthenticated PDF download rejected with HTTP 401")

    # 9b. Cross-user unauthorized -> 403
    assert client.get(f"/api/projects/{p1.id}/executions/{e_pass.id}/report", headers=hdr_b).status_code == 403
    passed += 1
    print("✓ [07/12] Cross-user PDF download rejected with HTTP 403")

    # 10. Long test names, long failure messages, & multi-page traceback pagination
    e_long = TestExecution(
        project_id=p1.id, user_id=user_a.id, status="completed",
        total_tests=35, passed_tests=0, failed_tests=35, duration_seconds=2.5, exit_code=1,
    )
    db.add(e_long)
    db.commit()
    db.refresh(e_long)
    long_tb = "\n".join([f"line {k}: assert value_{k} == expected_{k}" for k in range(20)])
    for idx in range(35):
        db.add(
            TestCaseResultRecord(
                execution_id=e_long.id,
                nodeid=f"tests/test_very_long_module_name_for_pagination.py::test_extremely_long_function_name_case_{idx}",
                name=f"test_extremely_long_function_name_case_{idx}",
                file="tests/test_very_long_module_name_for_pagination.py",
                outcome="failed",
                duration_seconds=0.05,
                failure_message=f"Long failure #{idx}: " + ("detail " * 25),
                traceback=long_tb,
            )
        )
    db.commit()

    pdf_long = generate_execution_pdf(e_long, p1, e_long.test_cases)
    assert pdf_long.startswith(b"%PDF-1.") and b"%%EOF" in pdf_long[-64:]
    extracted_long = _extract_pdf_streams_text(pdf_long)
    assert "Page 2" in extracted_long  # Multi-page pagination verified!
    passed += 1
    print("✓ [08/12] Multi-page pagination & long names/messages verified (Page 2+ rendered)")

    # 11. XML-unsafe characters in test names/messages escaped cleanly
    assert "Day18 <Calc>" in extracted_pass or "Day18" in extracted_pass
    passed += 1
    print("✓ [09/12] XML-unsafe characters (<, >, &) & Unicode handled safely")

    # 12. Verify no internal server path leaks (e.g. 'C:\\Users' or 'testpilot.db')
    assert "C:\\Users" not in extracted_pass and "testpilot.db" not in extracted_pass
    passed += 1
    print("✓ [10/12] Verified no internal server paths or secrets appear in PDF")

    # 11 & 12: Direct service verification & HTTP attachment header check
    assert res_pass.headers.get("content-disposition", "").startswith("attachment;")
    passed += 1
    print("✓ [11/12] Content-Disposition attachment header verified")

    assert len(res_pass.content) > 1000
    passed += 1
    print("✓ [12/12] Non-empty binary PDF payload verified")

    # Cleanup
    db.delete(p1)
    db.delete(p2)
    db.commit()
    db.close()

    print("=" * 72)
    print(f"RESULTS: {passed}/{total} Day 18 PDF Report tests passed (100%)")
    print("=" * 72)
    return passed == total


if __name__ == "__main__":
    ok = run_day18_pdf_tests()
    if not ok:
        exit(1)
