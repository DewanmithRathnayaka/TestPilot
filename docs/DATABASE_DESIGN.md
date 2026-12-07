# TestPilot – Database Design

TestPilot uses **SQLite** (`testpilot.db`) managed through **SQLAlchemy 2.1 ORM** (`backend/app/models/`). Foreign key enforcement is enabled per connection via `PRAGMA foreign_keys=ON` in `backend/app/db/session.py`.

---

## 1. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ projects : "owns (user_id)"
    users ||--o{ test_executions : "triggers (user_id)"
    projects ||--o{ test_executions : "has (project_id)"
    test_executions ||--o{ test_case_results : "contains (execution_id)"

    users {
        int id PK
        string username UK
        string email UK
        string hashed_password
        datetime created_at
    }

    projects {
        int id PK
        int user_id FK
        string name
        text description
        string language
        string status
        string original_filename
        string storage_path
        int source_file_count
        int test_file_count
        string validation_status
        datetime created_at
    }

    test_executions {
        int id PK
        int project_id FK
        int user_id FK
        string status
        int total_tests
        int passed_tests
        int failed_tests
        int skipped_tests
        int error_tests
        float duration_seconds
        int exit_code
        text error_message
        datetime created_at
    }

    test_case_results {
        int id PK
        int execution_id FK
        string nodeid
        string name
        string file
        string outcome
        float duration_seconds
        text failure_message
        text traceback
    }
```

---

## 2. Table Definitions

### `users` (`backend/app/models/user.py`)
- **Primary Key:** `id` (`Integer`, autoincrement)
- **Important Fields:** `username` (`String(50)`, unique, indexed), `email` (`String(120)`, unique, indexed), `hashed_password` (`String(255)`, Argon2id hash), `created_at` (`DateTime`)
- **Relationships:** `projects` (`cascade="all, delete-orphan"`), `executions` (`cascade="all, delete-orphan"`)

### `projects` (`backend/app/models/project.py`)
- **Primary Key:** `id` (`Integer`, autoincrement)
- **Foreign Key:** `user_id` (`Integer`, `ForeignKey("users.id", ondelete="CASCADE")`, indexed)
- **Important Fields:** `name` (`String(100)`), `description` (`Text`), `language` (`String(50)`, default `"Python"`), `status` (`String(50)`, e.g. `Uploaded`, `Validated`, `Analyzed`, `Tested`, `Archived`), `original_filename` (`String(255)`), `storage_path` (`String(500)`, never returned in API responses), `source_file_count` (`Integer`), `test_file_count` (`Integer`), `validation_status` (`String(50)`), `created_at` (`DateTime`)
- **Relationships:** `owner` (`User`), `executions` (`TestExecution`, `cascade="all, delete-orphan"`)

### `test_executions` (`backend/app/models/test_execution.py`)
- **Primary Key:** `id` (`Integer`, autoincrement)
- **Foreign Keys:** `project_id` (`ForeignKey("projects.id", ondelete="CASCADE")`), `user_id` (`ForeignKey("users.id", ondelete="CASCADE")`)
- **Important Fields:** `status` (`running`, `completed`, `failed`, `timed_out`, `infrastructure_error`), `total_tests`, `passed_tests`, `failed_tests`, `skipped_tests`, `error_tests`, `duration_seconds`, `exit_code`, `error_message` (truncated to 500 chars), `created_at`
- **Relationships:** `project` (`Project`), `user` (`User`), `test_cases` (`TestCaseResultRecord`, `cascade="all, delete-orphan"`)

### `test_case_results` (`backend/app/models/test_execution.py`)
- **Primary Key:** `id` (`Integer`, autoincrement)
- **Foreign Key:** `execution_id` (`ForeignKey("test_executions.id", ondelete="CASCADE")`)
- **Important Fields:** `nodeid` (`String(300)`), `name` (`String(150)`), `file` (`String(255)`), `outcome` (`passed`, `failed`, `skipped`, `error`), `duration_seconds`, `failure_message` (`Text`, <= 500 chars), `traceback` (`Text`, <= 4000 chars)

---

## 3. How Execution History Is Stored
1. When `POST /api/projects/{project_id}/run-tests` passes validation, FastAPI inserts a `TestExecution` row with `status="running"` and commits it.
2. `execution_service.run_project_tests()` runs Pytest inside Docker and returns a structured `TestExecutionResponse`.
3. FastAPI updates the `TestExecution` row with final counts/status/duration and inserts one `TestCaseResultRecord` per test case inside a single transaction.
4. Queries sort deterministically by `TestExecution.created_at DESC, TestExecution.id DESC`.
5. Archiving a project (`POST /api/projects/{id}/archive`) sets `status="Archived"` while preserving all execution history; permanent deletion (`DELETE /api/projects/{id}`) cascades to executions, test cases, and disk storage.
