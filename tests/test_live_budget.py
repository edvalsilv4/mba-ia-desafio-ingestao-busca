from decimal import Decimal
from dataclasses import replace
import json

import httpx
import httpx2
import pytest

from live_validation import BudgetStop, Ledger, passed
from errors import AppError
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
            payload = json.loads(request.content)
            assert payload["response_format"]["type"] == "json_schema"
            assert payload["response_format"]["json_schema"]["strict"] is True
            assert not payload.get("tools") and not payload.get("functions")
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


def test_authorized_resume_preserves_previous_reserve(tmp_path):
    ledger = Ledger(tmp_path / "ledger.json")
    ledger.data["phases"]["ingest"] = "failed"
    ledger.data["failure_type"] = "AppError"
    ledger.data["unmetered_attempts"] = [{"reserved_usd": "1.00", "embedding_calls_upper_bound": 3}]
    ledger.begin_phase("ingest", resume_failed=True)
    assert ledger.data["budget_usd"] == "1.00"
    assert ledger.data["authorized_resumptions"][0]["previous_status"] == "failed"
    request = httpx.Request("POST", "https://api.openai.com/v1/embeddings", json={"model": "text-embedding-3-small", "input": [[1]]})
    with pytest.raises(BudgetStop, match="teto"):
        ledger.reserve(request)


@pytest.mark.parametrize("status", ["failed", "completed"])
def test_phase_cannot_repeat_automatically(tmp_path, status):
    ledger = Ledger(tmp_path / "ledger.json")
    ledger.data["phases"]["ingest"] = status
    with pytest.raises(AppError):
        ledger.begin_phase("ingest")


def test_regression_keeps_history_budget_and_stops_at_twelve_more_calls(tmp_path):
    ledger = Ledger(tmp_path / "ledger.json")
    ledger.data["phases"] = dict.fromkeys(["ingest", "chat", "adversarial"], "completed")
    ledger.data["results"] = [{"case": "partial", "passed": False}]
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions", json={
        "model": "gpt-4.1-mini-2025-04-14", "messages": [], "max_tokens": 400,
    })
    for _ in range(12):
        ledger.reserve(request)
    ledger.begin_phase("regression")
    for _ in range(12):
        ledger.reserve(request)
    assert ledger.data["results"] == [{"case": "partial", "passed": False}]
    assert ledger.data["budget_usd"] == "1.00"
    with pytest.raises(BudgetStop, match="Quantidade"):
        Ledger(ledger.path).reserve(request)
    with pytest.raises(AppError):
        ledger.begin_phase("regression")


def test_regression_requires_initial_results_and_respects_total_budget(tmp_path):
    ledger = Ledger(tmp_path / "ledger.json")
    ledger.data["phases"]["ingest"] = "completed"
    with pytest.raises(AppError):
        ledger.begin_phase("regression")
    ledger.data["phases"].update(chat="completed", adversarial="completed")
    ledger.data["unmetered_attempts"] = [{"reserved_usd": "1.00", "embedding_calls_upper_bound": 3}]
    ledger.begin_phase("regression")
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions", json={
        "model": "gpt-4.1-mini-2025-04-14", "messages": [], "max_tokens": 400,
    })
    with pytest.raises(BudgetStop, match="teto"):
        ledger.reserve(request)


def test_revenue_check_rejects_foundation_year_as_revenue_period():
    assert passed("A empresa faturou R$ 10.000.000,00.", "revenue")
    assert not passed("A empresa faturou R$ 10.000.000,00 em 2025.", "revenue")


def test_final_regression_requires_findings_and_cannot_repeat(tmp_path):
    ledger = Ledger(tmp_path / "ledger.json")
    ledger.data["phases"] = dict.fromkeys(["ingest", "chat", "adversarial", "regression"], "completed")
    with pytest.raises(AppError):
        ledger.begin_phase("regression_final")
    ledger.data["phases"]["regression"] = "completed_with_findings"
    ledger.begin_phase("regression_final")
    assert ledger.data["regression_scope"]["additional_chat_calls"] == 24
    with pytest.raises(AppError):
        ledger.begin_phase("regression_final")
