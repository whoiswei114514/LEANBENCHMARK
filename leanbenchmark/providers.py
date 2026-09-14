from __future__ import annotations

import json
import re

import httpx


class ProviderError(RuntimeError):
    pass


def extract_json(content: str) -> dict | list:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProviderError("Provider did not return valid JSON") from exc
    if not isinstance(data, (dict, list)):
        raise ProviderError("Provider JSON must be an object or array")
    return data


def extract_proof(content: str) -> str:
    blocks = re.findall(r"```(?:lean4?|text)?\s*\n(.*?)```", content, re.DOTALL)
    return (blocks[0] if blocks else content).strip()


class ChatProvider:
    def __init__(self, config: dict):
        self.base_url = config["base_url"].rstrip("/")
        self.model_id = config.get("model_id", "")
        self.key = config.get("api_key", "")
        self.token_parameter = "max_tokens"
        self.send_temperature = True

    async def complete(self, messages: list[dict], max_tokens: int = 4096) -> dict:
        if not self.model_id:
            raise ProviderError("Configure the provider model ID first")
        headers = {"Authorization": "Bearer " + self.key} if self.key else {}
        payload = {"model": self.model_id, "messages": messages, self.token_parameter: max_tokens,
                   "stream": False}
        if self.send_temperature:
            payload["temperature"] = 0
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(180, connect=20), follow_redirects=False) as client:
                for _ in range(3):
                    response = await client.post(self.base_url + "/chat/completions", headers=headers,
                                                 json=payload)
                    if response.status_code != 400:
                        break
                    try:
                        error = response.json().get("error", {})
                        parameter = error.get("param") if isinstance(error, dict) else None
                    except ValueError:
                        break
                    if parameter == "max_tokens" and "max_tokens" in payload:
                        payload["max_completion_tokens"] = payload.pop("max_tokens")
                        self.token_parameter = "max_completion_tokens"
                    elif parameter == "temperature" and "temperature" in payload:
                        payload.pop("temperature")
                        self.send_temperature = False
                    else:
                        break
        except httpx.HTTPError as exc:
            raise ProviderError(f"Provider transport failure ({type(exc).__name__})") from exc
        if response.status_code != 200:
            # An upstream error may echo Authorization. Never persist its body.
            raise ProviderError(f"Provider returned HTTP {response.status_code}; check endpoint and model")
        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise ValueError("Non-text completion")
            return {"content": content, "usage": data.get("usage", {}),
                    "model": data.get("model", self.model_id),
                    "request_parameters": {k: v for k, v in payload.items() if k != "messages"}}
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError("Unexpected chat-completions response schema") from exc
