"""Hosted NVIDIA NIM: official OpenAI-compatible HTTP/SSE, no SDK required."""
from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import replace
import aiohttp
from providers.base import AIProvider, ProviderStatus, CompletionResponse
from mosi_security.external import require_consent
from mosi_security.vault import get_api_key, VaultError


class ProviderError(RuntimeError):
    """Safe public error: never include server bodies, headers or exception text."""
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class NVIDIAProvider(AIProvider):
    BASE = "https://integrate.api.nvidia.com/v1"
    provider_type = "nvidia"
    display_name = "NVIDIA NIM"
    MAX_INPUT_BYTES = 256_000
    MAX_OUTPUT_TOKENS = 4096  # Application ceiling, not an invented model limit.

    def __init__(self, config, session_factory=None, key_getter=None):
        super().__init__(config)
        self.config.api_key = ""
        self.config.base_url = config.base_url or self.BASE
        self.config.is_free = self.config.is_local = False
        self.config.known_limits = {"input_bytes_app": self.MAX_INPUT_BYTES,
                                    "output_tokens_app": self.MAX_OUTPUT_TOKENS,
                                    "note": "Cuota y contexto dependen del modelo/cuenta; no gratuitos confirmados"}
        self._models = []
        self.account_ref = uuid.uuid4().hex  # Fresh per application/provider instance.
        self.cost_evidence = None
        self.invalidate_cost = None
        self.before_request = None
        self._session_factory = session_factory or aiohttp.ClientSession
        self._key_getter = key_getter or get_api_key

    @property
    def supported_models(self):
        return [m["id"] for m in self._models]

    def _validate_endpoint(self):
        if self.config.base_url.rstrip("/") != self.BASE:
            raise ProviderError("endpoint", "Sólo endpoint oficial NVIDIA permitido en esta fase")

    def _headers(self):
        try:
            key = self._key_getter("nvidia")
        except VaultError:
            self.set_status(ProviderStatus.NOT_CONFIGURED, "Vault bloqueado")
            raise ProviderError("vault_locked", "Desbloquee Secure Vault") from None
        if not key:
            self.set_status(ProviderStatus.NOT_CONFIGURED, "Falta credencial propia")
            raise ProviderError("missing_key", "Añada su API Key NVIDIA en Secure Vault")
        return {"Authorization": "Bearer " + key, "Accept": "application/json"}

    def _http_error(self, status):
        if status == 200:
            return
        messages = {
            401: ("unauthorized", "HTTP 401: credencial inválida o expirada"),
            403: ("forbidden", "HTTP 403: acceso al modelo denegado"),
            429: ("rate_limited", "HTTP 429: cuota o límite agotado; no se reintentó ni compraron créditos"),
        }
        code, text = messages.get(status, ("server_error" if status >= 500 else "http_error",
                                           f"HTTP {status}: operación NVIDIA fallida"))
        state = (ProviderStatus.UNAUTHORIZED if status in (401, 403) else
                 ProviderStatus.RATE_LIMITED if status == 429 else ProviderStatus.ERROR)
        self.set_status(state, text)
        if status == 429 and self.invalidate_cost:
            self.invalidate_cost(self)
        raise ProviderError(code, text)

    def operation(self, action, messages=(), model=None, modality="manual", max_tokens=1024, stream=True, request_id=""):
        op = super().operation(action, messages, model, modality, max_tokens, stream, request_id)
        proof = self.cost_evidence(self, model or self.config.model) if self.cost_evidence and action == "completion" else None
        context = ("account-session-ref:" + self.account_ref,)
        if proof:
            context += (f"free-evidence:{proof['id']}:{proof['expires_at']}",)
        return replace(op, cost="free" if proof else op.cost, context=context)

    @staticmethod
    def _usage(value):
        if not isinstance(value, dict):
            return None
        return {k: value[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                if type(value.get(k)) is int and value[k] >= 0} or None

    async def connect(self, authorization=None, modality="manual", request_id="", **kwargs):
        self._validate_endpoint()
        op = self.operation("discovery", modality=modality, request_id=request_id)
        require_consent(authorization, op)  # Before key access, DNS or sockets.
        if self.before_request:
            self.before_request(self, self.config.model)
        headers = self._headers()
        authorization.check_active(self.operation("discovery", modality=modality, request_id=request_id))
        self.set_status(ProviderStatus.CONNECTING)
        try:
            async with self._session_factory(timeout=aiohttp.ClientTimeout(total=15),
                                             trust_env=False) as session:
                async with session.get(op.destination, headers=headers, allow_redirects=False) as resp:
                    self._http_error(resp.status)
                    raw = await resp.content.read(2_000_001)
                    if len(raw) > 2_000_000:
                        raise ProviderError("protocol", "Catálogo NVIDIA excede el límite local")
                    data = json.loads(raw)
                    models = data.get("data")
                    if not isinstance(models, list):
                        raise ProviderError("protocol", "Catálogo NVIDIA inválido")
                    self._models = [{"id": m["id"], "name": m["id"], "cost_status": "unknown",
                                     "description": "Catálogo NVIDIA; costo/cuota no confirmados"}
                                    for m in models if isinstance(m, dict)
                                    and isinstance(m.get("id"), str) and m["id"]]
                    self._catalog_retrieved = True
                    self.set_status(ProviderStatus.CONNECTED)
                    return True
        except asyncio.CancelledError:
            self.set_status(ProviderStatus.DISCONNECTED)
            raise
        except ProviderError:
            raise
        except asyncio.TimeoutError:
            self.set_status(ProviderStatus.ERROR, "Timeout NVIDIA")
            raise ProviderError("timeout", "Timeout al descubrir modelos NVIDIA") from None
        except Exception:
            self.set_status(ProviderStatus.ERROR, "No se pudo consultar catálogo NVIDIA")
            raise ProviderError("connection", "Conexión o catálogo NVIDIA inválido") from None

    async def disconnect(self):
        # Each request owns and closes its own session, also on cancellation.
        self.set_status(ProviderStatus.DISCONNECTED)

    async def test_connection(self, **kwargs):
        await self.connect(**kwargs)
        return True, "Catálogo recibido; inferencia aún no validada"

    def get_models(self):
        rows = []
        for model in self._models:
            proof = self.cost_evidence(self, model["id"]) if self.cost_evidence else None
            rows.append(dict(model, cost_status="free_confirmed" if proof else "unknown",
                             transport_capabilities=["text"],
                             free_evidence={"id": proof["id"], "expires_at": proof["expires_at"],
                                            "source": proof["source"], "quota": json.loads(proof["quota"])}
                             if proof else None))
        return rows

    def validate_completion(self, messages, model, max_tokens):
        self._validate_endpoint()
        if model not in self.supported_models:
            raise ProviderError("model", "Seleccione un modelo del catálogo NVIDIA autorizado")
        if type(max_tokens) is not int or not 1 <= max_tokens <= self.MAX_OUTPUT_TOKENS:
            raise ProviderError("limit", "Límite de salida local: 1–4096 tokens")
        if any(m.role not in ("system", "user", "assistant") or not isinstance(m.content, str)
               for m in messages):
            raise ProviderError("message", "Sólo chat textual; herramientas no autorizadas")
        if sum(len(m.content.encode()) for m in messages) > self.MAX_INPUT_BYTES:
            raise ProviderError("limit", "Entrada supera 256000 bytes; no se envió ni recortó")

    async def complete(self, messages, model=None, max_tokens=1024, stream=False,
                       authorization=None, modality="manual", request_id="", **kwargs):
        model = model or self.config.model
        self.validate_completion(messages, model, max_tokens)
        if modality == "free_only" and (not self.cost_evidence or not self.cost_evidence(self, model)):
            raise ProviderError("cost_unknown", "FREE ONLY: evidencia ausente/expirada; no se enviaron datos")
        op = self.operation("completion", messages, model, modality, max_tokens, stream, request_id)

        async def events():
            op = self.operation("completion", messages, model, modality, max_tokens, stream, request_id)
            require_consent(authorization, op)
            if self.before_request:
                self.before_request(self, model)
            headers = self._headers()
            authorization.check_active(self.operation("completion", messages, model, modality, max_tokens, stream, request_id))
            headers["Accept"] = "text/event-stream" if stream else "application/json"
            try:
                async with self._session_factory(timeout=aiohttp.ClientTimeout(total=120, sock_read=30),
                                                 trust_env=False) as session:
                    async with session.post(op.destination, json=json.loads(op.payload), headers=headers,
                                            allow_redirects=False) as resp:
                        self._http_error(resp.status)
                        self.set_status(ProviderStatus.CONNECTED)
                        if not stream:
                            raw = await resp.content.read(8_000_001)
                            if len(raw) > 8_000_000:
                                raise ProviderError("limit", "Respuesta excede límite local")
                            data = json.loads(raw)
                            choice = data["choices"][0]
                            self._inference_validated = True
                            yield CompletionResponse(choice["message"].get("content") or "", data.get("model", model),
                                                     self.provider_type, self._usage(data.get("usage")), choice.get("finish_reason"))
                            return
                        # aiohttp readline handles split TCP/UTF-8 chunks. SSE data
                        # lines are dispatched at blank boundaries, not TCP boundaries.
                        lines, total, finished = [], 0, False
                        reported_model = model
                        while True:
                            raw = await resp.content.readline()
                            if not raw:
                                break
                            total += len(raw)
                            if total > 8_000_000 or len(raw) > 256_000:
                                raise ProviderError("limit", "Stream excede límite local")
                            line = raw.decode("utf-8").rstrip("\r\n")
                            if line.startswith("data:"):
                                lines.append(line[5:].lstrip(" "))
                            elif line == "" and lines:
                                event = "\n".join(lines)
                                lines.clear()
                                if event == "[DONE]":
                                    finished = True
                                    self._inference_validated = True
                                    break
                                data = json.loads(event)
                                if "error" in data:
                                    raise ProviderError("server_error", "NVIDIA informó error durante streaming")
                                choices = data.get("choices", [])
                                choice = choices[0] if choices else {}
                                reported_model = data.get("model") or reported_model
                                yield CompletionResponse(
                                    choice.get("delta", {}).get("content") or "",
                                    reported_model, self.provider_type,
                                    self._usage(data.get("usage")), choice.get("finish_reason"),
                                    metadata={"stream": True})
                        if not finished:
                            raise ProviderError("disconnected", "Stream interrumpido; respuesta incompleta")
            except asyncio.CancelledError:
                self.set_status(ProviderStatus.DISCONNECTED)
                raise
            except ProviderError:
                raise
            except asyncio.TimeoutError:
                self.set_status(ProviderStatus.ERROR, "Timeout NVIDIA")
                raise ProviderError("timeout", "Timeout NVIDIA; sin reintento automático") from None
            except Exception:
                self.set_status(ProviderStatus.ERROR, "Error de transporte NVIDIA")
                raise ProviderError("connection", "Conexión o respuesta NVIDIA inválida") from None

        if stream:
            return events()
        iterator = events()
        try:
            return await anext(iterator)
        finally:
            await iterator.aclose()
