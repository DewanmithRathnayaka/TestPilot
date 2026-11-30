"""
Test Execution Schemas
Defines request and response shapes for sandboxed Pytest test suite execution,
granular test case outcomes, execution duration, and failure diagnostics.
"""
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


class TestCaseResult(BaseModel):
    """Granular outcome of an individual test function or method."""
    nodeid: str = Field(..., description="Full Pytest node ID (e.g. tests/test_calc.py::test_add)")
    name: str = Field(..., description="Short name of the test function or method")
    file: str = Field(..., description="Relative file path of the test file")
    outcome: str = Field(..., description="Test outcome: 'passed', 'failed', 'skipped', or 'error'")
    duration_seconds: float = Field(0.0, description="Execution duration of this individual test case")
    failure_message: Optional[str] = Field(None, description="Concise error or assertion failure message")
    traceback: Optional[str] = Field(None, description="Formatted failure traceback snippet")


class TestExecutionResponse(BaseModel):
    """Structured response returned after sandboxed Pytest execution."""
    project_id: int
    project_name: str
    status: str = Field(..., description="'success', 'completed', 'failed', 'timeout', 'docker_unavailable', 'image_missing', or 'error'")
    exit_code: Optional[int] = Field(None, description="Process exit code (0 for all passed, 1 for test failure, 137 for OOM/kill)")
    total_tests: int = Field(0, description="Total tests collected and executed")
    passed_tests: int = Field(0, description="Number of passed tests")
    failed_tests: int = Field(0, description="Number of failed tests")
    skipped_tests: int = Field(0, description="Number of skipped tests")
    error_tests: int = Field(0, description="Number of tests with runtime errors / setup failures")
    passed: int = Field(0, description="Alias for passed_tests")
    failed: int = Field(0, description="Alias for failed_tests")
    skipped: int = Field(0, description="Alias for skipped_tests")
    errors: int = Field(0, description="Alias for error_tests")
    duration_seconds: float = Field(0.0, description="Total test execution duration in seconds")
    test_cases: List[TestCaseResult] = Field(default_factory=list, description="Detailed list of individual test outcomes")
    stdout: str = Field("", description="Raw standard output from Pytest")
    stderr: str = Field("", description="Raw standard error from Pytest")
    raw_stdout: str = Field("", description="Alias for stdout")
    raw_stderr: str = Field("", description="Alias for stderr")
    timed_out: bool = Field(False, description="Whether the container hit the execution watchdog timeout")
    execution_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Timestamp of execution")
    executed_at: str = Field("", description="ISO string representation of execution timestamp")
    error_message: Optional[str] = Field(None, description="High-level error or infrastructure message if execution could not complete")
