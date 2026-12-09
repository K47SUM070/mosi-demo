"""Guardian Public MOSI 3.2 — Sistema de autorización público independiente."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional

from mosi_data.database import db
from mosi_security.vault import vault
from mosi_security.external import BoundConsent


class AuthorizationScope(Enum):
    """Alcance de la autorización."""
    SINGLE_ACTION = "single_action"       # Una sola acción específica
    SESSION = "session"                   # Toda la sesión actual
    PROVIDER = "provider"                 # Todas las acciones de un proveedor
    DOMAIN = "domain"                     # Dominio específico (ej: "file_ops", "net_ops")


class AuthorizationDecision(Enum):
    """Decisión de autorización."""
    ALLOW = "allow"
    DENY = "deny"
    ALLOW_ONCE = "allow_once"             # Permitir solo esta vez
    ALLOW_SESSION = "allow_session"       # Permitir por esta sesión
    ALLOW_PROVIDER = "allow_provider"     # Permitir para este proveedor


class ActionRisk(Enum):
    """Nivel de riesgo de la acción."""
    LOW = "low"           # Lectura local, sin efectos externos
    MEDIUM = "medium"     # Envío de datos a proveedor IA
    HIGH = "high"         # Operaciones con costo, escritura externa
    CRITICAL = "critical" # Operaciones destructivas, admin


@dataclass
class AuthorizationRequest:
    """Solicitud de autorización."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: datetime = field(default_factory=datetime.now)
    action: str = ""                    # Identificador de la acción (ej: "ai_completion", "file_write")
    provider: str = ""                  # Proveedor involucrado (ej: "openai", "nvidia")
    risk: ActionRisk = ActionRisk.LOW
    description: str = ""               # Descripción legible para el usuario
    data_preview: str = ""              # Vista previa de datos que se enviarán
    estimated_cost: str = ""            # Costo estimado si aplica
    metadata: dict = field(default_factory=dict)
    scope: AuthorizationScope = AuthorizationScope.SINGLE_ACTION


@dataclass
class AuthorizationRecord:
    """Registro de decisión de autorización."""
    request: AuthorizationRequest
    decision: AuthorizationDecision
    timestamp: datetime = field(default_factory=datetime.now)
    user_reason: str = ""               # Razón del usuario (opcional)
    expires_at: Optional[datetime] = None  # Para decisiones con expiración


class GuardianPublic(BoundConsent):
    """
    Guardian Público - Sistema de autorización independiente para MOSI PUBLIC.
    
    Protege al usuario de acciones externas no deseadas:
    - Requiere confirmación antes de enviar datos a proveedores IA
    - Informa sobre costos estimados
    - Permite políticas de autorización por alcance
    - Registra decisiones sin secretos
    - No permite que contenido de documentos/respuestas modifique políticas
    """

    def __init__(self, database=None):
        self._init_consent()
        self._pending_callbacks = {}
        self.db = database if database is not None else db
        self.pending_requests: dict[str, AuthorizationRequest] = {}
        self.history: list[AuthorizationRecord] = []
        self.policies: dict[str, AuthorizationDecision] = {}  # action -> decision por defecto
        self.session_allowances: dict[str, AuthorizationDecision] = {}  # Claves de permiso temporal
        self._load_policies()
        self._load_history()

    def _load_history(self):
        rows = self.db.fetchall("SELECT * FROM authorization_events ORDER BY id DESC LIMIT 500")
        for row in reversed(rows):
            stamp = datetime.fromisoformat(row["timestamp"])
            request = AuthorizationRequest(
                timestamp=stamp, action=row["action"], provider=row["provider"],
                risk=ActionRisk(row["risk"]), scope=AuthorizationScope(row["scope"]),
                estimated_cost=row["cost"],
            )
            self.history.append(AuthorizationRecord(
                request=request, decision=AuthorizationDecision(row["decision"]), timestamp=stamp))

    def _load_policies(self):
        """Carga políticas guardadas."""
        try:
            data = self.db.get_setting("guardian_policies", "{}")
            self.policies = json.loads(data)
        except json.JSONDecodeError:
            self.policies = {}

    def _save_policies(self):
        self.db.set_setting("guardian_policies", json.dumps(self.policies))

    def request_authorization(self, request: AuthorizationRequest) -> AuthorizationDecision:
        """
        Solicita autorización para una acción.
        En implementación real, mostraría diálogo modal al usuario.
        Aquí retorna decisión basada en políticas o simula interacción.
        """
        # Verificar política por defecto
        policy_key = f"{request.action}:{request.provider}"
        if policy_key in self.policies:
            decision = AuthorizationDecision(self.policies[policy_key])
            self._record_decision(request, decision)
            return decision

        # Verificar permisos de sesión
        session_key = f"{request.action}:{request.provider}:session"
        if session_key in self.session_allowances:
            decision = self.session_allowances[session_key]
            self._record_decision(request, decision)
            return decision

        # Verificar proveedor
        provider_key = f"provider:{request.provider}"
        if provider_key in self.session_allowances:
            decision = self.session_allowances[provider_key]
            self._record_decision(request, decision)
            return decision

        # En modo demo/sin UI: denegar por seguridad
        # En implementación real, aquí se abriría diálogo modal
        decision = AuthorizationDecision.DENY
        self._record_decision(request, decision, "Auto-denegado: sin interacción de usuario (modo demo)")
        return decision

    def request_authorization_async(self, request: AuthorizationRequest, callback):
        """
        Versión asíncrona para UI real.
        callback(decision: AuthorizationDecision)
        """
        # No provisional DENY callback: resolution must resume exactly once.
        self.pending_requests[request.id] = request
        self._pending_callbacks[request.id] = callback

    def resolve_pending(self, request_id: str, decision: AuthorizationDecision, scope: AuthorizationScope = AuthorizationScope.SINGLE_ACTION, user_reason: str = "") -> bool:
        """Resuelve una solicitud pendiente (desde UI)."""
        if request_id not in self.pending_requests:
            return False

        request = self.pending_requests.pop(request_id)
        self._record_decision(request, decision, user_reason)

        callback = self._pending_callbacks.pop(request_id, None)
        if callback:
            callback(decision)
        return True

    def set_policy(self, action: str, provider: str, decision: AuthorizationDecision):
        """Establece política por defecto para acción+proveedor."""
        key = f"{action}:{provider}"
        self.policies[key] = decision.value
        self._save_policies()

    def get_policy(self, action: str, provider: str) -> Optional[AuthorizationDecision]:
        key = f"{action}:{provider}"
        if key in self.policies:
            return AuthorizationDecision(self.policies[key])
        return None

    def clear_session_allowances(self):
        """Limpia permisos temporales de sesión."""
        self.session_allowances.clear()
        self.revoke_external()

    def _audit_external(self, operation, allowed, decision):
        request = AuthorizationRequest(
            action=operation.action, provider=operation.provider,
            risk=ActionRisk.MEDIUM if operation.cost == "free" else ActionRisk.HIGH,
            estimated_cost=operation.cost,
        )
        self._record_decision(request, AuthorizationDecision.ALLOW_ONCE if allowed else AuthorizationDecision.DENY)

    def _record_decision(self, request: AuthorizationRequest, decision: AuthorizationDecision, user_reason: str = ""):
        record = AuthorizationRecord(
            request=request,
            decision=decision,
            user_reason=user_reason,
        )
        # Calcular expiración para decisiones temporales
        if decision in (AuthorizationDecision.ALLOW_SESSION, AuthorizationDecision.ALLOW_PROVIDER):
            # Expiran al cerrar sesión (manejado por clear_session_allowances)
            pass
        # Retain only an allowlist in memory as well as SQLite/export.
        record.request = AuthorizationRequest(
            id=request.id, timestamp=request.timestamp, action=request.action,
            provider=request.provider, risk=request.risk, scope=request.scope,
            estimated_cost=request.estimated_cost,
        )
        record.user_reason = ""
        self.history.append(record)

        # Guardar en DB (solo metadatos, sin secretos)
        self._save_record(record)

    def _save_record(self, record: AuthorizationRecord):
        """Guarda registro en base de datos (sin datos sensibles)."""
        # mission_id=0 violaba la FK y perdía silenciosamente cada evento.
        # Esta tabla pública sólo admite metadatos enumerados, no data_preview.
        self.db.execute(
            "INSERT INTO authorization_events "
            "(timestamp,action,provider,risk,decision,scope,cost) VALUES (?,?,?,?,?,?,?)",
            (record.timestamp.isoformat(), record.request.action, record.request.provider,
             record.request.risk.value, record.decision.value, record.request.scope.value,
             record.request.estimated_cost),
        )

    def get_history(self, limit: int = 100) -> list[AuthorizationRecord]:
        return self.history[-limit:]

    def get_pending_count(self) -> int:
        return len(self.pending_requests) + len(self._external_pending)

    def external_pending_metadata(self):
        """UI snapshot only, no prompt or credential material."""
        with self._consent_lock:
            return [(key, op.provider, op.model, op.action, op.destination)
                    for key, (op, callback, expires) in self._external_pending.items()]

    def get_stats(self) -> dict:
        return {
            "total_requests": len(self.history),
            "allowed": len([r for r in self.history if r.decision in (AuthorizationDecision.ALLOW, AuthorizationDecision.ALLOW_ONCE, AuthorizationDecision.ALLOW_SESSION, AuthorizationDecision.ALLOW_PROVIDER)]),
            "denied": len([r for r in self.history if r.decision == AuthorizationDecision.DENY]),
            "pending": self.get_pending_count(),
            "policies": len(self.policies),
        }

    def export_log(self, format: str = "json") -> str:
        """Exporta log de autorizaciones (sin secretos)."""
        records = []
        for r in self.history:
            records.append({
                "timestamp": r.timestamp.isoformat(),
                "action": r.request.action,
                "provider": r.request.provider,
                "risk": r.request.risk.value,
                "decision": r.decision.value,
                "scope": r.request.scope.value,
                "cost": r.request.estimated_cost,
            })
        if format == "json":
            return json.dumps(records, ensure_ascii=False, indent=2)
        elif format == "markdown":
            lines = ["# Log de Autorizaciones Guardian Public", f"Exportado: {datetime.now().isoformat()}", ""]
            for rec in records:
                lines.append(f"- [{rec['timestamp']}] {rec['action']} @ {rec['provider']} → {rec['decision']} ({rec['risk']})")
            return "\n".join(lines)
        return ""


# Instancia global
guardian = GuardianPublic()


# Funciones de conveniencia para acciones comunes
def authorize_ai_completion(provider: str, model: str, prompt_preview: str, estimated_tokens: int, estimated_cost: str = "") -> AuthorizationDecision:
    """Solicita autorización para completación de IA."""
    request = AuthorizationRequest(
        action="ai_completion",
        provider=provider,
        risk=ActionRisk.MEDIUM,
        description=f"Enviar prompt a {provider} ({model})",
        data_preview=prompt_preview[:200] + ("..." if len(prompt_preview) > 200 else ""),
        estimated_cost=estimated_cost or f"~{estimated_tokens} tokens",
        metadata={"model": model, "tokens": estimated_tokens},
    )
    return guardian.request_authorization(request)


def authorize_file_operation(operation: str, path: str, provider: str = "local") -> AuthorizationDecision:
    """Solicita autorización para operación de archivo."""
    risk = ActionRisk.HIGH if operation in ("write", "delete") else ActionRisk.LOW
    request = AuthorizationRequest(
        action=f"file_{operation}",
        provider=provider,
        risk=risk,
        description=f"{operation.capitalize()} archivo: {path}",
        data_preview=f"Ruta: {path}",
        metadata={"path": path, "operation": operation},
    )
    return guardian.request_authorization(request)


def authorize_network_request(url: str, method: str = "GET", provider: str = "external") -> AuthorizationDecision:
    """Solicita autorización para petición de red."""
    request = AuthorizationRequest(
        action="network_request",
        provider=provider,
        risk=ActionRisk.MEDIUM,
        description=f"{method} {url}",
        data_preview=f"URL: {url}",
        metadata={"url": url, "method": method},
    )
    return guardian.request_authorization(request)
