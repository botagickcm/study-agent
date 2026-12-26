FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
COPY libs ./libs
COPY services ./services
RUN uv sync --frozen --no-dev --package tasks

ENV PATH="/app/.venv/bin:$PATH"
WORKDIR /app/services/tasks
CMD ["uvicorn", "tasks.main:app", "--host", "0.0.0.0", "--port", "8000"]