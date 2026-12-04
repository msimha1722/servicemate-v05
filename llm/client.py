"""LLM access. Talks to a local Ollama server using only the standard library."""
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


class LLMError(Exception):
    pass


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int


class OllamaClient:
    def __init__(self, model: str, host: str, options: dict, timeout: int = 600):
        self.model = model
        self.host = host.rstrip("/")
        self.options = options
        self.timeout = timeout

    def _request(self, path: str, payload: dict = None) -> dict:
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            self.host + path, data=data, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            raise LLMError(f"Ollama request {path} failed: {error}") from error

    def chat(self, messages: list, **overrides) -> LLMResponse:
        options = {**self.options, **overrides}
        started = time.perf_counter()
        body = self._request(
            "/api/chat",
            {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "format": "json",
                "options": options,
            },
        )
        return LLMResponse(
            text=body.get("message", {}).get("content", ""),
            prompt_tokens=body.get("prompt_eval_count", 0),
            completion_tokens=body.get("eval_count", 0),
            latency_ms=int((time.perf_counter() - started) * 1000),
        )

    def metadata(self) -> dict:
        """Details needed to reproduce a run: server version, model digest, quantization."""
        info = {"model": self.model, "options": self.options, "framework": "ollama"}
        try:
            info["ollama_version"] = self._request("/api/version").get("version")
            for entry in self._request("/api/tags").get("models", []):
                if entry.get("name") == self.model:
                    info["digest"] = entry.get("digest")
                    info["details"] = entry.get("details")
        except LLMError as error:
            info["metadata_error"] = str(error)
        return info


class ScriptedClient:
    """Stand-in model for tests: returns prepared replies in order."""

    model = "scripted"

    def __init__(self, replies: list):
        self.replies = list(replies)
        self.calls = []

    def chat(self, messages: list, **overrides) -> LLMResponse:
        self.calls.append(messages)
        if not self.replies:
            raise LLMError("scripted client has no replies left")
        reply = self.replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return LLMResponse(text, prompt_tokens=0, completion_tokens=0, latency_ms=0)

    def metadata(self) -> dict:
        return {"model": self.model}
