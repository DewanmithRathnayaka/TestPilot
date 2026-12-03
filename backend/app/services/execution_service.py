"""
TestPilot Pytest Execution Service
Orchestrates isolated automated test execution inside restricted Docker sandboxes.

CRITICAL SECURITY RULES:
- Untrusted student code is NEVER executed on the host server.
- The project files are mounted into the container strictly as Read-Only (:ro).
- Containers run with zero network access (--network none), 128MB RAM, 0.5 CPU, 64 PIDs,
  non-root UID 1000, read-only root, and a 10-second watchdog timeout.
- User input is NEVER passed as raw shell commands or CLI arguments.
- Ephemeral workspace and container resources are guaranteed to be cleaned up in a finally block.
"""
import logging
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Optional, List, Dict, Any

from app.core.config import settings
from app.services.docker_manager import (
    DockerManager,
    docker_manager as default_docker_manager,
    DockerNotAvailableError,
    RunnerImageNotFoundError,
    ContainerExecutionError
)
from app.services.project_analyzer import locate_working_root
from app.services.result_parser import parse_execution_result
from app.schemas.execution import TestExecutionResponse

logger = logging.getLogger("testpilot.execution_service")

# Controlled, fixed Pytest execution command running inside Docker
# Uses python -c to run pytest.main() with json reporting and outputs delimited report to stdout
FIXED_PYTEST_COMMAND = [
    "python",
    "-c",
    (
        "import pytest, sys, os; "
        "ec = pytest.main(['tests', '-v', '--tb=short', '--json-report', '--json-report-file=/tmp/report.json']); "
        "print('---TESTPILOT_REPORT_BEGIN---'); "
        "print(open('/tmp/report.json').read() if os.path.exists('/tmp/report.json') else '{}'); "
        "print('---TESTPILOT_REPORT_END---'); "
        "sys.exit(ec)"
    )
]


class ExecutionService:
    """
    Coordinates workspace preparation, isolated container creation,
    predefined test execution, watchdog enforcement, result parsing, and cleanup.
    """

    def __init__(
        self,
        docker_mgr: Optional[DockerManager] = None,
        docker_manager: Optional[DockerManager] = None
    ):
        """
        Initializes ExecutionService with a DockerManager instance.
        Allows dependency injection for unit testing.
        """
        self.docker_mgr = docker_mgr or docker_manager or default_docker_manager

    def prepare_execution_workspace(self, storage_dir: Path, target_dir: Path) -> Path:
        """
        Safely copies project source files into a dedicated temporary workspace.
        Enforces security checks:
        - Rejects/skips symbolic links to prevent host traversal.
        - Skips __pycache__, .pyc, and hidden dotfiles.
        - Unwraps single-folder archive layouts if necessary.
        """
        working_root = locate_working_root(storage_dir)

        if not working_root.exists() or not working_root.is_dir():
            raise ValueError(f"Project directory '{storage_dir}' does not exist or is not a directory.")

        target_dir.mkdir(parents=True, exist_ok=True)

        for root_str, dirs, files in os.walk(working_root, followlinks=False):
            # Exclude cache and hidden directories in-place
            dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]

            root_path = Path(root_str)
            rel_to_root = root_path.relative_to(working_root)
            dest_subdir = target_dir / rel_to_root
            dest_subdir.mkdir(parents=True, exist_ok=True)

            for filename in files:
                if filename.startswith(".") or filename.endswith((".pyc", ".pyo")):
                    continue

                source_file = root_path / filename
                # Skip symlinks entirely to prevent filesystem breakout
                if source_file.is_symlink():
                    logger.warning(f"Skipping symlink during workspace copy: {source_file}")
                    continue

                dest_file = dest_subdir / filename
                shutil.copy2(source_file, dest_file)

        return target_dir

    def run_project_tests(
        self,
        project_id: int,
        project_name: str,
        storage_path: str,
        timeout: Optional[int] = None
    ) -> TestExecutionResponse:
        """
        Main execution entrypoint:
        1. Verifies project directory and structure.
        2. Checks Docker daemon & runner image availability.
        3. Copies files to dedicated execution workspace.
        4. Launches restricted container with read-only workspace mount.
        5. Executes fixed Pytest command with watchdog timeout.
        6. Parses output into TestExecutionResponse.
        7. Cleans up container and workspace in finally block.
        """
        start_time = time.time()
        storage_dir = Path(storage_path)

        # 1. Verify project exists on disk
        if not storage_dir.exists() or not storage_dir.is_dir():
            return parse_execution_result(
                project_id=project_id,
                project_name=project_name,
                exit_code=None,
                stdout="",
                stderr="",
                timed_out=False,
                wall_duration=0.0,
                error_message="Project storage directory was not found on disk."
            )

        working_root = locate_working_root(storage_dir)
        tests_dir = working_root / "tests"

        # 2. Structural readiness check
        if not tests_dir.exists() or not tests_dir.is_dir():
            return parse_execution_result(
                project_id=project_id,
                project_name=project_name,
                exit_code=None,
                stdout="",
                stderr="",
                timed_out=False,
                wall_duration=0.0,
                error_message="Project is missing required 'tests/' directory. Cannot execute test suite."
            )

        # Check for presence of test files
        test_files = [f for f in tests_dir.rglob("*.py") if f.name.startswith("test_") or f.name.endswith("_test.py")]
        if not test_files:
            return parse_execution_result(
                project_id=project_id,
                project_name=project_name,
                exit_code=None,
                stdout="",
                stderr="",
                timed_out=False,
                wall_duration=0.0,
                error_message="The 'tests/' directory contains no Pytest test files (test_*.py or *_test.py)."
            )

        # 3. Docker Availability Check
        if hasattr(self.docker_mgr, "check_docker_availability"):
            res = self.docker_mgr.check_docker_availability()
            if isinstance(res, tuple):
                docker_ok, docker_msg = res
            else:
                docker_ok = bool(res)
                docker_msg = "Docker is ready." if docker_ok else "Docker is unavailable."
        elif hasattr(self.docker_mgr, "is_docker_available"):
            docker_ok = bool(self.docker_mgr.is_docker_available())
            docker_msg = "Docker is ready." if docker_ok else "Docker daemon is offline."
        else:
            docker_ok, docker_msg = False, "Unknown Docker manager interface."

        if not docker_ok:
            logger.error(f"Cannot run tests for Project #{project_id}: Docker daemon is offline.")
            return parse_execution_result(
                project_id=project_id,
                project_name=project_name,
                exit_code=None,
                stdout="",
                stderr="",
                timed_out=False,
                wall_duration=0.0,
                error_message=f"Docker is not available: {docker_msg}. Testing requires an isolated container sandbox."
            )

        # Check Runner Image
        img_exists = self.docker_mgr.check_image_exists() if hasattr(self.docker_mgr, "check_image_exists") else True
        if not img_exists:
            runner_tag = getattr(self.docker_mgr._config, "runner_image", settings.DOCKER_RUNNER_IMAGE)
            return parse_execution_result(
                project_id=project_id,
                project_name=project_name,
                exit_code=None,
                stdout="",
                stderr="",
                timed_out=False,
                wall_duration=0.0,
                error_message=f"Trusted runner image '{runner_tag}' was not found in local Docker cache."
            )

        # 4. Prepare temporary workspace and execute inside Docker
        temp_workspace_dir = None
        container = None
        exit_code = None
        stdout = ""
        stderr = ""
        timed_out = False
        execution_err = None

        try:
            # Create dedicated temporary workspace on host
            temp_workspace_dir = Path(tempfile.mkdtemp(prefix=f"testpilot_run_{project_id}_"))
            self.prepare_execution_workspace(storage_dir, temp_workspace_dir)

            # Define read-only mount mapping host workspace to /workspace in container
            # Windows/Linux path resolution: forward slashes for Docker SDK
            clean_host_path = str(temp_workspace_dir.resolve()).replace("\\", "/")
            volume_mounts = {
                clean_host_path: {
                    "bind": "/workspace",
                    "mode": "ro"  # STRICTLY READ-ONLY
                }
            }

            # 5. Create sandbox container via DockerManager
            container = self.docker_mgr.create_sandbox_container(
                command=FIXED_PYTEST_COMMAND,
                extra_volumes=volume_mounts
            )

            # 6. Start container
            self.docker_mgr.start_container(container)

            # 7. Wait for execution with watchdog timeout
            exit_code, timed_out = self.docker_mgr.wait_for_completion(container, timeout=timeout)

            # 8. Collect logs
            stdout, stderr = self.docker_mgr.get_container_logs(container)

        except Exception as e:
            logger.error(f"Execution failed for Project #{project_id}: {type(e).__name__}: {str(e)}")
            execution_err = f"Execution failed: {str(e)}"
        finally:
            # 9. Guaranteed cleanup: destroy container (with safe retry on failure)
            if container is not None:
                try:
                    removed = self.docker_mgr.remove_container(container, force=True)
                    if removed is False:
                        logger.warning(f"Initial container removal returned False for Project #{project_id}; retrying once.")
                        self.docker_mgr.remove_container(container, force=True)
                except Exception as cleanup_exc:
                    logger.error(f"Container cleanup error for Project #{project_id}: {cleanup_exc}; retrying once.")
                    try:
                        self.docker_mgr.remove_container(container, force=True)
                    except Exception as retry_exc:
                        logger.error(f"Container cleanup retry failed for Project #{project_id}: {retry_exc}")

            # 10. Clean up temporary host workspace
            if temp_workspace_dir is not None and temp_workspace_dir.exists():
                shutil.rmtree(temp_workspace_dir, ignore_errors=True)

        duration = round(time.time() - start_time, 3)

        # 11. Parse and format result
        return parse_execution_result(
            project_id=project_id,
            project_name=project_name,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            timed_out=timed_out,
            wall_duration=duration,
            error_message=execution_err
        )

    def execute_tests(
        self,
        project_id: int,
        project_name: str,
        project_storage_path: str,
        timeout_seconds: Optional[int] = None
    ) -> TestExecutionResponse:
        """Alias for run_project_tests for flexible calling conventions."""
        return self.run_project_tests(
            project_id=project_id,
            project_name=project_name,
            storage_path=project_storage_path,
            timeout=timeout_seconds
        )


# Global execution service instance and class aliases
PytestExecutionService = ExecutionService
execution_service = ExecutionService()
