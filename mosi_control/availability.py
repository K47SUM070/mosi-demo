"""Expiring, account-session/model/endpoint-bound free availability evidence."""
import json
import time
import uuid
import weakref
import threading
from urllib.parse import urlsplit


class AvailabilityStore:
    def __init__(self, database):
        self.db = database
        self.providers = {}
        self.deadlines = {}
        self.account_refs = {}
        self.recent = {}
        self.lock = threading.RLock()
        database.execute("""CREATE TABLE IF NOT EXISTS model_availability (
            id TEXT PRIMARY KEY, provider_id TEXT NOT NULL, provider TEXT NOT NULL,
            endpoint TEXT NOT NULL, model TEXT NOT NULL, account_ref TEXT NOT NULL,
            source TEXT NOT NULL, confirmed_at REAL NOT NULL, expires_at REAL NOT NULL,
            quota TEXT NOT NULL, revoked INTEGER NOT NULL DEFAULT 0)""")
        database.execute("CREATE INDEX IF NOT EXISTS idx_model_availability_scope "
                         "ON model_availability(provider_id,model,account_ref,expires_at)")

    def configure(self, provider):
        if provider.provider_type == "nvidia":
            provider.account_ref = self.account_refs.setdefault("nvidia", uuid.uuid4().hex)
            provider.cost_evidence = self.evidence
            provider.invalidate_cost = self.revoke_provider
            provider.before_request = self.reserve_request
            self.providers[provider.config.id] = weakref.ref(provider)

    def record(self, provider, model, source, quota_rpm, ttl=3600, confirmed=False):
        url = urlsplit(source)
        if (not confirmed or provider.provider_type != "nvidia"
                or provider.config.base_url.rstrip("/") != provider.BASE
                or provider.status.value != "connected" or model not in provider.supported_models):
            raise ValueError("Se requiere catálogo autorizado y confirmación de cuenta/modelo concreto")
        if (url.scheme != "https" or url.hostname not in ("build.nvidia.com", "docs.api.nvidia.com")
                or url.username or url.password or url.query or url.fragment):
            raise ValueError("Fuente oficial sin credenciales ni parámetros requerida")
        if type(quota_rpm) is not int or not 1 <= quota_rpm <= 100000 or not 60 <= ttl <= 86400:
            raise ValueError("Cuota/caducidad inválida (1 minuto a 24 horas)")
        stamp = time.time()
        evidence_id = uuid.uuid4().hex
        self.db.execute(
            "INSERT INTO model_availability(id,provider_id,provider,endpoint,model,account_ref,source,confirmed_at,expires_at,quota) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (evidence_id, provider.config.id, "nvidia", provider.BASE, model, provider.account_ref,
             source, stamp, stamp + ttl, json.dumps({"rpm": quota_rpm})))
        self.deadlines[evidence_id] = time.monotonic() + ttl
        return evidence_id

    def evidence(self, provider, model):
        row = self.db.fetchone(
            "SELECT * FROM model_availability WHERE provider_id=? AND provider=? AND endpoint=? "
            "AND model=? AND account_ref=? AND revoked=0 AND expires_at>? ORDER BY confirmed_at DESC LIMIT 1",
            (provider.config.id, provider.provider_type, provider.config.base_url.rstrip("/"), model,
             provider.account_ref, time.time()))
        return dict(row) if row and self.deadlines.get(row["id"], 0) > time.monotonic() else None

    def revoke_provider(self, provider):
        self.db.execute("UPDATE model_availability SET revoked=1 WHERE provider_id=?", (provider.config.id,))

    def credential_changed(self, key):
        if not key.startswith("api_key:"):
            return
        kind = key.removeprefix("api_key:")
        self.account_refs[kind] = uuid.uuid4().hex
        for ref in self.providers.values():
            provider = ref()
            if provider and provider.provider_type == kind:
                # Opaque local reference, never derived from API Key or private account ID.
                provider.account_ref = self.account_refs[kind]
                self.revoke_provider(provider)

    def reserve_request(self, provider, model):
        """Conservative per-process RPM budget, shared by one credential slot."""
        from providers.nvidia_provider import ProviderError
        with self.lock:
            key = (provider.provider_type, provider.account_ref)
            now = time.monotonic()
            recent = [stamp for stamp in self.recent.get(key, []) if stamp > now - 60]
            proof = self.evidence(provider, model)
            if proof and len(recent) >= json.loads(proof["quota"])["rpm"]:
                raise ProviderError("quota_local", "Cuota RPM local agotada; no se efectuó I/O ni fallback pago")
            recent.append(now)
            self.recent[key] = recent
