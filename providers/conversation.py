"""Conversation control without Qt/widgets: immutable requests and async execution."""
from dataclasses import dataclass
from enum import Enum
import asyncio
import uuid
import time

from demo_data.engine import DemoEngine, command
from providers.base import Message, CompletionResponse
from providers.router import Modality
from providers.nvidia_provider import ProviderError
from mosi_security.external import ConsentError


def internal_command(text):
    """Slash command or exact bare alias, not a natural-language first word."""
    stripped = text.strip()
    if stripped.startswith("/") or len(stripped.split()) == 1:
        return command(stripped)
    return None


class RequestState(str, Enum):
    IDLE = "IDLE"
    AWAITING_AUTHORIZATION = "AWAITING_AUTHORIZATION"
    AUTHORIZED = "AUTHORIZED"
    CONNECTING = "CONNECTING"
    STREAMING = "STREAMING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    DENIED = "DENIED"
    ERROR = "ERROR"


@dataclass(frozen=True)
class ConversationRequest:
    id: str
    provider_id: str
    provider: str
    model: str
    modality: str
    turns: tuple[tuple[str, str], ...]
    operation: object = None
    action: str = "completion"
    max_tokens: int = 1024
    metrics: str = ""
    benchmark: str = ""


class ConversationController:
    def __init__(self, router, guardian, database=None):
        self.router, self.guardian, self.database = router, guardian, database
        self.engine = DemoEngine()
        self.history = {}
        self.session_id = uuid.uuid4().hex
        self.persist_history = False  # Explicit opt-in: public SQLite is not encrypted.
        self._valid = set()
        self.max_tokens = 1024
        self.profile_instructions = ""
        self.profile_privacy = "standard"
        self.context_policy = "conversation_only"

    def new_session(self):
        self._valid.clear()
        self.history.clear()
        self.engine = DemoEngine()
        self.session_id = uuid.uuid4().hex
        self.guardian.clear_session_allowances()

    def prepare(self, text, metrics="", benchmark=""):
        request_id = uuid.uuid4().hex
        internal = internal_command(text)
        if text.lstrip().startswith("/") and not internal:
            raise ValueError("Comando interno desconocido o administrativo: use MOSI CONTROL CENTER; no se envió a IA")
        if internal or self.router.modality == Modality.DEMO_OFFLINE:
            request = ConversationRequest(request_id, "demo-default", "local" if internal else "demo",
                                          "internal" if internal else "demo-offline",
                                          self.router.modality.value, (("user", text),),
                                          metrics=metrics, benchmark=benchmark)
        else:
            if self.profile_privacy == "local_only":
                raise ValueError("El perfil es local_only; no permite transmisión externa")
            p = self.router.get_active_provider()
            model = p.config.model if p else ""
            p = self.router.resolve(p.config.id if p else None, model)
            if p is None or p.provider_type == "demo":
                raise ValueError(self.router.block_reason or "Seleccione proveedor y modelo real; DEMO sólo opera en OFFLINE")
            history = self.history.get((p.config.id, model), ()) if self.context_policy == "conversation_only" else ()
            turns = tuple((role, content) for role, content in history if role != "system")
            if self.profile_instructions:
                turns = (("system", self.profile_instructions),) + turns
            turns += (("user", text),)
            messages = [Message(role, content) for role, content in turns]
            if hasattr(p, "validate_completion"):
                p.validate_completion(messages, model, self.max_tokens)
            op = p.operation("completion", messages, model, self.router.modality.value, self.max_tokens, True, request_id)
            request = ConversationRequest(request_id, p.config.id, p.provider_type, model,
                                          self.router.modality.value, turns, op, max_tokens=self.max_tokens)
        self._valid.add(request.id)
        return request

    def prepare_discovery(self, provider_id):
        if self.router.modality != Modality.MANUAL:
            raise ValueError("Descubrimiento requiere MANUAL; DEMO OFFLINE no permite conexiones")
        p = self.router.get_provider(provider_id)
        if not p or not p.config.enabled:
            raise ValueError("Proveedor deshabilitado")
        if p.provider_type not in ("nvidia", "opencode", "ollama"):
            raise ValueError("PENDIENTE: transporte no implementado")
        request_id = uuid.uuid4().hex
        op = p.operation("discovery", modality=self.router.modality.value, request_id=request_id)
        request = ConversationRequest(request_id, p.config.id, p.provider_type, p.config.model,
                                      self.router.modality.value, (), op, "discovery")
        self._valid.add(request.id)
        return request

    def cancel(self, request_id):
        self._valid.discard(request_id)

    async def execute(self, request, ticket, emit):
        def event(kind, value=None):
            if request.id in self._valid:
                emit(kind, request.id, value)
        try:
            if request.id not in self._valid:
                return
            if request.operation:
                if self.router.modality.value != request.modality:
                    raise ValueError("Modalidad cambió; autorice una nueva solicitud")
                event("state", RequestState.CONNECTING)
            if request.action == "discovery":
                p = self.router.get_provider(request.provider_id)
                await p.connect(authorization=ticket, modality=request.modality, request_id=request.id)
                event("catalog", p.get_models())
                event("state", RequestState.COMPLETED)
                return
            if not request.operation:
                await asyncio.sleep(0.1)  # Scheduling only; DemoEngine stays an explicit local mode.
                text, meta = self.engine.process(request.turns[-1][1], request.metrics, request.benchmark)
                response = CompletionResponse(text, request.model, request.provider, metadata=meta)
            else:
                messages = [Message(role, content) for role, content in request.turns]
                stream = await self.router.complete(messages, provider_id=request.provider_id, model=request.model,
                                                    authorization=ticket, stream=True, max_tokens=request.max_tokens,
                                                    request_id=request.id)
                content, usage, actual_model, actual_provider, finish = "", None, request.model, request.provider, None
                if isinstance(stream, CompletionResponse):
                    if stream.finish_reason == "error":
                        raise ProviderError("transport", "Proveedor no completó la solicitud")
                    response = stream
                else:
                    last_delta = 0
                    streaming = False
                    try:
                        async for chunk in stream:
                            if request.id not in self._valid:
                                return
                            content += chunk.content
                            usage = chunk.usage if chunk.usage is not None else usage
                            actual_model, actual_provider = chunk.model, chunk.provider
                            finish = chunk.finish_reason or finish
                            if not streaming:
                                event("state", RequestState.STREAMING)
                                streaming = True
                            if time.monotonic() - last_delta >= 0.05:
                                event("delta", content)
                                last_delta = time.monotonic()
                    finally:
                        await stream.aclose()
                    response = CompletionResponse(content, actual_model, actual_provider, usage, finish)
            if request.id not in self._valid:
                return
            if request.operation:
                self.history[(request.provider_id, request.model)] = list(request.turns) + [("assistant", response.content)]
                if self.persist_history and self.database:
                    self.database.save_conversation(self.session_id, request, response)
            response.request_id = request.id
            event("response", response)
            event("state", RequestState.COMPLETED)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            # No raw network/process exceptions; they can embed headers/payload.
            text = str(error) if isinstance(error, (ProviderError, ValueError, ConsentError)) else "Error interno de IA; no se reintentó"
            event("error", text)
            event("state", RequestState.ERROR)
        finally:
            self._valid.discard(request.id)
