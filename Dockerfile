# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.13.15-python3.15-trixie-slim AS build

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV UV_NO_DEV=1
ENV UV_PYTHON_DOWNLOADS=0

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project

COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable

# runtime
FROM python:3.15-slim-trixie

RUN groupadd --system --gid 10001 app \
 && useradd --system --gid 10001 --uid 10001 --create-home app

WORKDIR /app
COPY --from=build --chown=app:app /app/.venv /app/.venv
COPY --from=build --chown=app:app /app/app /app/app
COPY --from=build --chown=app:app --chmod=755 \
    /app/docker-entrypoint.sh /app/docker-entrypoint.sh
COPY --from=build --chown=app:app /app/alembic.ini /app/alembic.ini

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV VIRTUAL_ENV=/app/.venv
ENV PATH="/app/.venv/bin:$PATH"

USER app

EXPOSE 9000

ENTRYPOINT ["/app/docker-entrypoint.sh"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9000"]
