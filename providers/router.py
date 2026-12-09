"""Central routing: offline by default, no I/O during provider selection."""
from enum import Enum
from providers.base import ProviderConfig, ProviderStatus, CompletionResponse
from providers.registry import get_registry


class Modality(Enum):
    DEMO_OFFLINE = "demo_offline"
    FREE_ONLY = "free_only"
    MANUAL = "manual"
    AUTO = "auto"
    COUNCIL = "council"


class AIRouter:
    def __init__(self, registry=None):
        self.registry = registry if registry is not None else get_registry()
        self.modality = Modality.DEMO_OFFLINE
        self._active_provider_id = None
        self.provider_added = None
        self.block_reason = ""
        self._register_default_providers()
        if not self.get_provider("demo-default"):
            p = self.add_provider(ProviderConfig("demo-default", "Demo Offline", "demo",
                                                model="demo-offline", is_free=True, is_local=True,
                                                requires_auth=False))
            p.set_status(ProviderStatus.CONNECTED)

    def _register_default_providers(self):
        from providers.demo_provider import DemoProvider
        from providers.nvidia_provider import NVIDIAProvider
        from providers.opencode_provider import OpenCodeProvider
        from providers.openai_provider import OpenAIProvider
        from providers.anthropic_provider import AnthropicProvider
        from providers.ollama_provider import OllamaProvider
        for kind, cls in (("demo", DemoProvider), ("nvidia", NVIDIAProvider), ("opencode", OpenCodeProvider),
                          ("openai", OpenAIProvider), ("anthropic", AnthropicProvider), ("ollama", OllamaProvider)):
            self.registry.register_provider_class(kind, cls)

    def set_modality(self, modality):
        self.modality = Modality(modality)

    def get_modality(self):
        return self.modality

    def add_provider(self, config):
        provider = self.registry.create_provider(config)
        if self.provider_added:
            self.provider_added(provider)
        return provider

    def remove_provider(self, provider_id):
        if self._active_provider_id == provider_id:
            self._active_provider_id = None
        return self.registry.remove_provider(provider_id)

    def get_provider(self, provider_id):
        return self.registry.get_provider(provider_id)

    def get_active_provider(self):
        return self.get_provider(self._active_provider_id or "demo-default")

    def set_active_provider(self, provider_id):
        p = self.get_provider(provider_id)
        if p and p.config.enabled:
            self._active_provider_id = provider_id
            return True
        return False

    def list_providers(self):
        return [p.get_status() for p in self.registry.get_all_providers()]

    def get_available_models(self):
        return [dict(m, provider=p.provider_type, provider_id=p.config.id, provider_name=p.display_name)
                for p in self.registry.get_all_providers() if p.status == ProviderStatus.CONNECTED
                for m in p.get_models()]

    def resolve(self, provider_id=None, model=None):
        if self.modality == Modality.DEMO_OFFLINE:
            return self.get_provider("demo-default")
        if self.modality in (Modality.AUTO, Modality.COUNCIL):
            self.block_reason = "AUTO/COUNCIL bloqueados: selección y límites no validados"
            return None
        p = self.get_provider(provider_id) if provider_id else self.get_active_provider()
        if not p or not p.config.enabled or p.status != ProviderStatus.CONNECTED:
            self.block_reason = "Proveedor no disponible/conectado; configure y recupere catálogo en MANUAL bajo Guardian"
            return None
        if self.modality == Modality.FREE_ONLY:
            # Provider booleans/is_local do not prove model price, quota or availability.
            selected = model or p.config.model
            checker = getattr(p, "cost_evidence", None)
            if p.provider_type != "demo" and (not checker or not checker(p, selected)):
                self.block_reason = "FREE ONLY denegado: falta evidencia vigente para este endpoint, modelo y cuenta/sesión"
                return None
        return p

    async def _select_provider(self):
        return self.resolve()

    async def complete(self, messages, provider_id=None, model=None, authorization=None, **kwargs):
        if self.modality != Modality.DEMO_OFFLINE and authorization is None:
            # Preserve old safe API contract, never silently downgrade to demo.
            return CompletionResponse("", "", "", finish_reason="error",
                                      metadata={"error": "external_providers_disabled"})
        p = self.resolve(provider_id, model)
        if p is None:
            raise ValueError("Modalidad bloqueada, modelo sin gratuidad confirmada o proveedor no disponible")
        if p.provider_type == "demo":
            return await p.complete(messages, model="demo-offline")
        return await p.complete(messages, model=model, authorization=authorization,
                                modality=self.modality.value, **kwargs)

    async def test_all_connections(self):
        # Bulk discovery is not an authorization.
        return {p.config.id: (False, "Autorice cada descubrimiento desde MODELOS IA")
                for p in self.registry.get_enabled_providers()}

    def get_status_summary(self):
        return self.registry.get_status_summary()


# Compatibility entry only. The app constructs one explicit registry/router pair.
# No import-time router with a second mutable application state.
router = None
