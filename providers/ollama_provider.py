"""Ollama transport: request-scoped sessions, consent even for loopback TCP."""
import json
from dataclasses import replace
import aiohttp
from providers.base import AIProvider, ProviderStatus, CompletionResponse
from providers.nvidia_provider import ProviderError
from mosi_security.external import require_consent


class OllamaProvider(AIProvider):
    provider_type = "ollama"
    display_name = "Ollama (Local)"

    def __init__(self, config, session_factory=None):
        super().__init__(config)
        self.config.base_url = config.base_url or "http://localhost:11434"
        self.config.is_free = True
        self.config.is_local = True
        self.config.requires_auth = False
        self._models_cache = []
        self._session_factory = session_factory or aiohttp.ClientSession

    @property
    def supported_models(self):
        return [m["name"] for m in self._models_cache]

    def operation(self, action, messages=(), model=None, modality="manual", max_tokens=1024, stream=True, request_id=""):
        op = super().operation(action, messages, model, modality, max_tokens, stream, request_id)
        payload = ""
        if action == "completion":
            payload = json.dumps({"model": model or self.config.model,
                                  "messages": [{"role": m.role, "content": m.content} for m in messages],
                                  "stream": stream, "options": {"num_predict": max_tokens}},
                                 sort_keys=True, ensure_ascii=False)
        return replace(op, destination=self.config.base_url.rstrip("/") +
                       ("/api/chat" if action == "completion" else "/api/tags"), payload=payload)

    def _endpoint(self):
        if self.config.base_url.rstrip("/") not in ("http://localhost:11434", "http://127.0.0.1:11434"):
            raise ProviderError("endpoint", "Sólo Ollama loopback oficial permitido; no se descargan modelos")

    async def connect(self, authorization=None, modality="manual", request_id="", **kwargs):
        self._endpoint()
        op = self.operation("discovery", modality=modality, request_id=request_id)
        require_consent(authorization, op)
        async with self._session_factory(timeout=aiohttp.ClientTimeout(total=5), trust_env=False) as session:
            async with session.get(op.destination, allow_redirects=False) as resp:
                if resp.status != 200:
                    raise ProviderError("http_error", f"Ollama HTTP {resp.status}")
                data = await resp.json()
                self._models_cache = data.get("models", [])
                self.set_status(ProviderStatus.CONNECTED)
                return True

    async def disconnect(self):
        self.set_status(ProviderStatus.DISCONNECTED)

    async def complete(self, messages, model=None, max_tokens=1024, stream=False,
                       authorization=None, modality="manual", request_id="", **kwargs):
        self._endpoint()
        model = model or self.config.model
        if model not in self.supported_models:
            raise ProviderError("model", "Modelo local no disponible; no se descargará")
        if not 1 <= max_tokens <= 4096 or sum(len(m.content.encode()) for m in messages) > 256000:
            raise ProviderError("limit", "Límite local excedido; prompt no recortado")
        op = self.operation("completion", messages, model, modality, max_tokens, stream, request_id)

        async def events():
            require_consent(authorization, op)
            # Crucial: HTTP resources belong to the generator, not its caller.
            async with self._session_factory(timeout=aiohttp.ClientTimeout(total=120), trust_env=False) as session:
                async with session.post(op.destination, json=json.loads(op.payload), allow_redirects=False) as resp:
                    if resp.status != 200:
                        raise ProviderError("http_error", f"Ollama HTTP {resp.status}")
                    while True:
                        raw = await resp.content.readline() if stream else await resp.read()
                        if not raw:
                            raise ProviderError("disconnected", "Ollama interrumpió la respuesta")
                        data = json.loads(raw)
                        usage = None
                        if data.get("done") and "prompt_eval_count" in data and "eval_count" in data:
                            usage = {"prompt_tokens": data["prompt_eval_count"],
                                     "completion_tokens": data["eval_count"],
                                     "total_tokens": data["prompt_eval_count"] + data["eval_count"]}
                        yield CompletionResponse(data.get("message", {}).get("content", ""), model,
                                                 "ollama", usage, "stop" if data.get("done") else None)
                        if data.get("done") or not stream:
                            return
        if stream:
            return events()
        iterator = events()
        try:
            return await anext(iterator)
        finally:
            await iterator.aclose()

    async def test_connection(self, **kwargs):
        return await self.connect(**kwargs), "Catálogo local recibido"

    def get_models(self):
        return [{"id": m["name"], "name": m["name"], "cost_status": "unknown"}
                for m in self._models_cache]

    async def refresh_models(self, **kwargs):
        await self.connect(**kwargs)
        return self.get_models()
