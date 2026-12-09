"""Immutable, content-bound consent. No prompts or credentials in audit records."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import threading
import time
import uuid


@dataclass(frozen=True)
class ExternalOperation:
    provider_id: str
    provider: str
    model: str
    destination: str
    action: str
    payload: str
    modality: str
    cost: str = "unknown"
    max_tokens: int = 1024
    context: tuple[str, ...] = ()
    request_id: str = ""

    def fingerprint(self, session=False):
        values = dict(self.__dict__)
        if session:
            values.pop("request_id")
        return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


class ConsentError(RuntimeError):
    pass


class ConsentTicket:
    """One-use capability, issued only by the explicit Guardian decision path."""
    def __init__(self, operation, expires, generation, owner, session_scope=False):
        self.id = uuid.uuid4().hex
        self._fingerprint = operation.fingerprint(session=session_scope)
        self._session_scope = session_scope
        self._expires = expires
        self._generation = generation
        self._owner = owner
        self._used = False

    def consume(self, operation):
        with self._owner._consent_lock:
            if (self._used or self._generation != self._owner._generation
                    or time.monotonic() >= self._expires
                    or operation.fingerprint(session=self._session_scope) != self._fingerprint):
                raise ConsentError("Autorización ausente, modificada, revocada o expirada")
            self._used = True

    def check_active(self, operation):
        """Recheck a consumed capability immediately before wire I/O."""
        with self._owner._consent_lock:
            if (not self._used or self._generation != self._owner._generation
                    or time.monotonic() >= self._expires
                    or operation.fingerprint(session=self._session_scope) != self._fingerprint):
                raise ConsentError("La operación/cuenta cambió o el permiso expiró; autorice de nuevo")


def require_consent(ticket, operation):
    if not isinstance(ticket, ConsentTicket):
        raise ConsentError("Guardian requiere autorización explícita antes de I/O")
    ticket.consume(operation)


class BoundConsent:
    """Mixin kept separate from legacy policy UI: broad policies never grant I/O."""
    def _init_consent(self):
        self._consent_lock = threading.RLock()
        self._generation = 0
        self._external_pending = {}
        self._exact_session = {}
        self.consent_ttl = 300
        self.session_ttl = 900

    def prepare_external(self, operation, callback):
        request_id = uuid.uuid4().hex
        with self._consent_lock:
            expires = self._exact_session.get(operation.fingerprint(session=True), 0)
            if expires > time.monotonic():
                callback(ConsentTicket(operation, min(expires, time.monotonic() + self.consent_ttl),
                                       self._generation, self))
            else:
                self._external_pending[request_id] = (
                    operation, callback, time.monotonic() + self.consent_ttl)
        return request_id

    def decide_external(self, request_id, decision):
        with self._consent_lock:
            pending = self._external_pending.pop(request_id, None)
            if pending is None:
                return False
            operation, callback, expires = pending
            ticket = None
            if expires > time.monotonic() and decision in ("once", "session"):
                if decision == "session":
                    # Exact content only, not arbitrary future prompts or tools.
                    self._exact_session[operation.fingerprint(session=True)] = time.monotonic() + self.session_ttl
                ticket = ConsentTicket(operation, expires, self._generation, self, session_scope=(decision == "session"))
            self._audit_external(operation, ticket is not None, decision)
        callback(ticket)
        return True

    def revoke_external(self):
        with self._consent_lock:
            self._generation += 1
            self._exact_session.clear()
            pending = list(self._external_pending)
        for request_id in pending:
            self.decide_external(request_id, "cancel")

    def _audit_external(self, operation, allowed, decision):
        pass
