import json

import httpx
import pytest
from pydantic import ValidationError

from leanbenchmark.domain import Provider
from leanbenchmark.providers import ChatProvider, ProviderError


@pytest.mark.asyncio
async def test_reasoning_parameter_compatibility_and_budget_preserved(monkeypatch):
    requests = []

    def handler(request):
        body = json.loads(request.content)
        requests.append(body)
        if "max_tokens" in body:
            return httpx.Response(400, json={"error": {"param": "max_tokens", "code": "unsupported_parameter"}})
        if "temperature" in body:
            return httpx.Response(400, json={"error": {"param": "temperature", "code": "unsupported_value"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": "by rfl"}}], "usage": {}})

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    provider = ChatProvider({"base_url": "https://fixture.invalid/v1", "model_id": "fixture", "api_key": "SECRET"})
    result = await provider.complete([{"role": "user", "content": "test"}], 1024)
    assert len(requests) == 3
    assert result["request_parameters"]["max_completion_tokens"] == 1024
    assert "temperature" not in result["request_parameters"]
    assert "messages" not in result["request_parameters"]
    assert "SECRET" not in str(result)
    await provider.complete([{"role": "user", "content": "next"}], 512)
    assert len(requests) == 4 and requests[-1]["max_completion_tokens"] == 512


@pytest.mark.asyncio
async def test_server_failure_is_not_retried_or_echoed(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(500, json={"error": {"message": "SECRET from upstream"}})

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    provider = ChatProvider({"base_url": "https://fixture.invalid/v1", "model_id": "fixture"})
    with pytest.raises(ProviderError) as failure:
        await provider.complete([{"role": "user", "content": "test"}])
    assert len(requests) == 1
    assert "SECRET" not in str(failure.value)
    assert "HTTP 500" in str(failure.value)


def mock_http(monkeypatch, handler):
    requests = []
    original = httpx.AsyncClient

    def recording(request):
        requests.append(request)
        return handler(request)

    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **kwargs: original(transport=httpx.MockTransport(recording), **kwargs))
    return requests


def response_body(**overrides):
    return {
        "id": "resp_fixture",
        "model": "gpt-6-astra-fixture-snapshot",
        "status": "completed",
        "error": None,
        "incomplete_details": None,
        "output": [
            {"type": "reasoning", "summary": [{"type": "summary_text", "text": "Not answer text"}]},
            {"type": "message", "role": "assistant", "status": "completed", "content": [
                {"type": "output_text", "text": "by\n"},
                {"type": "output_text", "text": "  rfl"},
            ]},
        ],
        "usage": {"input_tokens": 120, "input_tokens_details": {"cached_tokens": 20},
                  "output_tokens": 84, "output_tokens_details": {"reasoning_tokens": 80},
                  "total_tokens": 204},
        **overrides,
    }


def responses_provider(**overrides):
    return ChatProvider({
        "base_url": "https://fixture.invalid/v1/", "model_id": "gpt-6-astra",
        "transport": "responses", "reasoning_effort": "low", "api_key": "SECRET",
        **overrides,
    })


def sse_event(kind, data):
    return f"event: {kind}\ndata: {json.dumps({'type': kind, **data})}\n\n"


def test_provider_schema_is_backward_compatible_and_validates_choices():
    legacy = Provider(model_id="fixture")
    assert legacy.transport == "chat_completions"
    assert legacy.reasoning_effort is None
    for transport in ("chat_completions", "responses"):
        for effort in (None, "none", "minimal", "low", "medium", "high", "xhigh", "max"):
            config = Provider(model_id="gpt-6-astra", transport=transport, reasoning_effort=effort)
            assert config.model_dump()["reasoning_effort"] == effort
    for fields in ({"transport": "automatic"}, {"reasoning_effort": "lower"}, {"reasoning_effort": ""}):
        with pytest.raises(ValidationError):
            Provider(**fields)
        with pytest.raises(ProviderError):
            responses_provider(**fields)


def test_provider_fields_round_trip_without_replacing_saved_key(tmp_path, checker, monkeypatch):
    # Importing app creates its default store: isolate it before import as well
    # as isolating the app under test, so no real settings or credentials are read.
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "module-data"))
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    from fastapi.testclient import TestClient

    from leanbenchmark.app import create_app

    app = create_app(tmp_path / "test-data", tmp_path / "Title", checker)
    with TestClient(app) as client:
        payload = {
            "solver": {"base_url": "https://fixture.invalid/v1", "model_id": "fixture", "api_key": "SECRET"},
            "reviewer": {"model_id": "review-fixture"},
        }
        assert client.put("/api/settings", json=payload).status_code == 200
        payload["solver"] = {
            "base_url": "https://fixture.invalid/v1", "model_id": "gpt-6-astra",
            "transport": "responses", "reasoning_effort": "low",
        }
        saved = client.put("/api/settings", json=payload)
        assert saved.status_code == 200
        public = client.get("/api/settings").json()
        assert public["solver"]["transport"] == "responses"
        assert public["solver"]["reasoning_effort"] == "low"
        assert public["solver"]["model_id"] == "gpt-6-astra"
        assert public["solver"]["has_key"]
        assert public["reviewer"]["transport"] == "chat_completions"
        assert public["reviewer"]["reasoning_effort"] is None
        assert "SECRET" not in saved.text and "api_key" not in saved.text
        assert app.state.store.settings(secrets=True)["solver"]["api_key"] == "SECRET"
        payload["solver"]["reasoning_effort"] = None
        reset = client.put("/api/settings", json=payload)
        assert reset.status_code == 200 and reset.json()["solver"]["reasoning_effort"] is None
        assert reset.json()["solver"]["has_key"]


@pytest.mark.asyncio
@pytest.mark.parametrize("effort", [None, "none", "minimal", "low", "medium", "high", "xhigh", "max"])
async def test_responses_request_usage_and_exact_provenance(monkeypatch, effort):
    requests = mock_http(monkeypatch, lambda request: httpx.Response(200, json=response_body()))
    messages = [{"role": "system", "content": "System fixture"}, {"role": "user", "content": "PRIVATE_INPUT"},
                {"role": "assistant", "content": "by sorry"}, {"role": "user", "content": "Repair it"}]
    result = await responses_provider(reasoning_effort=effort).complete(messages, 2048)
    assert len(requests) == 1
    assert str(requests[0].url) == "https://fixture.invalid/v1/responses"
    assert requests[0].headers["authorization"] == "Bearer SECRET"
    body = json.loads(requests[0].content)
    assert body["model"] == "gpt-6-astra"
    assert body["input"] == messages and body["max_output_tokens"] == 2048
    assert body["store"] is False and body["stream"] is False
    assert not {"messages", "max_tokens", "max_completion_tokens", "temperature", "top_p"} & body.keys()
    if effort is None:
        assert "reasoning" not in body
    else:
        assert body["reasoning"] == {"effort": effort}
    assert result["content"] == "by\n  rfl"
    assert result["usage"] == response_body()["usage"]
    assert result["usage"]["output_tokens_details"]["reasoning_tokens"] == 80
    assert result["model"] == "gpt-6-astra-fixture-snapshot"
    assert result["response_id"] == "resp_fixture"
    assert result["status"] == "completed" and result["transport"] == "responses"
    assert result["request_parameters"] == {
        "transport": "responses", **{key: value for key, value in body.items() if key != "input"},
    }
    assert "SECRET" not in str(result) and "PRIVATE_INPUT" not in str(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("model,effort", [("gpt-6-astra", "low"), ("gpt-6-astra", None),
                                       ("gpt-6-astra-fixture", None), ("other-model", "low")])
async def test_chat_reasoning_preserved_and_sampling_omitted(monkeypatch, model, effort):
    usage = {"prompt_tokens": 30, "completion_tokens": 14, "total_tokens": 44,
             "completion_tokens_details": {"reasoning_tokens": 10}}
    requests = mock_http(monkeypatch, lambda request: httpx.Response(200, json={
        "model": "fixture-snapshot", "choices": [{"message": {"content": "by rfl"}, "finish_reason": "stop"}],
        "usage": usage,
    }))
    result = await responses_provider(transport="chat_completions", model_id=model,
                                      reasoning_effort=effort).complete([{"role": "user", "content": "test"}], 900)
    assert requests[0].url.path == "/v1/chat/completions"
    body = json.loads(requests[0].content)
    assert body["max_completion_tokens"] == 900
    assert "temperature" not in body and "top_p" not in body and "reasoning" not in body
    if effort is not None:
        assert body["reasoning_effort"] == effort
    else:
        assert "reasoning_effort" not in body
    assert result["usage"] == usage
    assert result["request_parameters"]["model"] == model
    assert result["model"] == "fixture-snapshot"


@pytest.mark.asyncio
@pytest.mark.parametrize("transport,parameter", [("chat_completions", "reasoning_effort"),
                                              ("responses", "reasoning.effort")])
async def test_rejected_effort_is_never_removed_or_downgraded(monkeypatch, transport, parameter):
    requests = mock_http(monkeypatch, lambda request: httpx.Response(400, json={
        "error": {"param": parameter, "code": "unsupported_value", "message": "SECRET choose high instead"},
    }))
    provider = responses_provider(transport=transport)
    with pytest.raises(ProviderError, match="HTTP 400") as failure:
        await provider.complete([{"role": "user", "content": "test"}])
    assert len(requests) == 1 and provider.reasoning_effort == "low"
    parameters = failure.value.metadata["request_parameters"]
    assert (parameters["reasoning"] if transport == "responses" else parameters["reasoning_effort"]) in (
        {"effort": "low"}, "low",
    )
    assert "SECRET" not in str(failure.value) and "SECRET" not in str(failure.value.metadata)


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["incomplete", "failed", "cancelled", "queued", "in_progress"])
async def test_noncomplete_responses_are_errors_with_usage(monkeypatch, status):
    mock_http(monkeypatch, lambda request: httpx.Response(200, json=response_body(
        status=status, incomplete_details={"reason": "max_output_tokens"},
        error={"message": "SECRET from upstream"} if status == "failed" else None,
    )))
    with pytest.raises(ProviderError) as failure:
        await responses_provider().complete([{"role": "user", "content": "test"}], 256)
    assert "SECRET" not in str(failure.value) and "SECRET" not in str(failure.value.metadata)
    assert failure.value.metadata["status"] == status
    assert failure.value.metadata["usage"] == response_body()["usage"]
    assert failure.value.metadata["request_parameters"]["max_output_tokens"] == 256
    assert "content" not in failure.value.metadata
    if status == "incomplete":
        assert failure.value.metadata["incomplete_details"] == {"reason": "max_output_tokens"}


@pytest.mark.asyncio
async def test_unknown_incomplete_reason_and_completed_error_are_sanitized(monkeypatch):
    for body in (
        response_body(status="incomplete", incomplete_details={"reason": "SECRET"}),
        response_body(error={"message": "SECRET"}),
    ):
        mock_http(monkeypatch, lambda request: httpx.Response(200, json=body))
        with pytest.raises(ProviderError) as failure:
            await responses_provider().complete([])
        assert "SECRET" not in str(failure.value) and "SECRET" not in str(failure.value.metadata)
        monkeypatch.undo()


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [
    [], {"error": {"message": "SECRET"}}, response_body(output=[]), response_body(output={}),
    response_body(output=[{"type": "message", "role": "assistant", "content": [
        {"type": "refusal", "refusal": "SECRET"}]}]),
    response_body(output=[{"type": "message", "role": "assistant", "status": "incomplete", "content": []}]),
    response_body(output=[{"type": "message", "role": "assistant", "content": [
        {"type": "output_text", "text": {"message": "SECRET"}}]}]),
    response_body(usage="SECRET"), response_body(model=["SECRET"]),
])
async def test_responses_malformed_empty_and_refusal_are_sanitized_errors(monkeypatch, body):
    requests = mock_http(monkeypatch, lambda request: httpx.Response(200, json=body))
    with pytest.raises(ProviderError) as failure:
        await responses_provider().complete([])
    assert len(requests) == 1
    assert "SECRET" not in str(failure.value) and "SECRET" not in str(failure.value.metadata)


@pytest.mark.asyncio
@pytest.mark.parametrize("finish_reason", ["length", "content_filter"])
async def test_chat_truncation_is_not_treated_as_a_complete_proof(monkeypatch, finish_reason):
    mock_http(monkeypatch, lambda request: httpx.Response(200, json={
        "choices": [{"message": {"content": "by"}, "finish_reason": finish_reason}],
        "usage": {"completion_tokens": 128},
    }))
    with pytest.raises(ProviderError, match="incomplete") as failure:
        await responses_provider(transport="chat_completions").complete([])
    assert failure.value.metadata["usage"] == {"completion_tokens": 128}
    assert failure.value.metadata["finish_reason"] == finish_reason


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["chat_completions", "responses"])
@pytest.mark.parametrize("status", [301, 401, 429, 500])
async def test_http_failures_never_retry_redirect_or_echo_body(monkeypatch, transport, status):
    requests = mock_http(monkeypatch, lambda request: httpx.Response(
        status, text="SECRET echoed Authorization", headers={"location": "https://untrusted.invalid"},
    ))
    with pytest.raises(ProviderError, match=f"HTTP {status}") as failure:
        await responses_provider(transport=transport).complete([])
    assert len(requests) == 1
    assert "SECRET" not in str(failure.value)
    assert failure.value.metadata["http_status"] == status


@pytest.mark.asyncio
async def test_transport_errors_are_sanitized_without_retries(monkeypatch):
    def handler(request):
        raise httpx.ReadTimeout("SECRET from connection", request=request)

    requests = mock_http(monkeypatch, handler)
    with pytest.raises(ProviderError, match="transport failure") as failure:
        await responses_provider().complete([])
    assert len(requests) == 1
    assert "SECRET" not in str(failure.value) and failure.value.__suppress_context__
    assert failure.value.metadata["request_parameters"]["reasoning"] == {"effort": "low"}


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [
    {"param": "stream", "code": "unsupported_value", "message": "SECRET"},
    {"message": "Stream must be set to true."},
])
async def test_stream_required_fallback_is_cached_and_preserves_parameters(monkeypatch, error):
    def handler(request):
        body = json.loads(request.content)
        if not body["stream"]:
            return httpx.Response(400, json={"error": error})
        events = ": heartbeat\r\n\r\n"
        events += sse_event("response.output_text.delta", {"delta": "must not duplicate final text"})
        terminal = json.dumps({"type": "response.completed", "response": response_body()})
        # Multiline data is joined with newlines; CRLF and a trailing [DONE] are valid.
        events += "event: response.completed\r\ndata: " + terminal.replace(
            ', "response":', ',\r\ndata: "response":', 1,
        ) + "\r\n\r\ndata: [DONE]\r\n\r\n"
        return httpx.Response(200, text=events, headers={"content-type": "text/event-stream; charset=utf-8"})

    requests = mock_http(monkeypatch, handler)
    provider = responses_provider()
    result = await provider.complete([{"role": "user", "content": "test"}], 1024)
    assert len(requests) == 2
    assert result["content"] == "by\n  rfl" and result["usage"] == response_body()["usage"]
    assert result["request_parameters"]["stream"] is True
    first, second = [json.loads(request.content) for request in requests]
    assert {**first, "stream": True} == second
    assert second["reasoning"] == {"effort": "low"} and second["max_output_tokens"] == 1024
    await provider.complete([], 512)
    assert len(requests) == 3 and json.loads(requests[-1].content)["stream"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["incomplete", "failed"])
async def test_sse_terminal_failures_keep_usage(monkeypatch, status):
    body = response_body(status=status, incomplete_details={"reason": "max_output_tokens"})
    mock_http(monkeypatch, lambda request: httpx.Response(
        200, text=sse_event(f"response.{status}", {"response": body}),
        headers={"content-type": "text/event-stream"},
    ))
    with pytest.raises(ProviderError) as failure:
        await responses_provider().complete([])
    assert failure.value.metadata["status"] == status
    assert failure.value.metadata["usage"] == body["usage"]


@pytest.mark.asyncio
@pytest.mark.parametrize("stream", [
    sse_event("response.output_text.delta", {"delta": "by rfl"}) + "data: [DONE]\n\n",
    sse_event("error", {"message": "SECRET"}),
    'event: response.completed\ndata: {"SECRET":\n\n',
    sse_event("response.completed", {"response": response_body(status="incomplete")}),
    "event: response.completed\ndata: []\n\n",
    sse_event("response.completed", {"response": response_body()}) * 2,
    'event: response.completed\ndata: {"type":"response.failed","message":"SECRET"}\n\n',
])
async def test_sse_truncation_errors_and_invalid_events_are_not_success(monkeypatch, stream):
    requests = mock_http(monkeypatch, lambda request: httpx.Response(
        200, text=stream, headers={"content-type": "text/event-stream"},
    ))
    with pytest.raises(ProviderError) as failure:
        await responses_provider().complete([])
    assert len(requests) == 1
    assert "SECRET" not in str(failure.value) and "SECRET" not in str(failure.value.metadata)
