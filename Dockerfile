# ---- Stage 1: build dependencies ----
FROM python:3.9-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install system-wide (no --user) so packages land in /usr/local,
# which is world-readable and safe to copy into the runtime stage.
RUN pip install --no-cache-dir -r requirements.txt


# ---- Stage 2: runtime image ----
FROM python:3.9-slim

WORKDIR /app

# Runtime-only system deps: MySQL client library + curl (for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    default-libmysqlclient-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy compiled packages and entrypoints from builder into system Python paths.
# /usr/local/lib/.../site-packages  → Python modules (Flask, gunicorn, etc.)
# /usr/local/bin                    → console scripts (gunicorn binary)
COPY --from=builder /usr/local/lib/python3.9/site-packages /usr/local/lib/python3.9/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Create non-root user
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

# Copy application source (owned by appuser)
COPY --chown=appuser:appgroup . .

USER appuser

EXPOSE 5000

# python -m gunicorn resolves through the interpreter, not a root-owned PATH entry.
CMD ["python", "-m", "gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "60", "app:app"]
