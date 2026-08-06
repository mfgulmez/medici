# Build Stage
FROM python:3.11-slim AS builder

WORKDIR /app

# Install uv for fast package installation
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
FROM python:3.11-slim

WORKDIR /app

# Copy the virtual environment from the builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY --from=builder /app/src /app/src
COPY --from=builder /app/main.py /app/main.py
COPY --from=builder /app/scheduler.py /app/scheduler.py

# Ensure python uses the virtual environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app:$PYTHONPATH"

# Expose port for FastAPI
EXPOSE 8000

# Default command for the backend
CMD ["python", "main.py"]
