"""Registry for AI providers - MOSI PUBLIC 3.2."""

from __future__ import annotations

from typing import Optional
from providers.base import AIProvider, ProviderConfig, ProviderStatus


class ProviderRegistry:
    """Registro central de proveedores de IA."""

    def __init__(self):
        self._providers: dict[str, AIProvider] = {}
        self._provider_classes: dict[str, type] = {}

    def register_provider_class(self, provider_type: str, provider_class: type):
        """Registra una clase de proveedor."""
        self._provider_classes[provider_type] = provider_class

    def create_provider(self, config: ProviderConfig) -> AIProvider:
        """Crea una instancia de proveedor."""
        config = ProviderConfig.from_value(config)
        provider_class = self._provider_classes.get(config.provider_type)
        if not provider_class:
            raise ValueError(f"Tipo de proveedor desconocido: {config.provider_type}")
        provider = provider_class(config)
        self._providers[config.id] = provider
        return provider

    def get_provider(self, provider_id: str) -> Optional[AIProvider]:
        return self._providers.get(provider_id)

    def get_all_providers(self) -> list[AIProvider]:
        return list(self._providers.values())

    def get_enabled_providers(self) -> list[AIProvider]:
        return [p for p in self._providers.values() if p.config.enabled]

    def remove_provider(self, provider_id: str) -> bool:
        if provider_id in self._providers:
            del self._providers[provider_id]
            return True
        return False

    def get_provider_by_type(self, provider_type: str) -> list[AIProvider]:
        return [p for p in self._providers.values() if p.provider_type == provider_type]

    def get_status_summary(self) -> dict:
        return {
            "total": len(self._providers),
            "connected": len([p for p in self._providers.values() if p.status == ProviderStatus.CONNECTED]),
            "disconnected": len([p for p in self._providers.values() if p.status == ProviderStatus.DISCONNECTED]),
            "error": len([p for p in self._providers.values() if p.status == ProviderStatus.ERROR]),
            "by_type": {
                t: len([p for p in self._providers.values() if p.provider_type == t])
                for t in self._provider_classes.keys()
            },
        }


_registry = ProviderRegistry()


def get_registry() -> ProviderRegistry:
    return _registry
