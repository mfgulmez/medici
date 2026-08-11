# Build Stage
# Pinning to explicit SHA256 digest for immutability (python:3.11.9-slim-bookworm)
FROM python:3.11.9-slim-bookworm@sha256:8894101e4a77918f773ef13f2780e9275eb1f29b47e5b2bb519e4854583ec66e AS builder

WORKDIR /app

# Install uv for fast package installation (Pinned version)
COPY --from=ghcr.io/astral-sh/uv:0.3.0 /uv /bin/uv

# Copy project configuration
COPY pyproject.toml uv.lock ./

# Install dependencies without installing the project itself
RUN uv sync --frozen --no-dev --no-install-project

# Copy the source code
COPY src /app/src
COPY main.py /app/main.py
COPY scheduler.py /app/scheduler.py

# Production Stage
FROM python:3.11.9-slim-bookworm@sha256:8894101e4a77918f773ef13f2780e9275eb1f29b47e5b2bb519e4854583ec66e


# Apply OS security patches and upgrade vulnerable system Python tools
RUN apt-get update && apt-get upgrade -y \
    && pip install --no-cache-dir --upgrade setuptools wheel \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user and group
RUN groupadd -r appgroup && useradd -r -g appgroup -s /usr/sbin/nologin appuser

WORKDIR /app

# Copy the virtual environment from the builder
COPY --from=builder --chown=appuser:appgroup /app/.venv /app/.venv

# Copy application code
COPY --from=builder --chown=appuser:appgroup /app/src /app/src
COPY --from=builder --chown=appuser:appgroup /app/main.py /app/main.py
COPY --from=builder --chown=appuser:appgroup /app/scheduler.py /app/scheduler.py

# Drop privileges to the non-root user
USER appuser

# Ensure python uses the virtual environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app:$PYTHONPATH"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Add a healthcheck to ensure the API is responsive
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Expose port for FastAPI
EXPOSE 8000

# Default command for the backend
CMD ["python", "main.py"]
