import json

import httpx
import pytest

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

