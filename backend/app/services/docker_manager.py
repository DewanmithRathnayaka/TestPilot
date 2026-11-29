"""
TestPilot Docker Container Manager Service
Provides isolated container lifecycle management, defense-in-depth resource restrictions,
watchdog timeouts, safe log extraction, and guaranteed container cleanup.

CRITICAL SECURITY PRINCIPLE:
- Untrusted student code is NEVER executed on the host.
- Day 9 strictly runs controlled, pre-approved test commands (e.g. diagnostic echoes).
- Containers run unprivileged (non-root), without network access (--network none),
  with capped CPU, memory, and PIDs, with read-only root filesystems and dropped capabilities.
"""
import logging
import time
from typing import Dict, Any, Tuple, Optional, List

try:
    import docker
    from docker.errors import DockerException, ImageNotFound, APIError, NotFound
except ImportError:
    docker = None
    DockerException = Exception
    ImageNotFound = Exception
    APIError = Exception
    NotFound = Exception

from app.core.config import settings
from app.schemas.docker_schemas import DockerHealthResponse, SafeContainerRunResult

logger = logging.getLogger("testpilot.docker_manager")


class DockerManagerError(Exception):
    """Base exception for Docker Manager operations."""
    pass


class DockerNotAvailableError(DockerManagerError):
    """Raised when Docker daemon is not installed, not running, or unreachable."""
    pass


class RunnerImageNotFoundError(DockerManagerError):
    """Raised when the pre-configured runner image is missing from local Docker storage."""
    pass


class ContainerExecutionError(DockerManagerError):
    """Raised when a container fails during creation, startup, or execution."""
    pass


class DockerManager:
    """
    Manages the lifecycle of isolated Docker execution containers.
    Supports dependency-injected client for mock testing.
    """

    def __init__(self, client: Optional[Any] = None):
        """
        Initializes the DockerManager with an optional client.
        If no client is supplied, connects to Docker daemon via environment.
        """
        self._client = client

    def get_client(self) -> Any:
        """
        Retrieves the active Docker client or instantiates one from environment.
        Raises DockerNotAvailableError if Docker is unreachable or the SDK is missing.
        """
        if self._client is not None:
            return self._client

        if docker is None:
            raise DockerNotAvailableError(
                "The 'docker' Python SDK is not installed in the backend environment."
            )

        try:
            self._client = docker.from_env()
            # Test connectivity
            self._client.ping()
            return self._client
        except Exception as e:
            logger.warning(f"Failed to connect to Docker daemon: {type(e).__name__}: {str(e)}")
            raise DockerNotAvailableError(
                "Docker daemon is not running or unreachable. Ensure Docker Desktop is installed and running."
            )

    def check_docker_availability(self) -> Tuple[bool, str]:
        """
        Checks whether Docker Engine is running and responding to pings.
        Returns: (is_available, status_message)
        """
        try:
            client = self.get_client()
            ping_ok = client.ping()
            if ping_ok:
                return True, "Docker daemon is running and responsive."
            return False, "Docker ping returned an unexpected response."
        except DockerNotAvailableError as e:
            return False, str(e)
        except Exception as e:
            return False, f"Docker daemon check failed: {type(e).__name__}"

    def check_image_exists(self, image_tag: Optional[str] = None) -> bool:
        """
        Checks whether the specified image tag exists in local Docker image cache.
        Defaults to settings.DOCKER_RUNNER_IMAGE.
        """
        tag = image_tag or settings.DOCKER_RUNNER_IMAGE
        try:
            client = self.get_client()
            client.images.get(tag)
            return True
        except (ImageNotFound, NotFound):
            return False
        except Exception as e:
            logger.warning(f"Error checking Docker image '{tag}': {str(e)}")
            return False

    def get_security_config(self) -> Dict[str, Any]:
        """
        Constructs the comprehensive defense-in-depth container security profile.
        All parameters enforce strict sandboxing during container creation.
        """
        return {
            # 1. Total network isolation: prevents data exfiltration and reverse shells
            "network_mode": "none",
            
            # 2. Memory caps: prevents memory exhaustion DoS attacks
            "mem_limit": settings.DOCKER_MEMORY_LIMIT,
            "memswap_limit": settings.DOCKER_MEMORY_LIMIT,
            
            # 3. CPU caps: limits execution to a fraction of a CPU core
            "cpu_quota": settings.DOCKER_CPU_QUOTA,
            "cpu_period": settings.DOCKER_CPU_PERIOD,
            
            # 4. PID limit: prevents fork-bombs from spawning infinite processes
            "pids_limit": settings.DOCKER_PIDS_LIMIT,
            
            # 5. Non-root user: container runs as UID 1000
            "user": "1000:1000",
            
            # 6. Privilege reduction: drop all Linux capabilities
            "cap_drop": ["ALL"],
            
            # 7. No privilege escalation: blocks setuid binaries
            "security_opt": ["no-new-privileges"],
            
            # 8. Filesystem immutability: root container filesystem is read-only
            "read_only": True,
            
            # 9. Minimal ephemeral scratch space: in-memory non-executable /tmp
            "tmpfs": {"/tmp": "rw,noexec,nosuid,size=64m"},
            
            # 10. Explicitly disable privileged mode
            "privileged": False,
        }

    def create_sandbox_container(
        self,
        image: Optional[str] = None,
        command: Optional[List[str]] = None,
        extra_volumes: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Creates a disposable, heavily restricted container in stopped state.
        Does NOT start the container.
        """
        client = self.get_client()
        target_image = image or settings.DOCKER_RUNNER_IMAGE

        if not self.check_image_exists(target_image):
            raise RunnerImageNotFoundError(
                f"Required runner image '{target_image}' was not found in local Docker cache."
            )

        sec_config = self.get_security_config()
        volumes = extra_volumes or {}

        try:
            container = client.containers.create(
                image=target_image,
                command=command,
                volumes=volumes,
                **sec_config,
            )
            logger.info(f"Created sandbox container: {container.id[:12]}")
            return container
        except Exception as e:
            logger.error(f"Failed to create sandbox container: {type(e).__name__}: {str(e)}")
            raise ContainerExecutionError(f"Container creation failed: {str(e)}")

    def start_container(self, container: Any) -> None:
        """Starts an existing created container."""
        try:
            container.start()
            logger.info(f"Started sandbox container: {container.id[:12]}")
        except Exception as e:
            logger.error(f"Failed to start container {container.id[:12]}: {str(e)}")
            raise ContainerExecutionError(f"Container startup failed: {str(e)}")

    def wait_for_completion(
        self,
        container: Any,
        timeout: Optional[int] = None,
    ) -> Tuple[Optional[int], bool]:
        """
        Waits for a container to terminate, enforcing a watchdog timeout.
        Returns: (exit_code, timed_out)
        """
        max_wait = timeout or settings.DOCKER_EXECUTION_TIMEOUT

        try:
            # Docker SDK wait() supports a timeout parameter in seconds
            res = container.wait(timeout=max_wait)
            exit_code = res.get("StatusCode", 0) if isinstance(res, dict) else int(res)
            return exit_code, False
        except Exception as e:
            # Check for timeout exception (requests.exceptions.ReadTimeout or socket timeout)
            err_str = str(e).lower()
            if "timeout" in err_str or "read timed out" in err_str:
                logger.warning(f"Container {container.id[:12]} timed out after {max_wait}s. Enforcing termination.")
                self.stop_container(container, timeout=1)
                return -1, True
            
            logger.error(f"Error waiting for container {container.id[:12]}: {str(e)}")
            raise ContainerExecutionError(f"Error waiting for container execution: {str(e)}")

    def get_container_logs(self, container: Any) -> Tuple[str, str]:
        """
        Safely retrieves standard output and standard error from container.
        Returns: (stdout_str, stderr_str)
        """
        try:
            stdout_bytes = container.logs(stdout=True, stderr=False)
            stderr_bytes = container.logs(stdout=False, stderr=True)

            stdout = stdout_bytes.decode("utf-8", errors="replace") if isinstance(stdout_bytes, bytes) else str(stdout_bytes)
            stderr = stderr_bytes.decode("utf-8", errors="replace") if isinstance(stderr_bytes, bytes) else str(stderr_bytes)
            return stdout, stderr
        except Exception as e:
            logger.warning(f"Failed to fetch logs from container {container.id[:12]}: {str(e)}")
            return "", f"Log retrieval failed: {str(e)}"

    def stop_container(self, container: Any, timeout: int = 2) -> None:
        """Stops a running container safely with a short graceful grace period."""
        try:
            container.stop(timeout=timeout)
            logger.info(f"Stopped container {container.id[:12]}")
        except Exception as e:
            logger.warning(f"Failed to stop container {container.id[:12]}: {str(e)}")

    def remove_container(self, container: Any, force: bool = True) -> bool:
        """
        Destroys and removes a container from Docker.
        Guarantees that no lingering container artifacts remain on host.
        """
        try:
            container.remove(force=force)
            logger.info(f"Destroyed and removed sandbox container {container.id[:12]}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove container {container.id[:12]}: {str(e)}")
            return False

    def run_safe_diagnostic(
        self,
        command: Optional[List[str]] = None,
        timeout: Optional[int] = None,
    ) -> SafeContainerRunResult:
        """
        Executes a pre-approved, safe diagnostic command through the entire container lifecycle.
        Guarantees cleanup in a finally block.
        """
        test_cmd = command or ["python", "-c", "print('TestPilot Docker Runner Ready')"]
        start_time = time.time()
        container = None
        cleaned_up = False
        container_id_short = None
        exit_code = None
        stdout = ""
        stderr = ""
        timed_out = False

        try:
            # 1. Create sandbox container
            container = self.create_sandbox_container(command=test_cmd)
            container_id_short = container.id[:12]

            # 2. Start container
            self.start_container(container)

            # 3. Wait for execution with watchdog
            exit_code, timed_out = self.wait_for_completion(container, timeout=timeout)

            # 4. Extract logs
            stdout, stderr = self.get_container_logs(container)

        finally:
            # 5. Guaranteed cleanup: destroy container
            if container is not None:
                cleaned_up = self.remove_container(container, force=True)

        duration = round(time.time() - start_time, 3)

        return SafeContainerRunResult(
            container_id=container_id_short,
            image=settings.DOCKER_RUNNER_IMAGE,
            command=test_cmd,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            timed_out=timed_out,
            duration_seconds=duration,
            cleaned_up=cleaned_up,
        )

    def get_health_summary(self) -> DockerHealthResponse:
        """
        Returns a safe, high-level Docker status report without exposing host paths or starting containers.
        """
        docker_ok, msg = self.check_docker_availability()
        runner_ok = False
        if docker_ok:
            runner_ok = self.check_image_exists()

        if not docker_ok:
            status_str = "docker_unavailable"
            status_msg = "Docker daemon is not running or unreachable on the host system."
        elif not runner_ok:
            status_str = "image_missing"
            status_msg = f"Docker is running, but trusted runner image '{settings.DOCKER_RUNNER_IMAGE}' is not built yet."
        else:
            status_str = "operational"
            status_msg = f"Docker daemon is active and runner image '{settings.DOCKER_RUNNER_IMAGE}' is ready."

        return DockerHealthResponse(
            docker_available=docker_ok,
            daemon_responsive=docker_ok,
            runner_image_available=runner_ok,
            runner_image_tag=settings.DOCKER_RUNNER_IMAGE,
            status=status_str,
            message=status_msg,
        )


# Global singleton instance for application use
docker_manager = DockerManager()
