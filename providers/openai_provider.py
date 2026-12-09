"""OpenAI provider - MOSI PUBLIC 3.2."""

from __future__ import annotations

import asyncio
from providers.base import AIProvider, ProviderConfig, ProviderStatus, Message, CompletionResponse


class OpenAIProvider(AIProvider):
    """Proveedor OpenAI - integración pendiente."""

    @property
    def provider_type(self) -> str:
        return "openai"

    @property
    def display_name(self) -> str:
        return "OpenAI"

    @property
    def supported_models(self) -> list[str]:
        return []

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.config.is_free = False
        self.config.is_local = False
        self.config.requires_auth = True
        self.config.known_limits = {"note": "PENDIENTE: transporte/catálogo OpenAI no implementados"}

    async def connect(self) -> bool:
        self.set_status(ProviderStatus.NOT_CONFIGURED, "PENDIENTE: transporte OpenAI no implementado")
        return False

    async def disconnect(self) -> None:
        self.set_status(ProviderStatus.DISCONNECTED)

    async def complete(self, messages: list[Message], **kwargs) -> CompletionResponse:
        return CompletionResponse(
            content="[NOT IMPLEMENTED] OpenAI provider integration pending. Requires official OpenAI Python SDK.",
            model="openai",
            provider=self.provider_type,
            finish_reason="error",
            metadata={"error": "not_implemented"}
        )

    async def test_connection(self) -> tuple[bool, str]:
        if not self.config.api_key:
            return False, "API key not configured"
        return False, "OpenAI provider not yet implemented"

    def get_models(self) -> list[dict]:
        return []  # No catalogue confirmed in this phase.
