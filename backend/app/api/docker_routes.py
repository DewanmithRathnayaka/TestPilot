"""
Docker API Router
Exposes safe, non-sensitive Docker daemon status and diagnostics:
- GET /api/docker/health (Diagnostic status of Docker daemon and runner image)

SECURITY NOTE:
- Never exposes internal host filesystem paths or daemon socket credentials.
- Never starts or creates containers during health check probes.
- Never exposes endpoints allowing arbitrary unauthenticated container creation.
"""
from fastapi import APIRouter, status
from app.schemas.docker_schemas import DockerHealthResponse
from app.services.docker_manager import docker_manager

router = APIRouter(prefix="/docker", tags=["Docker Sandbox"])


@router.get(
    "/health",
    response_model=DockerHealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Docker Daemon and Runner Image Health Status"
)
def get_docker_health() -> DockerHealthResponse:
    """
    Returns the real-time availability of the Docker daemon and the trusted runner image.
    Safe diagnostic probe that does NOT create, start, or alter any containers.
    """
    return docker_manager.get_health_summary()
