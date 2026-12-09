"""Demo provider - simulated AI for offline testing - MOSI PUBLIC 3.2."""

from __future__ import annotations

import asyncio
import random
from providers.base import AIProvider, ProviderConfig, ProviderStatus, Message, CompletionResponse
from demo_data.engine import process_message


class DemoProvider(AIProvider):
    """Proveedor simulado para modo DEMO OFFLINE."""

    @property
    def provider_type(self) -> str:
        return "demo"

    @property
    def display_name(self) -> str:
        return "DEMO OFFLINE"

    @property
    def supported_models(self) -> list[str]:
        return ["demo-offline", "demo-scenario"]

    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.config.is_free = True
        self.config.is_local = True
        self.config.requires_auth = False
        self.config.known_limits = {"context_window": 8000, "note": "Simulated offline demo"}

    async def connect(self) -> bool:
        await asyncio.sleep(0.1)  # Simular latencia
        self.set_status(ProviderStatus.CONNECTED)
        return True

    async def disconnect(self) -> None:
        self.set_status(ProviderStatus.DISCONNECTED)

    async def complete(
        self,
        messages: list[Message],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        stream: bool = False,
        **kwargs
    ) -> CompletionResponse | AsyncIterator[CompletionResponse]:
        # Usar el último mensaje del usuario
        user_msg = ""
        for msg in reversed(messages):
            if msg.role == "user":
                user_msg = msg.content
                break

        # Simular delay de procesamiento
        await asyncio.sleep(random.uniform(0.3, 0.8))

        # Usar motor demo existente
        metrics_text = "Métricas no muestreadas por este adaptador; consulte telemetría local."
        benchmark = "Benchmark no medido por este adaptador."
        response_text, _ = process_message(user_msg, metrics_text, benchmark)

        if stream:
            async def stream_response():
                words = response_text.split()
                for i, word in enumerate(words):
                    yield CompletionResponse(
                        content=word + " ",
                        model=model or "demo-offline",
                        provider=self.provider_type,
                        metadata={"stream": True, "chunk": i}
                    )
                    await asyncio.sleep(0.02)
            return stream_response()

        return CompletionResponse(
            content=response_text,
            model=model or "demo-offline",
            provider=self.provider_type,
            usage={"prompt_tokens": len(user_msg) // 4, "completion_tokens": len(response_text) // 4, "total_tokens": (len(user_msg) + len(response_text)) // 4},
            finish_reason="stop",
            metadata={"demo": True, "temperature": temperature}
        )

    async def test_connection(self) -> tuple[bool, str]:
        await asyncio.sleep(0.05)
        return True, "Demo provider always available (offline simulation)"

    def get_models(self) -> list[dict]:
        return [
            {"id": "demo-offline", "name": "Demo Offline", "description": "Motor demostrativo local con escenarios guiados"},
            {"id": "demo-scenario", "name": "Demo Scenarios", "description": "Escenarios interactivos: programación, logs, diagnóstico, etc."},
        ]
