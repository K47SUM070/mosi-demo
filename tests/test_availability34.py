import isolation
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from mosi_data.database import Database
from mosi_control.availability import AvailabilityStore
from mosi_security.vault import SecureVault
from providers.base import ProviderConfig, ProviderStatus
from providers.nvidia_provider import NVIDIAProvider
from providers.router import AIRouter, Modality
from providers.registry import ProviderRegistry


class Availability34(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=isolation.HOME)
        self.addCleanup(self.tmp.cleanup)
        self.db = Database(Path(self.tmp.name) / "cost.db")
        self.addCleanup(self.db.close)
        self.store = AvailabilityStore(self.db)
        self.router = AIRouter(ProviderRegistry())
        self.p = self.router.add_provider(ProviderConfig("nim", "NIM", "nvidia", model="catalog/model"))
        self.p._models = [{"id": "catalog/model", "name": "model"}]
        self.p.set_status(ProviderStatus.CONNECTED)
        self.store.configure(self.p)
        self.router.set_active_provider("nim")
        self.router.set_modality(Modality.FREE_ONLY)

    def record(self):
        return self.store.record(self.p, "catalog/model", "https://build.nvidia.com/", 40, 60, True)

    def test_deny_default_and_ignore_free_label(self):
        self.p._models[0]["cost_status"] = "free_confirmed"
        self.p.config.is_free = True
        self.assertIsNone(self.router.resolve())
        self.assertIn("evidencia", self.router.block_reason)

    def test_evidence_binds_model_account_endpoint_expiry_quota(self):
        self.record()
        self.assertIs(self.router.resolve(), self.p)
        row = self.store.evidence(self.p, "catalog/model")
        self.assertEqual(row["quota"], '{"rpm": 40}')
        self.assertIsNone(self.store.evidence(self.p, "catalog/other"))
        old = self.p.account_ref
        self.p.account_ref = "other-session"
        self.assertIsNone(self.router.resolve())
        self.p.account_ref = old
        self.p.config.base_url += "/other"
        self.assertIsNone(self.router.resolve())
        self.p.config.base_url = self.p.BASE
        with patch("mosi_control.availability.time.time", return_value=row["expires_at"] + 1):
            self.assertIsNone(self.router.resolve())

    def test_vault_rotation_revokes_without_exposing_key(self):
        # PUBLIC PREVIEW: test with in-memory session vault
        vault = SecureVault(persistent=False)
        vault.unlock_session("synthetic-password")
        vault.add_change_listener(self.store.credential_changed)
        self.record()
        old_context = self.p.operation("discovery").context
        vault.set_secret("api_key:nvidia", "synthetic-key")
        self.assertIsNone(self.router.resolve())
        self.assertNotEqual(old_context, self.p.operation("discovery").context)
        rows = str([dict(r) for r in self.db.fetchall("SELECT * FROM model_availability")])
        self.assertNotIn("synthetic-key", rows)

    def test_confirmation_catalog_and_official_source_required(self):
        for source, confirmed in (("https://evil.invalid/", True), ("https://build.nvidia.com/?key=secret", True),
                                  ("https://build.nvidia.com/", False)):
            with self.assertRaises(ValueError):
                self.store.record(self.p, "catalog/model", source, 40, 60, confirmed)
        with self.assertRaises(ValueError):
            self.store.record(self.p, "not-in-catalog", "https://build.nvidia.com/", 40, 60, True)

    def test_rate_limit_invalidates_evidence_no_paid_fallback(self):
        self.record()
        with self.assertRaises(Exception):
            self.p._http_error(429)
        self.assertIsNone(self.router.resolve())
        self.assertIsNone(self.store.evidence(self.p, "catalog/model"))

    def test_rechecking_after_key_lookup_blocks_account_change_before_io(self):
        import asyncio
        from unittest.mock import Mock
        from providers.base import Message
        from mosi_security.guardian import GuardianPublic
        from mosi_security.external import ConsentError
        self.record()
        messages = [Message("user", "synthetic")]
        op = self.p.operation("completion", messages, modality="free_only", stream=False)
        guardian = GuardianPublic(self.db)
        tickets = []
        pending = guardian.prepare_external(op, tickets.append)
        guardian.decide_external(pending, "once")
        def changed_key(provider):
            self.store.credential_changed("api_key:nvidia")
            return "synthetic-key"
        self.p._key_getter = changed_key
        factory = Mock(side_effect=AssertionError("no network factory"))
        self.p._session_factory = factory
        with self.assertRaises(ConsentError):
            asyncio.run(self.p.complete(messages, stream=False, modality="free_only", authorization=tickets[0]))
        factory.assert_not_called()

    def test_local_rpm_budget_shared_and_no_fallback(self):
        from providers.nvidia_provider import ProviderError
        self.store.record(self.p, "catalog/model", "https://build.nvidia.com/", 1, 60, True)
        self.store.reserve_request(self.p, "catalog/model")
        with self.assertRaises(ProviderError):
            self.store.reserve_request(self.p, "catalog/model")
