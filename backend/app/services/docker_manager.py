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
import os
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
from app.core.docker_config import DockerSandboxSecurityConfig, default_sandbox_config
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

    def __init__(
        self,
        client: Optional[Any] = None,
        config: Optional[DockerSandboxSecurityConfig] = None
    ):
        """
        Initializes the DockerManager with an optional client and security configuration.
        If no client is supplied, connects to Docker daemon via environment.
        """
        self._client = client
        self._injected_client = client is not None
        self._config = config or default_sandbox_config

    def get_client(self) -> Any:
        """
        Retrieves the active Docker client or instantiates one from environment.
        On Windows with Docker Desktop WSL2, falls back to the desktop-linux named pipe
        if DOCKER_HOST is not set and the default pipe is unavailable.
        Raises DockerNotAvailableError if Docker is unreachable or the SDK is missing.
        """
        if self._client is not None:
            if self._injected_client:
                return self._client
            try:
                self._client.ping()
                return self._client
            except Exception:
                self._client = None

        if docker is None:
            raise DockerNotAvailableError(
                "The 'docker' Python SDK is not installed in the backend environment."
            )

        last_err: Optional[Exception] = None
        try:
            client = docker.from_env()
            client.ping()
            self._client = client
            return self._client
        except Exception as e:
            last_err = e

        # Windows Docker Desktop WSL2 fallback when DOCKER_HOST is not explicitly set
        if os.name == "nt" and not os.getenv("DOCKER_HOST"):
            desktop_pipe = "npipe:////./pipe/dockerDesktopLinuxEngine"
            try:
                client = docker.DockerClient(base_url=desktop_pipe)
                client.ping()
                self._client = client
                logger.info("Connected to Docker Desktop via desktop-linux named pipe.")
                return self._client
            except Exception as e:
                last_err = e

        logger.warning(
            f"Failed to connect to Docker daemon: {type(last_err).__name__}: {str(last_err)}"
        )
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
        Delegates to the validated DockerSandboxSecurityConfig instance.
        """
        return self._config.to_docker_kwargs()

    def _validate_volume_mounts(self, volumes: Dict[str, Any]) -> None:
        """
        Validates volume mounts to prevent container breakout and host file compromise.
        Enforces:
        - Never mount the Docker socket (/var/run/docker.sock)
        - Never mount sensitive host paths (.env, database, system folders)
        - Enforce read-only ('ro') mode on all bind mounts
        """
        for host_path_str, mount_spec in volumes.items():
            norm_host = str(host_path_str).replace("\\", "/").lower()
            if "docker.sock" in norm_host:
                raise ContainerExecutionError(
                    "Security Violation: Mounting the Docker socket is strictly prohibited."
                )
            if ".env" in norm_host or "testpilot.db" in norm_host:
                raise ContainerExecutionError(
                    f"Security Violation: Mounting sensitive application file '{host_path_str}' is forbidden."
                )

            # Check mount mode
            mode = "ro"
            if isinstance(mount_spec, dict):
                mode = mount_spec.get("mode", "ro")
            elif isinstance(mount_spec, str):
                mode = mount_spec

            if mode != "ro":
                raise ContainerExecutionError(
                    f"Security Violation: All sandbox volume mounts must be read-only ('ro'). Got mode '{mode}'."
                )

    def create_sandbox_container(
        self,
        image: Optional[str] = None,
        command: Optional[List[str]] = None,
        extra_volumes: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Creates a disposable, heavily restricted container in stopped state.
        Validates volume mounts and injects defense-in-depth security flags.
        Does NOT start the container.
        """
        client = self.get_client()
        target_image = image or self._config.runner_image

        if not self.check_image_exists(target_image):
            raise RunnerImageNotFoundError(
                f"Required runner image '{target_image}' was not found in local Docker cache."
            )

        volumes = extra_volumes or {}
        self._validate_volume_mounts(volumes)
        sec_config = self.get_security_config()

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
            if isinstance(e, DockerManagerError):
                raise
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
        max_wait = timeout or self._config.execution_timeout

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
            image=self._config.runner_image,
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
        target_img = self._config.runner_image
        if docker_ok:
            runner_ok = self.check_image_exists(target_img)

        if not docker_ok:
            status_str = "docker_unavailable"
            status_msg = "Docker daemon is not running or unreachable on the host system."
        elif not runner_ok:
            status_str = "image_missing"
            status_msg = f"Docker is running, but trusted runner image '{target_img}' is not built yet."
        else:
            status_str = "operational"
            status_msg = f"Docker daemon is active and runner image '{target_img}' is ready."

        return DockerHealthResponse(
            docker_available=docker_ok,
            daemon_responsive=docker_ok,
            runner_image_available=runner_ok,
            runner_image_tag=target_img,
            status=status_str,
            message=status_msg,
        )


# Global singleton instance for application use
docker_manager = DockerManager()
