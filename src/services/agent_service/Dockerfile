FROM python:3.11-slim-bookworm

# Prevent Python from writing .pyc files to disk
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set working directory for the application
WORKDIR /app

# uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install OpenCode
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl unzip ca-certificates \
    && curl -fsSL https://opencode.ai/install | bash -s -- --version 1.1.25 \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/root/.opencode/bin:/app/.venv/bin:$PATH"
RUN opencode --version

# Copy application code and install dependencies
COPY . .
RUN uv sync --package agent_service --no-dev

# Change working directory
WORKDIR /app/src/services/agent_service/opencode
ENV PYTHONPATH="/app/src/services/agent_service"

# Run opencode server
EXPOSE 4096
CMD ["opencode", "serve", "--hostname", "0.0.0.0", "--port", "4096"]