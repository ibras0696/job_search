# JobPilot backend image (api / worker / beat share this image).
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps for asyncpg / cryptography wheels are prebuilt; keep image lean.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Install the package + deps. The project installs itself (packages = ["src"]),
# so the source must be present at build time; copy pyproject + src together.
COPY pyproject.toml ./
COPY src ./src
RUN pip install --upgrade pip && pip install ".[dev]" \
    && python -m playwright install chromium --with-deps

# Remaining app files (alembic, tests, configs). In dev the host volume shadows
# /app and uvicorn --reload runs the mounted source.
COPY . .

EXPOSE 8000

# Default command is the API; worker/beat override it in compose.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
