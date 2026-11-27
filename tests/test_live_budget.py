from decimal import Decimal
from dataclasses import replace

import httpx
import httpx2
import pytest

from live_validation import BudgetStop, Ledger
from config import load_settings
from store import make_embeddings
from chat import make_llm


@pytest.mark.parametrize("kind", ["embedding", "chat"])
def test_usage_recorded_without_credentials(tmp_path, kind):
    ledger = Ledger(tmp_path / "ledger.json", secret="synthetic-secret")
    if kind == "embedding":
        endpoint = "/v1/embeddings"
        payload = {"model": "text-embedding-3-small", "input": [[1, 2, 3]]}
        usage = {"total_tokens": 3}
    else:
        endpoint = "/v1/chat/completions"
        payload = {"model": "gpt-4.1-mini-2025-04-14", "messages": [{"role": "user", "content": "teste"}], "max_tokens": 400}
        usage = {"prompt_tokens": 5, "completion_tokens": 10}
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json={"usage": usage}))
    with httpx.Client(transport=transport) as client, ledger.guard():
        client.post("https://api.openai.com" + endpoint, json=payload, headers={"Authorization": "Bearer synthetic-secret"})
    record = ledger.data["requests"][0]
    assert record["status"] == 200
    assert Decimal(record["cost_at_standard_rates_usd"]) <= Decimal(record["reserved_usd"])
    assert "synthetic-secret" not in ledger.path.read_text()


def test_budget_is_checked_before_sending(tmp_path):
    ledger = Ledger(tmp_path / "ledger.json")
    ledger.data["budget_usd"] = "0.000000001"
    calls = []
    transport = httpx.MockTransport(lambda request: calls.append(request))
    with httpx.Client(transport=transport) as client, ledger.guard():
        with pytest.raises(BudgetStop):
            client.post("https://api.openai.com/v1/embeddings", json={"model": "text-embedding-3-small", "input": [[1, 2, 3]]})
    assert calls == []


@pytest.mark.parametrize("url,model", [
    ("https://example.invalid/v1/embeddings", "text-embedding-3-small"),
    ("https://api.openai.com/v1/embeddings", "unapproved-model"),
])
def test_unapproved_destination_or_model_blocked(tmp_path, url, model):
    ledger = Ledger(tmp_path / "ledger.json")
    with pytest.raises(BudgetStop):
        ledger.reserve(httpx.Request("POST", url, json={"model": model, "input": [[1]]}))
    assert ledger.data["requests"] == []


def test_request_limit_survives_new_ledger_instance(tmp_path):
    path = tmp_path / "ledger.json"
    ledger = Ledger(path)
    request = httpx.Request("POST", "https://api.openai.com/v1/embeddings", json={"model": "text-embedding-3-small", "input": [[1]]})
    for _ in range(16):
        ledger.reserve(request)
    another = Ledger(path)
    with pytest.raises(BudgetStop, match="Quantidade"):
        another.reserve(request)


@pytest.mark.parametrize("kind", ["embedding", "chat"])
def test_actual_sdk_transport_is_metered(tmp_path, kind):
    settings = replace(load_settings(), allow_paid_calls=True, api_key="synthetic-not-real")
    model = make_embeddings(settings) if kind == "embedding" else make_llm(settings)
    ledger = Ledger(tmp_path / "ledger.json", secret=settings.api_key)
    sdk = model.client._client
    original = sdk._client

    def reply(request):
        if kind == "embedding":
            body = {"object": "list", "model": settings.embedding_model, "data": [{"object": "embedding", "index": 0, "embedding": [0.1, 0.2, 0.3]}], "usage": {"prompt_tokens": 3, "total_tokens": 3}}
        else:
            body = {"id": "synthetic", "object": "chat.completion", "created": 0, "model": settings.chat_model, "choices": [{"index": 0, "message": {"role": "assistant", "content": "resposta sintética"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}
        return httpx2.Response(200, json=body)

    with httpx2.Client(transport=httpx2.MockTransport(reply)) as client, ledger.guard() as guarded:
        sdk._client = client
        assert sdk._client.send.__func__ is guarded
        if kind == "embedding":
            model.client.create(input=[[1, 2, 3]], model=settings.embedding_model)
        else:
            model.invoke("Teste sintético sem rede.")
    sdk._client = original
    assert len(ledger.data["requests"]) == 1
    assert ledger.data["requests"][0]["status"] == 200


def test_previously_unmetered_attempt_remains_reserved(tmp_path):
    ledger = Ledger(tmp_path / "ledger.json")
    ledger.data["unmetered_attempts"] = [{"reserved_usd": "1.00", "embedding_calls_upper_bound": 3}]
    request = httpx.Request("POST", "https://api.openai.com/v1/embeddings", json={"model": "text-embedding-3-small", "input": [[1]]})
    with pytest.raises(BudgetStop, match="teto"):
        ledger.reserve(request)
