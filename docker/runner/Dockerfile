# ==============================================================================
# TestPilot – Trusted Python Test Execution Runner
# Base image for sandboxed automated test execution.
# ==============================================================================

# 1. Base Image: Use official, lightweight, pinned Python 3.11 Debian Slim
FROM python:3.11-slim-bookworm

# 2. Environment Variables:
# - PYTHONDONTWRITEBYTECODE: Prevents writing .pyc bytecode files inside container
# - PYTHONUNBUFFERED: Flushes stdout and stderr immediately without buffering
# - PIP_NO_CACHE_DIR: Disables pip caching to keep image lean
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# 3. Security: Create an unprivileged non-root user and group (UID/GID 1000)
# Running as root inside a container is a major security hazard.
# We create a restricted 'sandboxuser' with no sudo or administrative privileges.
RUN groupadd -g 1000 sandboxgroup && \
    useradd -u 1000 -g sandboxgroup -s /bin/bash -m sandboxuser

# 4. Install trusted, pinned testing dependencies:
# Only pre-approved test execution packages are installed.
# We NEVER install student dependencies here.
RUN pip install --no-cache-dir \
    pytest==8.1.1 \
    pytest-json-report==1.5.0

# 5. Set controlled working directory and ensure ownership
WORKDIR /workspace
RUN chown -R sandboxuser:sandboxgroup /workspace

# 6. Switch to unprivileged user
USER sandboxuser:sandboxgroup

# 7. Default command (Harmless diagnostic echo)
# Can be overridden during container creation with specific test commands
CMD ["python", "-c", "print('TestPilot Docker Runner Ready')"]
