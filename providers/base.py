"""Base classes for AI providers - MOSI PUBLIC 3.2."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, fields
from collections.abc import Mapping
from datetime import datetime
from enum import Enum
from typing import Any, AsyncIterator, Optional
import uuid


class ProviderStatus(Enum):
    """Estado de conexión del proveedor."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"
    UNAUTHORIZED = "unauthorized"
    NOT_CONFIGURED = "not_configured"


@dataclass
class ProviderConfig:
    """Configuración de un proveedor."""
    id: str
    name: str
    provider_type: str  # "opencode", "nvidia", "openai", "anthropic", "ollama", "demo"
    enabled: bool = True
    api_key: str = field(default="", repr=False)  # Legacy field; never used by transports
    base_url: str = ""
    model: str = ""
    extra_params: dict = field(default_factory=dict)
    # Metadatos
    is_free: bool = False
    is_local: bool = False
    requires_auth: bool = True
    known_limits: dict = field(default_factory=dict)  # rpm, tpm, context_window

    @classmethod
    def from_value(cls, value):
        """Migra configuraciones antiguas al contrato completo en la frontera.

        Los campos opcionales ausentes quedan vacíos; no se infieren modelos,
        credenciales ni conexiones. Los identificadores obligatorios se validan.
        """
        if isinstance(value, cls):
            config = value
        else:
            names = {f.name for f in fields(cls)}
            if isinstance(value, Mapping):
                data = {k: v for k, v in value.items() if k in names}
            else:
                data = {k: getattr(value, k) for k in names if hasattr(value, k)}
            config = cls(**data)
        for name in ("id", "name", "provider_type"):
            if not isinstance(getattr(config, name), str) or not getattr(config, name).strip():
                raise ValueError(f"ProviderConfig.{name} debe ser texto no vacío")
        for name in ("model", "base_url", "api_key"):
            if not isinstance(getattr(config, name), str):
                raise TypeError(f"ProviderConfig.{name} debe ser texto")
        for name in ("enabled", "is_free", "is_local", "requires_auth"):
            if not isinstance(getattr(config, name), bool):
                raise TypeError(f"ProviderConfig.{name} debe ser booleano")
        for name in ("extra_params", "known_limits"):
            if not isinstance(getattr(config, name), dict):
                raise TypeError(f"ProviderConfig.{name} debe ser un diccionario")
        return config


@dataclass
class Message:
    """Mensaje en conversación."""
    role: str  # "system", "user", "assistant", "tool"
    content: str
    name: str | None = None
    tool_calls: list[dict] | None = None
    tool_call_id: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class CompletionResponse:
    """Respuesta de completación."""
    content: str
    model: str
    provider: str
    usage: dict | None = None  # {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}
    finish_reason: str | None = None
    metadata: dict = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "content": self.content,
            "model": self.model,
            "provider": self.provider,
            "usage": self.usage,
            "finish_reason": self.finish_reason,
            "metadata": self.metadata,
            "request_id": self.request_id,
            "timestamp": self.timestamp.isoformat(),
        }


class AIProvider(ABC):
    """Clase base abstracta para proveedores de IA."""

    def __init__(self, config: ProviderConfig):
        config = ProviderConfig.from_value(config)
        self.config = config
        self.config.api_key = ""  # Credentials must be fetched just in time from Vault.
        self.status = ProviderStatus.NOT_CONFIGURED if not config.enabled else ProviderStatus.DISCONNECTED
        self._last_error: str | None = None
        self._catalog_retrieved = False
        self._inference_validated = False

    @property
    @abstractmethod
    def provider_type(self) -> str:
        """Identificador único del tipo de proveedor."""
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Nombre para mostrar en UI."""
        pass

    @property
    @abstractmethod
    def supported_models(self) -> list[str]:
        """Lista de modelos conocidos para este proveedor."""
        pass

    @abstractmethod
    async def connect(self) -> bool:
        """Establece conexión y valida credenciales."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Cierra conexión y limpia recursos."""
        pass

    @abstractmethod
    async def complete(
        self,
        messages: list[Message],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        stream: bool = False,
        **kwargs
    ) -> CompletionResponse | AsyncIterator[CompletionResponse]:
        """Genera completación."""
        pass

    @abstractmethod
    async def test_connection(self) -> tuple[bool, str]:
        """Prueba la conexión sin consumir tokens. Returns (success, message)."""
        pass

    @abstractmethod
    def get_models(self) -> list[dict]:
        """Retorna modelos disponibles con metadatos."""
        pass

    def set_status(self, status: ProviderStatus, error: str | None = None):
        self.status = status
        self._last_error = error

    def get_status(self) -> dict:
        return {
            "provider": self.provider_type,
            "name": self.display_name,
            "status": self.status.value,
            "model": self.config.model,
            "error": self._last_error,
            "is_free": self.config.is_free,
            "is_local": self.config.is_local,
            "known_limits": self.config.known_limits,
            "configured": self.config.enabled,
            "catalog_retrieved": self._catalog_retrieved,
            "inference_validated": self._inference_validated,
            "transport": ("IMPLEMENTADO — VALIDACIÓN PENDIENTE" if self.provider_type in ("nvidia", "ollama") else
                          "BLOQUEADO" if self.provider_type == "opencode" else
                          "OPERATIVO OFFLINE" if self.provider_type == "demo" else "NO IMPLEMENTADO"),
        }

    def update_config(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)

    def operation(self, action, messages=(), model=None, modality="manual", max_tokens=1024, stream=True, request_id=""):
        """Exact immutable wire request, independently rebuilt at the I/O boundary."""
        import json
        from mosi_security.external import ExternalOperation
        payload = ""
        if action == "completion":
            payload = json.dumps({
                "model": model or self.config.model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
                "max_tokens": max_tokens, "stream": stream,
            }, sort_keys=True, ensure_ascii=False)
        return ExternalOperation(
            self.config.id, self.provider_type, model or self.config.model,
            self.config.base_url.rstrip("/") + ("/chat/completions" if action == "completion" else "/models"),
            action, payload, modality, "unknown" if action == "completion" else "no_inference",
            max_tokens if action == "completion" else 0,
            request_id=request_id,
        )

    def __repr__(self):
        return f"<{self.__class__.__name__} {self.provider_type} status={self.status.value}>"
