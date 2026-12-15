FROM ghcr.io/astral-sh/uv:0.11.2 AS uv
FROM python:3.12-slim

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /repo/services/collections-mcp
ENV UV_PYTHON_DOWNLOADS=never PATH="/repo/services/collections-mcp/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY src/ src/

ENTRYPOINT ["/bin/sh", "-ec", "test -s \"$COBRANZA_DB\" || { echo 'Falta la publicación SQLite de cobranza.' >&2; exit 1; }; exec \"$@\"", "--"]
CMD ["uvicorn", "app:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8011", "--no-access-log"]
