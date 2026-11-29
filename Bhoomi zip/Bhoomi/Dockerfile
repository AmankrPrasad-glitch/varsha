# ==============================================================================
# BHOOMI - Multi-Stage Production Dockerfile
# Teesta River Basin High-Resolution Terrain & Elevation Intelligence System
# ==============================================================================

# ------------------------------------------------------------------------------
# Stage 1: Build Dependencies & Python Wheels
# ------------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS builder

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# Install build dependencies for geospatial libraries if wheel compiling is required
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install to a target folder
COPY requirements.txt .
RUN pip install --prefix=/install -r requirements.txt

# ------------------------------------------------------------------------------
# Stage 2: Runtime Image
# ------------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS runner

LABEL maintainer="BHOOMI Geospatial Engineering Team" \
      description="Teesta River Basin Terrain & Elevation Intelligence Platform" \
      version="1.0.0"

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/install/bin:${PATH}" \
    PYTHONPATH="/app:${PYTHONPATH}" \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

# Install runtime dependencies (curl for container healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --home-dir /app --shell /bin/bash --uid 10001 bhoomi

# Copy installed Python packages from builder stage
COPY --from=builder /install /usr/local

# Copy application configuration and codebase
COPY config.py package.json requirements.txt README.md ./
COPY src/ ./src/
COPY data/ ./data/
COPY outputs/ ./outputs/
COPY tests/ ./tests/

# Set proper ownership for non-root user
RUN chown -R bhoomi:bhoomi /app

# Switch to non-privileged user for security compliance
USER bhoomi

# Expose default HTTP service port
EXPOSE 8000

# Container Healthcheck verifying FastAPI /health endpoint
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://127.0.0.1:8000/health || exit 1

# Launch BHOOMI Uvicorn HTTP server
CMD ["python", "-m", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
