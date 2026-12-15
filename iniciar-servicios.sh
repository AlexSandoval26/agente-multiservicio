#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

mode=${1:-todos}
if (( $# > 1 )) || [[ $mode != todos && $mode != mcp && $mode != agente ]]; then
    printf 'Uso: bash iniciar-servicios.sh [todos|mcp|agente]\n' >&2
    exit 2
fi

export COBRANZA_DB=${COBRANZA_DB:-${DEMO_COLLECTIONS_DIR:-reports/008-agente-conversacional}/contexto-verificacion.sqlite}
export COBRANZA_LOG=${COBRANZA_LOG:-$(dirname -- "$COBRANZA_DB")/fallos.jsonl}
export AGENT_DB=${AGENT_DB:-${DEMO_AGENT_DIR:-reports/010-arranque-servicios}/agente-historico.sqlite}
local_mcp=http://127.0.0.1:8011
export AGENT_MCP_URL=${AGENT_MCP_URL:-$local_mcp/mcp}

if [[ $mode != agente && ! -s $COBRANZA_DB ]]; then
    printf 'Falta la publicación SQLite: %s\n' "$COBRANZA_DB" >&2
    exit 1
fi
if ! command -v uv >/dev/null; then
    printf 'Instala uv para ejecutar los servicios.\n' >&2
    exit 1
fi
if [[ $mode == todos ]] && ! command -v curl >/dev/null; then
    printf 'Instala curl para verificar el arranque de MCP.\n' >&2
    exit 1
fi

pids=()
detener() {
    if (( ${#pids[@]} )); then
        kill -TERM "${pids[@]}" 2>/dev/null || true
        wait "${pids[@]}" 2>/dev/null || true
    fi
}
trap detener EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

iniciar() {
    local service=services/$1 port=$2
    shift 2
    uv run --locked --no-dev --project "$service" uvicorn app:app --app-dir "$service/src" \
        --host 127.0.0.1 --port "$port" --no-access-log "$@" &
    pids+=("$!")
}

case "$mode" in
    mcp) iniciar collections-mcp 8011 ;;
    agente) iniciar conversational-agent 8010 --factory ;;
    todos)
        export AGENT_MCP_URL=$local_mcp/mcp
        iniciar collections-mcp 8011
        deadline=$((SECONDS + 60))
        until curl --noproxy '*' --fail --silent --max-time 1 "$local_mcp/openapi.json" >/dev/null; do
            if ! kill -0 "${pids[0]}" 2>/dev/null || (( SECONDS >= deadline )); then
                printf 'MCP no quedó disponible en %s.\n' "$local_mcp" >&2
                exit 1
            fi
            sleep 1
        done
        iniciar conversational-agent 8010 --factory
        ;;
esac

wait -n "${pids[@]}"
