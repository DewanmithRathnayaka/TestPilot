# TestPilot – PDF Report Generation & Downloading (Day 18)

## 1. Architecture & Flow
```text
SQLite (TestExecution + Project + TestCaseResultRecord)
  → FastAPI (GET /api/projects/{project_id}/executions/{execution_id}/report)
  → report_service.generate_execution_pdf() (ReportLab in-memory io.BytesIO)
  → HTTP Response (Content-Type: application/pdf, Content-Disposition: attachment)
  → React (Axios responseType: 'blob' → URL.createObjectURL → browser download)
```

---

## 2. Report Contents
1. **Report Header:** TestPilot branding, title (`Automated Software Testing Report`), Report ID (`RPT-{id}`), Execution ID, UTC generation timestamp.
2. **Project & Execution Information:** Project name, ID, description, language, creation date, execution timestamp, status, duration, exit code, and diagnostic notice if any.
3. **Execution Summary:** Total tests, Passed, Failed, Skipped, Errors, and **Test Success Rate** (`passed / (passed + failed) * 100`, matching Day 17).
4. **Visual Summary:** ReportLab `HorizontalBarChart` showing `Passed`, `Failed`, `Skipped`, and `Error` counts.
5. **Individual Test Results:** Repeating-header `Table` with wrapped text for Test Name, Outcome, Duration, and Failure Message.
6. **Failure & Error Details:** Dedicated section listing failed/error tests with failure messages and monospace tracebacks.
7. **Footer:** Page number (`Page X`) and TestPilot stored-results disclaimer on every page.

---

## 3. API Endpoint & Security
- **Endpoint:** `GET /api/projects/{project_id}/executions/{execution_id}/report`
- **Authentication & Authorization:** Requires valid JWT Bearer token; verifies `project.user_id == current_user.id` (`403 Forbidden` otherwise) and `execution.project_id == project_id` (`404 Not Found` otherwise).
- **Content-Type & Filename:** `application/pdf` with `Content-Disposition: attachment; filename="testpilot-report-{execution_id}.pdf"`.
- **Untrusted Input Safety:** All user-supplied strings are escaped via `xml.sax.saxutils.escape()` before ReportLab XML `Paragraph` parsing, bounded at `MAX_REPORT_TEST_ROWS = 500` and `MAX_TRACEBACK_PREVIEW_CHARS = 3500`, and generated strictly in-memory (`io.BytesIO`) without executing uploaded code.

---

## 4. Testing
Run the Day 18 PDF test suite:
```powershell
$env:PYTHONPATH = "backend"
backend\.venv\Scripts\python.exe backend/test_pdf_reports.py
```
