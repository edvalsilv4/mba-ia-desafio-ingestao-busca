import os
import socket

import pytest


def pytest_addoption(parser):
    parser.addoption("--run-db", action="store_true", help="Testar o PostgreSQL local sem chamadas OpenAI")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--run-db"):
        for item in items:
            if "database" in item.keywords:
                item.add_marker(pytest.mark.skip(reason="Use --run-db para integração local"))


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch):
    """Falhar se um teste tentar acesso externo; permitir apenas loopback."""
    original = socket.socket.connect

    def connect(sock, address):
        if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1", "localhost"):
            raise AssertionError("Rede externa proibida nos testes locais")
        return original(sock, address)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")
    monkeypatch.setenv("ALLOW_PAID_API_CALLS", "false")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
