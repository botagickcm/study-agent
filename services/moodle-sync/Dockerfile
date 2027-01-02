FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY pyproject.toml uv.lock ./
COPY libs ./libs
COPY services ./services
RUN uv sync --frozen --no-dev --package moodle-sync
RUN useradd --create-home app
USER app
ENV PATH="/app/.venv/bin:$PATH"
WORKDIR /app/services/moodle-sync
CMD ["celery", "-A", "moodle_sync.worker", "worker", "--loglevel=info"]