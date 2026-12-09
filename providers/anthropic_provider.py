"""Anthropic Claude provider - MOSI PUBLIC 3.2."""

from __future__ import annotations

import asyncio
from providers.base import AIProvider, ProviderConfig, ProviderStatus, Message, CompletionResponse


class AnthropicProvider(AIProvider):
    """Proveedor Anthropic Claude - integración pendiente."""

    @property
    def provider_type(self) -> str:
        return "anthropic"

    @property
    def display_name(self) -> str:
        return "Anthropic Claude"

    @property
    def supported_models(self) -> list[str]:
        return []

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.config.is_free = False
        self.config.is_local = False
        self.config.requires_auth = True
        self.config.known_limits = {"note": "PENDIENTE: transporte/catálogo Anthropic no implementados"}

    async def connect(self) -> bool:
        self.set_status(ProviderStatus.NOT_CONFIGURED, "PENDIENTE: transporte Anthropic no implementado")
        return False

    async def disconnect(self) -> None:
        self.set_status(ProviderStatus.DISCONNECTED)

    async def complete(self, messages: list[Message], **kwargs) -> CompletionResponse:
        return CompletionResponse(
            content="[NOT IMPLEMENTED] Anthropic provider integration pending. Requires official Anthropic Python SDK.",
            model="anthropic",
            provider=self.provider_type,
            finish_reason="error",
            metadata={"error": "not_implemented"}
        )

    async def test_connection(self) -> tuple[bool, str]:
        if not self.config.api_key:
            return False, "API key not configured"
        return False, "Anthropic provider not yet implemented"

    def get_models(self) -> list[dict]:
        return []
