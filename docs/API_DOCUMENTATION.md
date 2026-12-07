# TestPilot – API Documentation

All endpoints are served under `/api` (except root `/` and Swagger UI `/docs`). Protected routes require `Authorization: Bearer <jwt_token>`.

---

## 1. System & Health Endpoints (`backend/app/api/routes.py`, `docker_routes.py`)

| Method | URL | Auth | Purpose | Responses |
|---|---|---|---|---|
| `GET` | `/` | No | Root API index | `200 OK` |
| `GET` | `/api/health` | No | Backend health check (`{"status": "healthy", ...}`) | `200 OK` |
| `GET` | `/api/info` | No | Application metadata & version | `200 OK` |
| `GET` | `/api/docker/health` | No | Docker daemon & `testpilot-runner:latest` status | `200 OK` |

---

## 2. Authentication Endpoints (`backend/app/api/auth.py`)

### `POST /api/auth/register`
- **Auth:** None
- **Body (JSON):** `{"username": "student1", "email": "s1@uni.edu", "password": "Password123!"}`
- **Success (`201 Created`):** `{"id": 1, "username": "student1", "email": "s1@uni.edu", "created_at": "..."}`
- **Errors:** `400 Bad Request` (duplicate username/email), `422 Unprocessable Entity` (validation error)

### `POST /api/auth/login`
- **Auth:** None (OAuth2 form-urlencoded: `username` accepts username or email, `password`)
- **Success (`200 OK`):** `{"access_token": "<jwt>", "token_type": "bearer"}`
- **Errors:** `401 Unauthorized` (invalid credentials)

### `GET /api/auth/me`
- **Auth:** Required (Bearer JWT)
- **Success (`200 OK`):** User profile (`id`, `username`, `email`, `created_at`; never returns `hashed_password`)
- **Errors:** `401 Unauthorized`

---

## 3. Project Management, Upload, Analysis & Execution (`backend/app/api/projects.py`)

### `POST /api/projects`
- **Auth:** Required
- **Body (JSON):** `{"name": "Calc App", "description": "...", "language": "Python"}`
- **Success (`201 Created`):** `ProjectResponse` (includes `total_executions`, `latest_execution_status`; excludes `storage_path`)
- **Errors:** `401`, `422`

### `POST /api/projects/upload`
- **Auth:** Required
- **Body:** `multipart/form-data` with `file` (`.zip` <= 10 MB, containing `src/*.py` and `tests/test_*.py`)
- **Success (`201 Created`):** `ProjectResponse` with `status="Validated"`, `validation_status="Valid"`
- **Errors:** `400` (bad ZIP, Zip Slip, Zip Bomb, symlink, invalid layout), `401`, `413` (> 10 MB)

### `GET /api/projects`
- **Auth:** Required
- **Query Params:** `search` (optional), `language` (optional), `status` (optional), `sort` (`newest` | `oldest` | `name_asc` | `name_desc`)
- **Success (`200 OK`):** `List[ProjectResponse]` scoped to `current_user.id`
- **Errors:** `401`, `422`

### `GET /api/projects/{project_id}`
- **Auth:** Required (owner only)
- **Success (`200 OK`):** `ProjectResponse`
- **Errors:** `401`, `403 Forbidden`, `404 Not Found`

### `PUT /api/projects/{project_id}`
- **Auth:** Required (owner only)
- **Body (JSON):** Partial/full `{"name", "description", "language", "status"}`
- **Success (`200 OK`):** Updated `ProjectResponse`
- **Errors:** `401`, `403`, `404`, `422`

### `POST /api/projects/{project_id}/archive`
- **Auth:** Required (owner only)
- **Purpose:** Sets `status="Archived"` while preserving execution history.
- **Success (`200 OK`):** `ProjectResponse`
- **Errors:** `401`, `403`, `404`

### `DELETE /api/projects/{project_id}`
- **Auth:** Required (owner only)
- **Purpose:** Permanently deletes project, cascaded executions, and extracted disk directory.
- **Success (`200 OK`):** `{"success": true, "message": "...", "id": 1}`
- **Errors:** `401`, `403`, `404`

### `POST /api/projects/{project_id}/analyze`
- **Auth:** Required (owner only)
- **Success (`200 OK`):** `ProjectAnalysisResponse` (structure validity, file counts, AST test candidates, syntax errors, dependencies, warnings)
- **Errors:** `400` (no uploaded files), `401`, `403`, `404`

### `POST /api/projects/{project_id}/run-tests`
- **Auth:** Required (owner only)
- **Success (`200 OK`):** `TestExecutionResponse` (`execution_id`, `status`, `summary`, `duration_seconds`, `exit_code`, `tests`, `stdout`, `stderr`, `timed_out`, `error_message`)
- **Errors:** `400` (missing storage or invalid static validation), `401`, `403`, `404`, `500`

### `GET /api/projects/{project_id}/executions`
- **Auth:** Required (owner only)
- **Query Params:** `page` (default `1`), `page_size` (default `10`, max `50`)
- **Success (`200 OK`):** `TestExecutionHistoryResponse` (`items`, `total`, `page`, `page_size`, `total_pages`, `statistics`)
- **Errors:** `401`, `403`, `404`

### `GET /api/projects/{project_id}/executions/{execution_id}`
- **Auth:** Required (owner only)
- **Success (`200 OK`):** `TestExecutionResponse` with persisted `tests` list
- **Errors:** `401`, `403`, `404`

### `GET /api/projects/{project_id}/executions/{execution_id}/report`
- **Auth:** Required (owner only)
- **Success (`200 OK`):** Binary PDF (`Content-Type: application/pdf`, `Content-Disposition: attachment; filename="testpilot-report-{execution_id}.pdf"`)
- **Errors:** `401`, `403`, `404`, `500`

---

## 4. Dashboard & Cross-Project Executions (`backend/app/api/dashboard.py`)

### `GET /api/dashboard/summary`
- **Auth:** Required
- **Success (`200 OK`):** `DashboardSummaryResponse` (`total_projects`, `total_executions`, `successful_executions`, `executions_with_failed_tests`, `timed_out_executions`, `infrastructure_error_executions`, `recent_activity`)

### `GET /api/dashboard/analytics`
- **Auth:** Required
- **Query Params:** `range` (`7d` | `30d` | `all`, default `7d`)
- **Success (`200 OK`):** `DashboardAnalyticsResponse` (`range`, `summary` with `success_rate`, `execution_trends`, `test_distribution`, `project_activity`)

### `GET /api/executions`
- **Auth:** Required
- **Query Params:** `page` (`>= 1`), `page_size` (`1..50`), `search` (project name or `#id`), `status` (`completed` | `failed_tests` | `timed_out` | `infrastructure_error`), `range` (`7d` | `30d` | `all`), `sort` (`newest` | `oldest`)
- **Success (`200 OK`):** `UserExecutionHistoryResponse` (`items`, `total`, `page`, `page_size`, `total_pages`)
