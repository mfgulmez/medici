# Build Stage
# Pinning to python:3.11-slim-bookworm
FROM python:3.11-slim-bookworm AS builder

WORKDIR /app

# Install uv for fast package installation (Pinned version)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Copy project configuration
COPY pyproject.toml uv.lock ./

# Install dependencies without installing the project itself
RUN uv sync --frozen --no-dev --no-install-project

# Copy the source code
COPY src /app/src
COPY main.py /app/main.py
COPY scheduler.py /app/scheduler.py

# Production Stage
FROM python:3.11-slim-bookworm

# Create a non-root user and group
RUN groupadd -r appgroup && useradd -r -m -g appgroup -d /home/appuser -s /bin/bash appuser

WORKDIR /app

# Copy the virtual environment from the builder
COPY --from=builder --chown=appuser:appgroup /app/.venv /app/.venv

# Copy application code
COPY --from=builder --chown=appuser:appgroup /app/src /app/src
COPY --from=builder --chown=appuser:appgroup /app/main.py /app/main.py
COPY --from=builder --chown=appuser:appgroup /app/scheduler.py /app/scheduler.py

# Copy entrypoint script
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh

# Ensure python uses the virtual environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app:$PYTHONPATH"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/home/appuser
ENV PLAYWRIGHT_BROWSERS_PATH=/home/appuser/.cache/ms-playwright

# Apply OS security patches, upgrade vulnerable system Python tools, install Playwright dependencies & Chromium browser
RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends gosu \
    && pip install --no-cache-dir --upgrade setuptools wheel \
    && playwright install-deps chromium \
    && playwright install chromium \
    && chown -R appuser:appgroup /home/appuser \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Add a healthcheck to ensure the API is responsive
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Expose port for FastAPI
EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]

# Default command for the backend
CMD ["python", "main.py"]
