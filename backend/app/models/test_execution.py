"""
Test Execution & Test Case Result SQLAlchemy ORM Models
Maps to the 'test_executions' and 'test_case_results' tables in SQLite.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.session import Base


class TestExecution(Base):
    """
    Represents a single historical Pytest execution run for a project.
    Preserves summary metrics, execution-level status, duration, and exit code.
    """
    __tablename__ = "test_executions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status = Column(
        String(50),
        nullable=False,
        doc="Execution status: completed, failed, timed_out, infrastructure_error",
    )
    total_tests = Column(Integer, default=0, nullable=False)
    passed_tests = Column(Integer, default=0, nullable=False)
    failed_tests = Column(Integer, default=0, nullable=False)
    skipped_tests = Column(Integer, default=0, nullable=False)
    error_tests = Column(Integer, default=0, nullable=False)
    duration_seconds = Column(Float, default=0.0, nullable=False)
    exit_code = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    project = relationship("Project", back_populates="executions")
    user = relationship("User", back_populates="executions")
    test_cases = relationship(
        "TestCaseResultRecord",
        back_populates="execution",
        cascade="all, delete-orphan",
        order_by="TestCaseResultRecord.id",
    )

    def __repr__(self) -> str:
        return (
            f"<TestExecution(id={self.id}, project_id={self.project_id}, "
            f"status='{self.status}', total={self.total_tests})>"
        )


class TestCaseResultRecord(Base):
    """
    Represents an individual test case outcome within a TestExecution run.
    Failure messages and tracebacks are bounded in size before persistence.
    """
    __tablename__ = "test_case_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    execution_id = Column(
        Integer,
        ForeignKey("test_executions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nodeid = Column(String(300), nullable=False)
    name = Column(String(150), nullable=False)
    file = Column(String(255), nullable=False)
    outcome = Column(String(30), nullable=False)
    duration_seconds = Column(Float, default=0.0, nullable=False)
    failure_message = Column(Text, nullable=True)
    traceback = Column(Text, nullable=True)

    execution = relationship("TestExecution", back_populates="test_cases")

    def __repr__(self) -> str:
        return f"<TestCaseResultRecord(id={self.id}, name='{self.name}', outcome='{self.outcome}')>"
