# Stage 1: Build the frontend
FROM node:26-slim AS frontend-builder
WORKDIR /app/frontend

# Install pnpm
ENV PNPM_HOME=/pnpm
ENV PATH="$PNPM_HOME/bin:$PATH"
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && curl -fsSL https://get.pnpm.io/install.sh -o /tmp/install-pnpm.sh \
    && PNPM_VERSION=12.16.1 SHELL=/bin/bash sh /tmp/install-pnpm.sh \
    && rm /tmp/install-pnpm.sh \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies first
COPY frontend/package.json frontend/pnpm-lock.yaml* frontend/pnpm-workspace.yaml* ./
RUN CI=true pnpm install --frozen-lockfile

# Build the frontend
COPY frontend/ ./
RUN pnpm run build


# Stage 2: Serve with Python using uv
FROM python:3.15-slim
WORKDIR /app

# Install uv for fast Python package management
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /uvx /bin/

# Install the dependencies using uv
COPY pyproject.toml uv.toml uv.lock* README.md ./
RUN uv sync --frozen --no-dev

# Copy the remaining project files
COPY . .

# Overwrite the frontend directory with the built assets from Stage 1
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

# Expose the API port
EXPOSE 5000

# Environment variables
ENV PYTHONUNBUFFERED=1

# Entrypoint: hydrate disposable SQLite cache from committed JSON snapshots.
RUN printf '#!/bin/sh\nuv run --no-dev ./scripts/migrate_results.py --db /app/benchmark_results.db hydrate\nexec "$@"\n' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]

# Command to run the application binding to 0.0.0.0
CMD ["uv", "run", "--no-dev", "./view_results.py", "--db", "/app/benchmark_results.db", "--skip-hydrate", "web", "--host", "0.0.0.0", "--port", "5000", "--skip-frontend-build"]
