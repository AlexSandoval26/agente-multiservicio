"""Sirve la aplicación de pruebas con el lote sintético explícito."""

import os
from pathlib import Path

from adapters.mcp_accounts import MCPAccounts
from app import create_app, create_store
from models.intent import demo_interpret, openrouter


def app():
    accounts = MCPAccounts(os.environ["AGENT_MCP_URL"], "2024-01-15", synthetic=True)
    use_model = os.environ.get("AGENT_TEST_OPENROUTER") == "1"
    interpret = openrouter(redact=True) if use_model else demo_interpret
    store = create_store(Path(os.environ["AGENT_DB"]), interpret, accounts=accounts, require_model=use_model)
    return create_app(store, demo=True)
