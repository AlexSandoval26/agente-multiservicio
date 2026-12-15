#!/usr/bin/env bash
# Desde la raíz, con los dos entornos uv preparados y Chromium disponible.
set -euo pipefail
tmp=$(mktemp -d)
mcp=services/collections-mcp
agent=services/conversational-agent
export COBRANZA_DB="$tmp/cobranza.sqlite" AGENT_DB="$tmp/agente.sqlite"
export AGENT_MCP_URL=http://127.0.0.1:18011/mcp AGENT_TEST_OPENROUTER=0
export GRADIO_ANALYTICS_ENABLED=False LITELLM_LOCAL_MODEL_COST_MAP=True
export PYTHONDONTWRITEBYTECODE=1
PYTHONPATH="$mcp/src" "$mcp/.venv/bin/python" "$mcp/tests/carga/preparar_demo_contexto.py"
pids=()
trap 'for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done' EXIT
"$mcp/.venv/bin/python" -m uvicorn app:app --app-dir "$mcp/src" --port 18011 >"$tmp/mcp.log" 2>&1 &
pids+=("$!")
PYTHONPATH="$agent/src" "$agent/.venv/bin/python" -m uvicorn mcp_test_app:app --factory --app-dir "$agent/tests/conversation" --port 18010 >"$tmp/agente.log" 2>&1 &
pids+=("$!")
echo "Registros locales en $tmp"
for url in http://127.0.0.1:18011/openapi.json http://127.0.0.1:18010/demo/config; do
  curl --noproxy '*' --retry 20 --retry-connrefused --retry-delay 1 --fail -s "$url" >/dev/null
done
kill -0 "${pids[@]}"
node specs/014-presentacion/capturar.cjs
