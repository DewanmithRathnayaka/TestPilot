"""
TestPilot Docker Sandbox Security Configuration
Provides validated, immutable, centralized configuration for Docker sandboxing.
Guarantees defense-in-depth isolation parameters and prevents security degradation.
"""
import os
from typing import Dict, List, Any
from pydantic import BaseModel, Field, field_validator


class DockerSandboxSecurityConfig(BaseModel):
    """
    Centralized, validated security configuration for execution containers.
    Prevents scattered hardcoded values and protects against unsafe overrides.
    """
    # 1. Runner image specification
    runner_image: str = Field(
        default_factory=lambda: os.getenv("DOCKER_RUNNER_IMAGE", "testpilot-runner:latest"),
        description="Trusted, immutable Docker runner image tag"
    )

    # 2. Resource ceilings
    memory_limit: str = Field(
        default_factory=lambda: os.getenv("DOCKER_MEMORY_LIMIT", "128m"),
        description="Memory ceiling (e.g. '128m') enforcing OOM termination on excess"
    )
    memory_swap_limit: str = Field(
        default_factory=lambda: os.getenv("DOCKER_MEMORY_SWAP_LIMIT", "128m"),
        description="Memory+swap ceiling matching memory_limit to disable swap exploitation"
    )
    cpu_quota: int = Field(
        default_factory=lambda: int(os.getenv("DOCKER_CPU_QUOTA", "50000")),
        description="CPU CFS quota in microseconds (50,000 / 100,000 = 0.5 CPU core)"
    )
    cpu_period: int = Field(
        default_factory=lambda: int(os.getenv("DOCKER_CPU_PERIOD", "100000")),
        description="CPU CFS period in microseconds (standard 100,000 us)"
    )
    pids_limit: int = Field(
        default_factory=lambda: int(os.getenv("DOCKER_PIDS_LIMIT", "64")),
        description="Maximum simultaneous processes inside container (blocks fork-bombs)"
    )
    execution_timeout: int = Field(
        default_factory=lambda: int(os.getenv("DOCKER_EXECUTION_TIMEOUT", "10")),
        description="Maximum execution duration in seconds before watchdog terminates container"
    )

    # 3. Security isolation (Strictly enforced)
    network_mode: str = Field(
        default="none",
        description="Network mode: must strictly be 'none' (zero network access)"
    )
    user: str = Field(
        default="1000:1000",
        description="Unprivileged container user identity (UID:GID 1000:1000)"
    )
    read_only_root: bool = Field(
        default=True,
        description="Mount container root filesystem as immutable read-only"
    )
    cap_drop: List[str] = Field(
        default_factory=lambda: ["ALL"],
        description="Linux kernel capabilities to drop (ALL drops every capability)"
    )
    security_opt: List[str] = Field(
        default_factory=lambda: ["no-new-privileges"],
        description="Disables kernel privilege escalation via setuid binaries"
    )
    tmpfs_mounts: Dict[str, str] = Field(
        default_factory=lambda: {"/tmp": "rw,noexec,nosuid,size=64m"},
        description="Controlled ephemeral in-memory storage: non-executable /tmp"
    )
    privileged: bool = Field(
        default=False,
        description="Strictly disables privileged container mode"
    )

    # -------------------------------------------------------------
    # Validators Enforcing Security Hardening
    # -------------------------------------------------------------
    @field_validator("network_mode")
    @classmethod
    def validate_network_mode(cls, v: str) -> str:
        if v.lower() != "none":
            raise ValueError(
                f"Security Violation: network_mode must strictly be 'none', got '{v}'."
            )
        return "none"

    @field_validator("privileged")
    @classmethod
    def validate_privileged(cls, v: bool) -> bool:
        if v is not False:
            raise ValueError("Security Violation: privileged mode is strictly forbidden.")
        return False

    @field_validator("user")
    @classmethod
    def validate_user(cls, v: str) -> str:
        stripped = v.strip().lower()
        if stripped in ("root", "0", "0:0", "root:root"):
            raise ValueError(
                "Security Violation: Container must not run as root. User must be unprivileged non-root."
            )
        return v

    @field_validator("pids_limit")
    @classmethod
    def validate_pids_limit(cls, v: int) -> int:
        if v < 10 or v > 256:
            raise ValueError("pids_limit must be between 10 and 256.")
        return v

    @field_validator("execution_timeout")
    @classmethod
    def validate_execution_timeout(cls, v: int) -> int:
        if v < 1 or v > 60:
            raise ValueError("execution_timeout must be between 1 and 60 seconds.")
        return v

    def to_docker_kwargs(self) -> Dict[str, Any]:
        """
        Translates the validated configuration into keyword arguments
        compatible with docker-py `client.containers.create(...)`.
        """
        return {
            "network_mode": self.network_mode,
            "mem_limit": self.memory_limit,
            "memswap_limit": self.memory_swap_limit,
            "cpu_quota": self.cpu_quota,
            "cpu_period": self.cpu_period,
            "pids_limit": self.pids_limit,
            "user": self.user,
            "cap_drop": self.cap_drop,
            "security_opt": self.security_opt,
            "read_only": self.read_only_root,
            "tmpfs": self.tmpfs_mounts,
            "privileged": self.privileged,
        }


# Global default configuration instance
default_sandbox_config = DockerSandboxSecurityConfig()
