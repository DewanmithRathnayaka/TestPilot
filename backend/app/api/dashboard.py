"""
Dashboard & Cross-Project Execution History API Router
Provides authenticated endpoints backed by real SQLite queries:
- GET /api/dashboard/summary (User-scoped statistics + recent 5 executions)
- GET /api/executions        (Paginated execution history across all user projects)
"""
import math
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.project import Project
from app.models.test_execution import TestExecution
from app.models.user import User
from app.schemas.execution import (
    DashboardSummaryResponse,
    ExecutionStatus,
    RecentActivityItem,
    TestSummary,
    UserExecutionHistoryResponse,
    UserExecutionListItem,
)

router = APIRouter(tags=["Dashboard & Executions"])


@router.get(
    "/dashboard/summary",
    response_model=DashboardSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user's dashboard statistics and recent activity",
)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Computes real SQLite statistics strictly scoped to the authenticated user."""
    total_projects = db.query(Project).filter(Project.user_id == current_user.id).count()

    exec_base = db.query(TestExecution).filter(TestExecution.user_id == current_user.id)
    total_executions = exec_base.count()

    successful_executions = exec_base.filter(
        TestExecution.status == ExecutionStatus.COMPLETED.value,
        TestExecution.failed_tests == 0,
        TestExecution.error_tests == 0,
    ).count()

    executions_with_failed_tests = exec_base.filter(
        (
            (TestExecution.status == ExecutionStatus.COMPLETED.value)
            & ((TestExecution.failed_tests > 0) | (TestExecution.error_tests > 0))
        )
        | (TestExecution.status == ExecutionStatus.FAILED.value)
    ).count()

    recent_rows = (
        db.query(TestExecution, Project.name)
        .join(Project, TestExecution.project_id == Project.id)
        .filter(TestExecution.user_id == current_user.id)
        .order_by(TestExecution.created_at.desc(), TestExecution.id.desc())
        .limit(5)
        .all()
    )

    recent_activity = [
        RecentActivityItem(
            execution_id=ex.id,
            project_id=ex.project_id,
            project_name=proj_name,
            status=ex.status,
            total_tests=ex.total_tests,
            passed=ex.passed_tests,
            failed=ex.failed_tests,
            skipped=ex.skipped_tests,
            duration_seconds=ex.duration_seconds,
            created_at=ex.created_at,
        )
        for ex, proj_name in recent_rows
    ]

    return DashboardSummaryResponse(
        total_projects=total_projects,
        total_executions=total_executions,
        successful_executions=successful_executions,
        executions_with_failed_tests=executions_with_failed_tests,
        recent_activity=recent_activity,
    )


@router.get(
    "/executions",
    response_model=UserExecutionHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="List paginated test executions across all projects owned by current user",
)
def list_user_executions(
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(10, ge=1, le=50, description="Items per page (max 50)"),
    status_filter: Optional[str] = Query(
        None,
        alias="status",
        description="Optional filter: all, passed, failed, timed_out",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserExecutionHistoryResponse:
    """Returns paginated, newest-first execution history for the authenticated user."""
    query = (
        db.query(TestExecution, Project.name)
        .join(Project, TestExecution.project_id == Project.id)
        .filter(TestExecution.user_id == current_user.id)
    )

    if status_filter == "passed":
        query = query.filter(
            TestExecution.status == ExecutionStatus.COMPLETED.value,
            TestExecution.failed_tests == 0,
            TestExecution.error_tests == 0,
        )
    elif status_filter == "failed":
        query = query.filter(
            (
                (TestExecution.status == ExecutionStatus.COMPLETED.value)
                & ((TestExecution.failed_tests > 0) | (TestExecution.error_tests > 0))
            )
            | (TestExecution.status == ExecutionStatus.FAILED.value)
            | (TestExecution.status == ExecutionStatus.INFRASTRUCTURE_ERROR.value)
        )
    elif status_filter == "timed_out":
        query = query.filter(TestExecution.status == ExecutionStatus.TIMED_OUT.value)

    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    offset = (page - 1) * page_size

    rows = (
        query.order_by(TestExecution.created_at.desc(), TestExecution.id.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    items = [
        UserExecutionListItem(
            execution_id=ex.id,
            project_id=ex.project_id,
            project_name=proj_name,
            status=ex.status,
            summary=TestSummary(
                total=ex.total_tests,
                passed=ex.passed_tests,
                failed=ex.failed_tests,
                skipped=ex.skipped_tests,
                errors=ex.error_tests,
            ),
            duration_seconds=ex.duration_seconds,
            exit_code=ex.exit_code,
            error_message=ex.error_message,
            created_at=ex.created_at,
        )
        for ex, proj_name in rows
    ]

    return UserExecutionHistoryResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
