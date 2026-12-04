"""
Test Execution Schemas
Defines structured request and response shapes for sandboxed Pytest execution,
result summaries, granular test case outcomes, execution history, and diagnostics.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ExecutionStatus(str, Enum):
    """
    Execution-level status (distinct from individual test outcomes).
    - running: Execution has started and is currently in progress.
    - completed: The test runner finished executing (tests may have passed, failed, or been skipped).
    - failed: The test runner could not complete normally (collection error, syntax error, missing/malformed report).
    - timed_out: Execution exceeded the configured watchdog timeout and was terminated.
    - infrastructure_error: Execution environment (Docker daemon or runner image) was unavailable.
    """
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    INFRASTRUCTURE_ERROR = "infrastructure_error"


class TestOutcome(str, Enum):
    """Granular outcome of a single test case."""
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class TestSummary(BaseModel):
    """Aggregated counts of individual test outcomes."""
    total: int = Field(0, ge=0, description="Total tests collected and processed")
    passed: int = Field(0, ge=0, description="Number of passed tests")
    failed: int = Field(0, ge=0, description="Number of failed tests (assertion failures)")
    skipped: int = Field(0, ge=0, description="Number of skipped tests")
    errors: int = Field(0, ge=0, description="Number of tests with setup/teardown/collection errors")


class TestCaseResult(BaseModel):
    """Granular outcome of an individual test function, method, or collector error."""
    nodeid: str = Field(..., description="Full Pytest node ID (e.g. tests/test_calc.py::test_add)")
    name: str = Field(..., description="Short name of the test function or method")
    file: str = Field(..., description="Relative file path of the test file")
    outcome: str = Field(..., description="Test outcome: 'passed', 'failed', 'skipped', or 'error'")
    duration_seconds: float = Field(0.0, ge=0.0, description="Execution duration of this individual test case")
    failure_message: Optional[str] = Field(None, description="Concise error or assertion failure message")
    traceback: Optional[str] = Field(None, description="Formatted failure traceback snippet")


class TestExecutionResponse(BaseModel):
    """Structured response returned after sandboxed Pytest execution or history retrieval."""
    execution_id: Optional[str] = Field(None, description="Persisted execution record identifier")
    project_id: int
    project_name: str
    status: str = Field(
        ...,
        description="Execution status: 'completed', 'failed', 'timed_out', or 'infrastructure_error'"
    )
    summary: TestSummary = Field(default_factory=TestSummary, description="Structured test outcome counts")
    total_tests: int = Field(0, ge=0, description="Total tests collected and executed")
    passed_tests: int = Field(0, ge=0, description="Number of passed tests")
    failed_tests: int = Field(0, ge=0, description="Number of failed tests")
    skipped_tests: int = Field(0, ge=0, description="Number of skipped tests")
    error_tests: int = Field(0, ge=0, description="Number of tests with runtime/collection errors")
    duration_seconds: float = Field(0.0, ge=0.0, description="Total test execution duration in seconds")
    exit_code: Optional[int] = Field(None, description="Process exit code (0=all passed, 1=test failure, 2=usage/collection error, 5=no tests, 124=timeout)")
    tests: List[TestCaseResult] = Field(default_factory=list, description="Detailed list of individual test outcomes")
    test_cases: List[TestCaseResult] = Field(default_factory=list, description="Alias for tests")
    stdout: str = Field("", description="Cleaned standard output from Pytest")
    stderr: str = Field("", description="Standard error from Pytest")
    timed_out: bool = Field(False, description="Whether the container hit the execution watchdog timeout")
    execution_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="UTC timestamp of execution")
    executed_at: str = Field("", description="ISO string representation of execution timestamp")
    error_message: Optional[str] = Field(None, description="High-level error or infrastructure message if execution failed or was interrupted")


class TestExecutionHistoryItem(BaseModel):
    """Lightweight summary item for paginated execution history listings."""
    execution_id: int
    project_id: int
    status: str
    summary: TestSummary
    duration_seconds: float
    exit_code: Optional[int] = None
    error_message: Optional[str] = None
    created_at: datetime


class ProjectExecutionStatistics(BaseModel):
    """Project-level execution statistics computed from authorized SQLite records."""
    total_executions: int = 0
    successful_executions: int = 0
    executions_with_failed_tests: int = 0
    timed_out_executions: int = 0
    infrastructure_error_executions: int = 0
    most_recent_execution_at: Optional[datetime] = None
    latest_execution_status: Optional[str] = None


class TestExecutionHistoryResponse(BaseModel):
    """Paginated list of historical test executions for a project."""
    project_id: int
    items: List[TestExecutionHistoryItem] = Field(default_factory=list)
    executions: List[TestExecutionHistoryItem] = Field(default_factory=list)
    total: int
    page: int
    page_size: int
    total_pages: int
    skip: int
    limit: int
    statistics: ProjectExecutionStatistics = Field(default_factory=ProjectExecutionStatistics)


class RecentActivityItem(BaseModel):
    """Recent execution activity item for the user dashboard."""
    execution_id: int
    project_id: int
    project_name: str
    status: str
    total_tests: int
    passed: int
    failed: int
    skipped: int
    duration_seconds: float
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    """Real SQLite-backed dashboard statistics for the authenticated user."""
    total_projects: int
    total_executions: int
    successful_executions: int
    executions_with_failed_tests: int
    recent_activity: List[RecentActivityItem] = Field(default_factory=list)


class UserExecutionListItem(BaseModel):
    """Execution history item across all projects owned by the user."""
    execution_id: int
    project_id: int
    project_name: str
    status: str
    summary: TestSummary
    duration_seconds: float
    exit_code: Optional[int] = None
    error_message: Optional[str] = None
    created_at: datetime


class UserExecutionHistoryResponse(BaseModel):
    """Paginated cross-project execution history for the authenticated user."""
    items: List[UserExecutionListItem] = Field(default_factory=list)
    total: int
    page: int
    page_size: int
    total_pages: int


class AnalyticsSummary(BaseModel):
    """KPI summary metrics for the selected date range (or lifetime)."""
    total_projects: int = 0
    total_executions: int = 0
    successful_executions: int = 0
    executions_with_failed_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    error_tests: int = 0
    success_rate: float = 0.0


class ExecutionTrendPoint(BaseModel):
    """Single chronological day bucket for the execution trend line chart."""
    date: str
    executions: int = 0
    passed_executions: int = 0
    failed_executions: int = 0


class TestDistributionItem(BaseModel):
    """Aggregated outcome count from TestCaseResultRecord rows."""
    outcome: str
    count: int = 0


class ProjectActivityItem(BaseModel):
    """Per-project aggregated activity for the authenticated user."""
    project_id: int
    project_name: str
    execution_count: int = 0
    latest_execution_date: Optional[datetime] = None
    passed_tests: int = 0
    failed_tests: int = 0
    latest_status: Optional[str] = None


class DashboardAnalyticsResponse(BaseModel):
    """Complete analytics payload for the Day 17 Dashboard."""
    date_range: str
    summary: AnalyticsSummary
    execution_trends: List[ExecutionTrendPoint] = Field(default_factory=list)
    test_distribution: List[TestDistributionItem] = Field(default_factory=list)
    project_activity: List[ProjectActivityItem] = Field(default_factory=list)
