"""
Project API Router
Implements CRUD endpoints and secure ZIP upload handling for software projects:
- POST   /api/projects/upload      (Secure ZIP upload, extraction, and validation)
- POST   /api/projects             (Manual project record creation)
- GET    /api/projects             (List user's projects)
- GET    /api/projects/{id}        (Retrieve project details)
- PUT    /api/projects/{id}        (Update project details)
- DELETE /api/projects/{id}        (Delete project record)
"""
from typing import List
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.project import Project
from app.models.user import User
from app.models.test_execution import TestExecution, TestCaseResultRecord
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.schemas.analysis import ProjectAnalysisResponse
from app.schemas.execution import (
    TestCaseResult,
    TestExecutionHistoryItem,
    TestExecutionHistoryResponse,
    TestExecutionResponse,
    TestSummary,
)
from app.api.deps import get_current_user
from app.services.upload_service import process_project_upload
from app.services.project_analyzer import analyze_extracted_project
from app.services.execution_service import execution_service
from app.services.result_parser import (
    MAX_FAILURE_MESSAGE_CHARS,
    MAX_TRACEBACK_CHARS,
    _truncate,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "/upload",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and securely validate a Python project ZIP"
)
async def upload_project_zip(
    file: UploadFile = File(..., description="ZIP archive containing Python project (src/, tests/, requirements.txt)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """
    Authenticated ZIP Project Upload Pipeline:
    1. Validates upload size (<= 10 MB) via bounded streaming.
    2. Inspects ZIP header magic bytes (PK\\x03\\x04).
    3. Defends against Zip Slip (Path Traversal), Zip Bombs, and Symlinks.
    4. Safely extracts files into a dedicated internal directory: uploads/projects/user_{id}/{uuid}/
    5. Statically validates project layout: verifies src/, tests/, Python files, and Pytest files.
    6. Persists project metadata to SQLite and links it to the authenticated user.
    """
    original_filename, storage_path, validation = await process_project_upload(
        file=file,
        user_id=current_user.id
    )

    # Derive clean display project name from filename
    project_name = original_filename
    if project_name.lower().endswith(".zip"):
        project_name = project_name[:-4]

    # Create persisted database record
    new_project = Project(
        name=project_name,
        description=f"Uploaded ZIP project archive: {original_filename}",
        language=validation.get("language", "Python"),
        status="Validated",
        user_id=current_user.id,
        original_filename=original_filename,
        storage_path=storage_path,
        source_file_count=validation.get("source_files", 0),
        test_file_count=validation.get("test_files", 0),
        validation_status="Valid"
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return new_project


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project record manually"
)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """
    Creates a new project record manually in SQLite owned by the authenticated user.
    """
    new_project = Project(
        name=payload.name,
        description=payload.description,
        language=payload.language,
        status="Uploaded",
        user_id=current_user.id,
        validation_status="Pending"
    )
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return new_project


@router.get(
    "",
    response_model=List[ProjectResponse],
    status_code=status.HTTP_200_OK,
    summary="Get all projects owned by the current user"
)
def get_all_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[ProjectResponse]:
    """
    Retrieves all projects owned by the currently authenticated user.
    Users cannot view projects belonging to other users.
    """
    projects = (
        db.query(Project)
        .filter(Project.user_id == current_user.id)
        .order_by(Project.created_at.desc())
        .all()
    )
    return projects


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single project by ID (Authorized)"
)
def get_project_by_id(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """
    Retrieves a single project by its primary key ID.
    Raises 404 if not found or 403 if owned by another user.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    if project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have permission to view this project."
        )

    return project


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an existing project (Authorized)"
)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """
    Updates mutable fields of an existing project owned by the current user.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    if project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have permission to modify this project."
        )

    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description
    if payload.language is not None:
        project.language = payload.language
    if payload.status is not None:
        project.status = payload.status

    db.commit()
    db.refresh(project)
    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a project by ID (Authorized)"
)
def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deletes a project record from SQLite owned by the current user.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    if project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have permission to delete this project."
        )

    db.delete(project)
    db.commit()
    return {
        "success": True,
        "message": f"Project '{project.name}' (ID #{project_id}) was successfully deleted.",
        "id": project_id
    }


@router.post(
    "/{project_id}/analyze",
    response_model=ProjectAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Statically analyze an uploaded project structure, AST syntax, and test candidates"
)
def analyze_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ProjectAnalysisResponse:
    """
    Statically analyzes an uploaded project without executing any code:
    - Verifies src/ and tests/ hierarchy
    - Discovers Python files, test files, dependencies, and README
    - Validates syntax using Python AST (ast.parse)
    - Discovers test functions, classes, and methods matching Pytest conventions
    - Inspects requirements.txt for pytest declaration
    - Updates project status to 'Analyzed' and synchronizes file counts
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    if project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have permission to analyze this project."
        )

    if not project.storage_path or not Path(project.storage_path).exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project storage path does not exist on disk or files have not been uploaded."
        )

    analysis_result = analyze_extracted_project(
        storage_dir=Path(project.storage_path),
        project_id=project.id,
        project_name=project.name
    )

    # Update project record status and file metrics in SQLite
    project.status = "Analyzed"
    project.source_file_count = analysis_result.source_file_count
    project.test_file_count = analysis_result.test_file_count
    project.validation_status = (
        "Valid" if analysis_result.structure_valid and analysis_result.syntax_error_count == 0 else "Invalid"
    )
    db.commit()
    db.refresh(project)

    return analysis_result


@router.post(
    "/{project_id}/run-tests",
    response_model=TestExecutionResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute project automated tests inside an isolated Docker container"
)
def run_project_tests(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> TestExecutionResponse:
    """
    Executes Pytest tests for an uploaded, validated project inside an isolated Docker sandbox:
    1. Authenticates user and verifies project ownership.
    2. Validates that project has been uploaded and extracted.
    3. Verifies project structure (src/ and tests/ directories present).
    4. Delegates to ExecutionService, mounting the project read-only inside Docker.
    5. Runs predefined Pytest command under strict security constraints.
    6. Collects, parses, and returns structured test results (passed, failed, skipped).
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found."
        )

    if project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have permission to execute tests for this project."
        )

    if not project.storage_path or not Path(project.storage_path).exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project storage path does not exist on disk or files have not been uploaded."
        )

    if project.validation_status == "Invalid":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot execute tests: Project failed static structural or syntax validation."
        )

    # Execute tests via isolated execution service
    result = execution_service.run_project_tests(
        project_id=project.id,
        project_name=project.name,
        storage_path=project.storage_path
    )

    # Persist execution record & individual test case results in SQLite
    db_exec = TestExecution(
        project_id=project.id,
        user_id=current_user.id,
        status=result.status,
        total_tests=result.summary.total,
        passed_tests=result.summary.passed,
        failed_tests=result.summary.failed,
        skipped_tests=result.summary.skipped,
        error_tests=result.summary.errors,
        duration_seconds=result.duration_seconds,
        exit_code=result.exit_code,
        error_message=_truncate(result.error_message, MAX_FAILURE_MESSAGE_CHARS),
    )
    db.add(db_exec)
    db.flush()

    cases = result.tests or result.test_cases
    for tc in cases:
        db.add(
            TestCaseResultRecord(
                execution_id=db_exec.id,
                nodeid=tc.nodeid[:300],
                name=tc.name[:150],
                file=tc.file[:255],
                outcome=tc.outcome[:30],
                duration_seconds=tc.duration_seconds,
                failure_message=_truncate(tc.failure_message, MAX_FAILURE_MESSAGE_CHARS),
                traceback=_truncate(tc.traceback, MAX_TRACEBACK_CHARS),
            )
        )

    # Synchronize project status in SQLite
    if result.status in ("completed", "failed"):
        project.status = "Tested"

    db.commit()
    db.refresh(db_exec)
    result.execution_id = str(db_exec.id)

    return result


def _get_owned_project(project_id: int, current_user: User, db: Session) -> Project:
    """Retrieves a project and verifies existence (404) and ownership (403)."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found.",
        )
    if project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have permission to access this project's executions.",
        )
    return project


@router.get(
    "/{project_id}/executions",
    response_model=TestExecutionHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="List historical test executions for a project (Latest first, paginated)",
)
def list_project_executions(
    project_id: int,
    skip: int = Query(0, ge=0, description="Number of execution records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Maximum execution records to return"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TestExecutionHistoryResponse:
    """
    Returns paginated historical test execution summaries for an owned project,
    ordered from newest to oldest. Never exposes internal paths or Docker info.
    """
    _get_owned_project(project_id, current_user, db)

    base_query = db.query(TestExecution).filter(TestExecution.project_id == project_id)
    total = base_query.count()
    rows = (
        base_query.order_by(TestExecution.created_at.desc(), TestExecution.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    items = [
        TestExecutionHistoryItem(
            execution_id=row.id,
            project_id=row.project_id,
            status=row.status,
            summary=TestSummary(
                total=row.total_tests,
                passed=row.passed_tests,
                failed=row.failed_tests,
                skipped=row.skipped_tests,
                errors=row.error_tests,
            ),
            duration_seconds=row.duration_seconds,
            exit_code=row.exit_code,
            error_message=row.error_message,
            created_at=row.created_at,
        )
        for row in rows
    ]

    return TestExecutionHistoryResponse(
        project_id=project_id,
        total=total,
        skip=skip,
        limit=limit,
        executions=items,
    )


@router.get(
    "/{project_id}/executions/{execution_id}",
    response_model=TestExecutionResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve full structured results for a specific historical test execution",
)
def get_project_execution_detail(
    project_id: int,
    execution_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TestExecutionResponse:
    """
    Retrieves a persisted test execution and all its individual test case results.
    Enforces authentication and project ownership.
    """
    project = _get_owned_project(project_id, current_user, db)

    db_exec = (
        db.query(TestExecution)
        .filter(TestExecution.id == execution_id, TestExecution.project_id == project_id)
        .first()
    )
    if not db_exec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution #{execution_id} not found for Project #{project_id}.",
        )

    test_cases = [
        TestCaseResult(
            nodeid=tc.nodeid,
            name=tc.name,
            file=tc.file,
            outcome=tc.outcome,
            duration_seconds=tc.duration_seconds,
            failure_message=tc.failure_message,
            traceback=tc.traceback,
        )
        for tc in db_exec.test_cases
    ]

    return TestExecutionResponse(
        execution_id=str(db_exec.id),
        project_id=project.id,
        project_name=project.name,
        status=db_exec.status,
        summary=TestSummary(
            total=db_exec.total_tests,
            passed=db_exec.passed_tests,
            failed=db_exec.failed_tests,
            skipped=db_exec.skipped_tests,
            errors=db_exec.error_tests,
        ),
        total_tests=db_exec.total_tests,
        passed_tests=db_exec.passed_tests,
        failed_tests=db_exec.failed_tests,
        skipped_tests=db_exec.skipped_tests,
        error_tests=db_exec.error_tests,
        duration_seconds=db_exec.duration_seconds,
        exit_code=db_exec.exit_code,
        tests=test_cases,
        test_cases=test_cases,
        stdout="",
        stderr="",
        timed_out=(db_exec.status == "timed_out"),
        execution_timestamp=db_exec.created_at,
        executed_at=db_exec.created_at.isoformat(),
        error_message=db_exec.error_message,
    )
