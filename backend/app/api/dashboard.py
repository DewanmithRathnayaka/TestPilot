"""
Dashboard & Cross-Project Execution History API Router
Provides authenticated endpoints backed by real SQLite queries:
- GET /api/dashboard/summary (User-scoped statistics + recent 5 executions)
- GET /api/executions        (Paginated execution history across all user projects)
"""
import math
from datetime import datetime, timedelta, timezone
from typing import Dict, Literal, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.project import Project
from app.models.test_execution import TestCaseResultRecord, TestExecution
from app.models.user import User
from app.schemas.execution import (
    AnalyticsSummary,
    DashboardAnalyticsResponse,
    DashboardSummaryResponse,
    ExecutionStatus,
    ExecutionTrendPoint,
    ProjectActivityItem,
    RecentActivityItem,
    TestDistributionItem,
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
        description="Optional filter: all, completed, passed, failed_tests, failed, timed_out, infrastructure_error",
    ),
    search: Optional[str] = Query(None, max_length=100, description="Search by project name or execution ID"),
    date_range: Literal["7d", "30d", "all"] = Query("all", alias="range", description="Date range: 7d, 30d, or all"),
    sort: Literal["newest", "oldest"] = Query("newest", description="Sort order: newest or oldest"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserExecutionHistoryResponse:
    """Returns paginated execution history for the authenticated user with search, filters, and sorting."""
    query = (
        db.query(TestExecution, Project.name)
        .join(Project, TestExecution.project_id == Project.id)
        .filter(TestExecution.user_id == current_user.id)
    )

    if search and search.strip():
        raw_q = search.strip()
        id_str = raw_q.lstrip("#")
        if id_str.isdigit():
            query = query.filter(
                (TestExecution.id == int(id_str)) | (Project.name.ilike(f"%{raw_q}%"))
            )
        else:
            query = query.filter(Project.name.ilike(f"%{raw_q}%"))

    if date_range in ("7d", "30d"):
        days = 6 if date_range == "7d" else 29
        start_dt = datetime.combine(
            datetime.now(timezone.utc).date() - timedelta(days=days),
            datetime.min.time(),
            tzinfo=timezone.utc,
        )
        query = query.filter(TestExecution.created_at >= start_dt)

    if status_filter in ("passed", "completed"):
        query = query.filter(
            TestExecution.status == ExecutionStatus.COMPLETED.value,
            TestExecution.failed_tests == 0,
            TestExecution.error_tests == 0,
        )
    elif status_filter == "failed_tests":
        query = query.filter(
            TestExecution.status == ExecutionStatus.COMPLETED.value,
            (TestExecution.failed_tests > 0) | (TestExecution.error_tests > 0),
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
    elif status_filter == "infrastructure_error":
        query = query.filter(TestExecution.status == ExecutionStatus.INFRASTRUCTURE_ERROR.value)

    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    offset = (page - 1) * page_size

    order_clauses = (
        (TestExecution.created_at.asc(), TestExecution.id.asc())
        if sort == "oldest"
        else (TestExecution.created_at.desc(), TestExecution.id.desc())
    )

    rows = (
        query.order_by(*order_clauses)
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


@router.get(
    "/dashboard/analytics",
    response_model=DashboardAnalyticsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get aggregated KPIs, execution trends, test distribution, and project activity",
)
def get_dashboard_analytics(
    date_range: Literal["7d", "30d", "all"] = Query(
        "7d",
        alias="range",
        description="Date range filter: 7d, 30d, or all",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardAnalyticsResponse:
    """
    Aggregates real SQLite execution and TestCaseResultRecord data for the
    authenticated user using efficient SQL grouping (no N+1 queries).
    """
    now_utc = datetime.now(timezone.utc)
    today_date = now_utc.date()
    start_dt: Optional[datetime] = None
    num_days: Optional[int] = None

    if date_range == "7d":
        num_days = 7
        start_dt = datetime.combine(today_date - timedelta(days=6), datetime.min.time(), tzinfo=timezone.utc)
    elif date_range == "30d":
        num_days = 30
        start_dt = datetime.combine(today_date - timedelta(days=29), datetime.min.time(), tzinfo=timezone.utc)

    total_projects = db.query(func.count(Project.id)).filter(Project.user_id == current_user.id).scalar() or 0

    # 1. Aggregated Summary KPIs
    exec_filters = [TestExecution.user_id == current_user.id]
    if start_dt is not None:
        exec_filters.append(TestExecution.created_at >= start_dt)

    agg_row = (
        db.query(
            func.count(TestExecution.id),
            func.coalesce(
                func.sum(
                    case(
                        (
                            (TestExecution.status == ExecutionStatus.COMPLETED.value)
                            & (TestExecution.failed_tests == 0)
                            & (TestExecution.error_tests == 0),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            (
                                (TestExecution.status == ExecutionStatus.COMPLETED.value)
                                & ((TestExecution.failed_tests > 0) | (TestExecution.error_tests > 0))
                            )
                            | (TestExecution.status == ExecutionStatus.FAILED.value),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(func.sum(TestExecution.passed_tests), 0),
            func.coalesce(func.sum(TestExecution.failed_tests), 0),
            func.coalesce(func.sum(TestExecution.skipped_tests), 0),
            func.coalesce(func.sum(TestExecution.error_tests), 0),
        )
        .filter(*exec_filters)
        .one()
    )

    total_execs, succ_execs, fail_execs, passed_cnt, failed_cnt, skipped_cnt, error_cnt = [
        int(v or 0) for v in agg_row
    ]

    # Test Success Rate = Passed / (Passed + Failed) * 100 (excludes skipped & error)
    denom = passed_cnt + failed_cnt
    success_rate = round((passed_cnt / denom) * 100.0, 1) if denom > 0 else 0.0

    summary = AnalyticsSummary(
        total_projects=int(total_projects),
        total_executions=total_execs,
        successful_executions=succ_execs,
        executions_with_failed_tests=fail_execs,
        passed_tests=passed_cnt,
        failed_tests=failed_cnt,
        skipped_tests=skipped_cnt,
        error_tests=error_cnt,
        success_rate=success_rate,
    )

    # 2. Execution Trends grouped by date
    date_col = func.date(TestExecution.created_at)
    trend_rows = (
        db.query(
            date_col.label("day"),
            func.count(TestExecution.id),
            func.coalesce(
                func.sum(
                    case(
                        (
                            (TestExecution.status == ExecutionStatus.COMPLETED.value)
                            & (TestExecution.failed_tests == 0)
                            & (TestExecution.error_tests == 0),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            (
                                (TestExecution.status == ExecutionStatus.COMPLETED.value)
                                & ((TestExecution.failed_tests > 0) | (TestExecution.error_tests > 0))
                            )
                            | (TestExecution.status == ExecutionStatus.FAILED.value),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .filter(*exec_filters)
        .group_by(date_col)
        .order_by(date_col.asc())
        .all()
    )

    trend_map: Dict[str, ExecutionTrendPoint] = {}
    for day_str, cnt, p_cnt, f_cnt in trend_rows:
        if day_str:
            trend_map[str(day_str)] = ExecutionTrendPoint(
                date=str(day_str),
                executions=int(cnt or 0),
                passed_executions=int(p_cnt or 0),
                failed_executions=int(f_cnt or 0),
            )

    execution_trends = []
    if num_days is not None:
        for offset in range(num_days - 1, -1, -1):
            d_str = (today_date - timedelta(days=offset)).isoformat()
            execution_trends.append(
                trend_map.get(d_str, ExecutionTrendPoint(date=d_str))
            )
    else:
        for d_str in sorted(trend_map.keys()):
            execution_trends.append(trend_map[d_str])

    # 3. Test Result Distribution from actual TestCaseResultRecord rows
    dist_rows = (
        db.query(TestCaseResultRecord.outcome, func.count(TestCaseResultRecord.id))
        .join(TestExecution, TestCaseResultRecord.execution_id == TestExecution.id)
        .filter(*exec_filters)
        .group_by(TestCaseResultRecord.outcome)
        .all()
    )
    dist_map = {str(outcome).lower(): int(cnt or 0) for outcome, cnt in dist_rows}
    test_distribution = [
        TestDistributionItem(outcome="passed", count=dist_map.get("passed", 0)),
        TestDistributionItem(outcome="failed", count=dist_map.get("failed", 0)),
        TestDistributionItem(outcome="skipped", count=dist_map.get("skipped", 0)),
        TestDistributionItem(outcome="error", count=dist_map.get("error", 0)),
    ]

    # 4. Project Activity (single aggregated query + latest status lookup)
    proj_agg_rows = (
        db.query(
            Project.id,
            Project.name,
            func.count(TestExecution.id),
            func.max(TestExecution.created_at),
            func.coalesce(func.sum(TestExecution.passed_tests), 0),
            func.coalesce(func.sum(TestExecution.failed_tests), 0),
        )
        .outerjoin(
            TestExecution,
            (TestExecution.project_id == Project.id)
            & (TestExecution.user_id == current_user.id)
            & ((TestExecution.created_at >= start_dt) if start_dt is not None else True),
        )
        .filter(Project.user_id == current_user.id)
        .group_by(Project.id, Project.name)
        .order_by(func.max(TestExecution.created_at).desc(), Project.id.desc())
        .all()
    )

    # Fetch latest execution status per project in one query
    latest_subq = (
        db.query(
            TestExecution.project_id,
            func.max(TestExecution.id).label("max_id"),
        )
        .filter(*exec_filters)
        .group_by(TestExecution.project_id)
        .subquery()
    )
    latest_status_rows = (
        db.query(TestExecution.project_id, TestExecution.status)
        .join(latest_subq, TestExecution.id == latest_subq.c.max_id)
        .all()
    )
    latest_status_map = {pid: st for pid, st in latest_status_rows}

    project_activity = [
        ProjectActivityItem(
            project_id=pid,
            project_name=pname,
            execution_count=int(ecnt or 0),
            latest_execution_date=latest_dt,
            passed_tests=int(p_sum or 0),
            failed_tests=int(f_sum or 0),
            latest_status=latest_status_map.get(pid),
        )
        for pid, pname, ecnt, latest_dt, p_sum, f_sum in proj_agg_rows
    ]

    return DashboardAnalyticsResponse(
        date_range=date_range,
        summary=summary,
        execution_trends=execution_trends,
        test_distribution=test_distribution,
        project_activity=project_activity,
    )
