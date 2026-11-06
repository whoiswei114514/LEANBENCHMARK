from __future__ import annotations

import json
import re

import httpx


class ProviderError(RuntimeError):
    def __init__(self, message: str, *, metadata: dict | None = None):
        super().__init__(message)
        self.metadata = metadata or {}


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
        self.transport = config.get("transport", "chat_completions")
        self.reasoning_effort = config.get("reasoning_effort")
        if self.transport not in ("chat_completions", "responses"):
            raise ProviderError("Unsupported provider transport")
        if self.reasoning_effort not in (None, "none", "minimal", "low", "medium", "high", "xhigh", "max"):
            raise ProviderError("Unsupported reasoning effort")
        astra = self.model_id == "gpt-6-astra" or self.model_id.startswith("gpt-6-astra-")
        self.send_temperature = self.reasoning_effort is None and not astra
        self.token_parameter = "max_tokens" if self.send_temperature else "max_completion_tokens"
        self.stream_responses = False

    async def complete(self, messages: list[dict], max_tokens: int = 4096) -> dict:
        if not self.model_id:
            raise ProviderError("Configure the provider model ID first")
        headers = {"Authorization": "Bearer " + self.key} if self.key else {}
        if self.transport == "responses":
            endpoint = "/responses"
            payload = {"model": self.model_id, "input": messages, "max_output_tokens": max_tokens,
                       "stream": self.stream_responses, "store": False}
            if self.reasoning_effort is not None:
                payload["reasoning"] = {"effort": self.reasoning_effort}
        else:
            endpoint = "/chat/completions"
            payload = {"model": self.model_id, "messages": messages, self.token_parameter: max_tokens,
                       "stream": False}
            if self.reasoning_effort is not None:
                payload["reasoning_effort"] = self.reasoning_effort
        if self.send_temperature:
            payload["temperature"] = 0
        metadata = {"transport": self.transport, "request_parameters": {}}
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(180, connect=20), follow_redirects=False) as client:
                for _ in range(3):
                    # Record only parameters actually sent, never input text or credentials.
                    metadata["request_parameters"] = {
                        "transport": self.transport,
                        **{k: v for k, v in payload.items() if k not in ("messages", "input")},
                    }
                    response = await client.post(self.base_url + endpoint, headers=headers, json=payload)
                    if response.status_code != 400:
                        break
                    try:
                        data = response.json()
                        error = data.get("error", {}) if isinstance(data, dict) else {}
                    except ValueError:
                        break
                    if not isinstance(error, dict):
                        break
                    parameter = error.get("param")
                    if parameter == "max_tokens" and "max_tokens" in payload:
                        payload["max_completion_tokens"] = payload.pop("max_tokens")
                        self.token_parameter = "max_completion_tokens"
                    elif parameter == "temperature" and "temperature" in payload:
                        payload.pop("temperature")
                        self.send_temperature = False
                    elif self.transport == "responses" and not payload["stream"] and (
                        parameter == "stream" and error.get("code") == "unsupported_value"
                        or re.fullmatch(r"stream must be (?:set to )?true[.!]?",
                                        str(error.get("message", "")).strip(), re.IGNORECASE)
                    ):
                        payload["stream"] = True
                        self.stream_responses = True
                    else:
                        break
        except httpx.HTTPError:
            raise ProviderError("Provider transport failure; check endpoint and connection",
                                metadata=metadata) from None
        if response.status_code != 200:
            # An upstream error may echo Authorization. Never persist its body.
            metadata["http_status"] = response.status_code
            raise ProviderError(
                f"Provider returned HTTP {response.status_code}; check endpoint, model and reasoning settings",
                metadata=metadata,
            )
        try:
            if self.transport == "responses":
                data = self._response_data(response)
            else:
                data = response.json()
            if not isinstance(data, dict):
                raise ValueError("Expected object")
            usage = data.get("usage") or {}
            if not isinstance(usage, dict):
                raise ValueError("Invalid usage")
            model = data.get("model", self.model_id)
            if not isinstance(model, str):
                raise ValueError("Invalid model")
            metadata.update(usage=usage, model=model)
            if isinstance(data.get("id"), str):
                metadata["response_id"] = data["id"]
            if self.transport == "responses":
                content = self._response_text(data, metadata)
            else:
                if data.get("error"):
                    raise ProviderError("Provider returned a chat-completions error")
                choice = data["choices"][0]
                finish_reason = choice.get("finish_reason")
                if finish_reason in ("length", "content_filter"):
                    metadata.update(status="incomplete", finish_reason=finish_reason)
                    raise ProviderError(f"Provider chat completion incomplete ({finish_reason})")
                message = choice["message"]
                if message.get("refusal"):
                    raise ProviderError("Provider refused the completion")
                content = message["content"]
                metadata["status"] = "completed"
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Missing text completion")
            return {"content": content, **metadata}
        except ProviderError as exc:
            exc.metadata = {**metadata, **exc.metadata}
            raise
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            raise ProviderError(f"Unexpected {self.transport} response schema", metadata=metadata) from None

    @staticmethod
    def _response_data(response: httpx.Response) -> dict:
        if response.headers.get("content-type", "").split(";")[0].strip().lower() != "text/event-stream":
            return response.json()
        terminal = None
        event_name = ""
        lines = []
        # A completed event contains authoritative output and usage. Deltas alone
        # never establish success, even when the stream ends with [DONE].
        for line in response.text.splitlines() + [""]:
            if line.startswith(":"):
                continue
            if line:
                field, separator, value = line.partition(":")
                if value.startswith(" "):
                    value = value[1:]
                if field == "event":
                    event_name = value
                elif field == "data" and separator:
                    lines.append(value)
                continue
            if lines:
                raw = "\n".join(lines)
                if raw == "[DONE]":
                    break
                event = json.loads(raw)
                if not isinstance(event, dict):
                    raise ValueError("Invalid stream event")
                kind = event.get("type", event_name)
                if event_name and event_name != kind:
                    raise ValueError("Mismatched stream event")
                if kind == "error":
                    raise ProviderError("Provider returned a Responses stream error")
                if kind in ("response.completed", "response.incomplete", "response.failed"):
                    if terminal is not None:
                        raise ValueError("Duplicate terminal event")
                    terminal = event["response"]
                    if not isinstance(terminal, dict) or terminal.get("status") != kind.split(".")[1]:
                        raise ValueError("Invalid terminal response")
            event_name, lines = "", []
        if terminal is None:
            raise ProviderError("Provider Responses stream ended without a terminal response")
        return terminal

    @staticmethod
    def _response_text(data: dict, metadata: dict) -> str:
        status = data["status"]
        if status not in ("completed", "incomplete", "failed", "cancelled", "queued", "in_progress"):
            raise ValueError("Unknown response status")
        metadata["status"] = status
        if status == "incomplete":
            details = data.get("incomplete_details") or {}
            reason = details.get("reason") if isinstance(details, dict) else None
            if reason in ("max_output_tokens", "max_messages", "content_filter", "steered"):
                metadata["incomplete_details"] = {"reason": reason}
                raise ProviderError(f"Provider Responses completion incomplete ({reason})")
            raise ProviderError("Provider Responses completion incomplete")
        if data.get("error") or status != "completed":
            raise ProviderError("Provider Responses completion failed or is not complete")
        output = data["output"]
        if not isinstance(output, list):
            raise ValueError("Invalid response output")
        text = []
        for item in output:
            if item.get("type") != "message" or item.get("role") != "assistant":
                continue
            if item.get("status", "completed") != "completed":
                raise ProviderError("Provider Responses output message is not complete")
            for part in item["content"]:
                if part.get("type") == "refusal":
                    raise ProviderError("Provider refused the completion")
                if part.get("type") == "output_text":
                    if not isinstance(part.get("text"), str):
                        raise ValueError("Invalid output text")
                    text.append(part["text"])
        return "".join(text)
