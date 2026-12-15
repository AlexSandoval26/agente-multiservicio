FROM ghcr.io/astral-sh/uv:0.11.2 AS uv
FROM python:3.12-slim

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /repo/services/conversational-agent
ENV UV_PYTHON_DOWNLOADS=never PATH="/repo/services/conversational-agent/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY llm.yaml ./
COPY src/ src/

CMD ["uvicorn", "app:app", "--factory", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8010", "--no-access-log"]
