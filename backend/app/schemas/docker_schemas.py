"""
Docker Subsystem Schemas
Defines structured response models for Docker daemon health diagnostics
and container execution lifecycle tracking.
"""
from typing import Optional, List
from pydantic import BaseModel, Field


class DockerHealthResponse(BaseModel):
    """Safe, non-sensitive Docker daemon status report."""
    docker_available: bool = Field(..., description="Whether Docker daemon is running and reachable")
    daemon_responsive: bool = Field(..., description="Whether client ping to Docker Engine succeeded")
    runner_image_available: bool = Field(..., description="Whether the trusted TestPilot runner image exists locally")
    runner_image_tag: str = Field(..., description="Configured image tag for the runner environment")
    status: str = Field(..., description="'operational', 'docker_unavailable', or 'image_missing'")
    message: str = Field(..., description="Safe human-readable status explanation")


class SafeContainerRunResult(BaseModel):
    """Results from executing a safe, pre-approved test command inside a restricted sandbox."""
    container_id: Optional[str] = Field(None, description="Short container identifier (first 12 characters)")
    image: str = Field(..., description="Docker image used for execution")
    command: List[str] = Field(..., description="Harmless test command executed")
    exit_code: Optional[int] = Field(None, description="Process exit code (0 for success, >0 for errors)")
    stdout: str = Field("", description="Standard output captured from container")
    stderr: str = Field("", description="Standard error captured from container")
    timed_out: bool = Field(False, description="Whether the container exceeded the maximum execution timeout")
    duration_seconds: float = Field(..., description="Execution duration in seconds")
    cleaned_up: bool = Field(..., description="Whether container was successfully destroyed and removed")
