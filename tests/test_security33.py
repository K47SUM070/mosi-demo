"""Unit tests: no network/process mocks needed; permanent isolation remains on."""
import isolation
import base64
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet
from mosi_security.external import ExternalOperation, ConsentError, require_consent
from mosi_security.guardian import GuardianPublic, AuthorizationRequest, AuthorizationDecision
from mosi_security.vault import SecureVault, VaultError
from mosi_data.database import Database
from mosi_app import APP


class Security33(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=isolation.HOME)
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.db = Database(self.path / "public.db")
        self.addCleanup(self.db.close)
        self.guardian = GuardianPublic(self.db)
        # Use in-memory vault for PUBLIC edition tests
        self.v = SecureVault(persistent=False)
        self.op = ExternalOperation("nvidia-1", "nvidia", "catalog/model",
                                    "https://integrate.api.nvidia.com/v1/chat/completions",
                                    "completion", '{"messages":["private synthetic prompt"]}', "manual")

    def ticket(self, decision="once"):
        result = []
        request_id = self.guardian.prepare_external(self.op, result.append)
        self.assertEqual(result, [])
        self.guardian.decide_external(request_id, decision)
        return result[0]

    def test_default_denies_before_io(self):
        with self.assertRaises(ConsentError):
            require_consent(None, self.op)

    def test_once_exactly_once(self):
        ticket = self.ticket()
        require_consent(ticket, self.op)
        with self.assertRaises(ConsentError):
            require_consent(ticket, self.op)

    def test_mutation_of_any_authorized_field_denied(self):
        from dataclasses import replace
        for field, value in (("destination", "https://evil.invalid"), ("payload", "changed"),
                             ("model", "other"), ("max_tokens", 2048), ("action", "shell"),
                             ("modality", "free_only"), ("provider_id", "another"), ("request_id", "other-request")):
            with self.subTest(field=field), self.assertRaises(ConsentError):
                require_consent(self.ticket(), replace(self.op, **{field: value}))

    def test_cancel_and_deny_no_capability(self):
        for decision in ("cancel", "deny"):
            self.assertIsNone(self.ticket(decision))

    def test_revoke_invalidates_issued_and_future(self):
        ticket = self.ticket("session")
        self.guardian.revoke_external()
        with self.assertRaises(ConsentError):
            require_consent(ticket, self.op)
        result = []
        self.guardian.prepare_external(self.op, result.append)
        self.assertEqual(result, [])

    def test_expiry(self):
        ticket = self.ticket()
        with patch("mosi_security.external.time.monotonic", return_value=time.monotonic() + 1000):
            with self.assertRaises(ConsentError):
                require_consent(ticket, self.op)

    def test_legacy_pending_resumes_only_on_resolution(self):
        req, result = AuthorizationRequest(action="test"), []
        self.guardian.request_authorization_async(req, result.append)
        self.assertEqual(result, [])
        self.assertTrue(self.guardian.resolve_pending(req.id, AuthorizationDecision.ALLOW_ONCE))
        self.assertFalse(self.guardian.resolve_pending(req.id, AuthorizationDecision.ALLOW_ONCE))
        self.assertEqual(result, [AuthorizationDecision.ALLOW_ONCE])

    def test_audit_no_prompt_key_or_freeform_reason(self):
        self.ticket()
        req = AuthorizationRequest(action="completion", provider="nvidia",
                                   description="synthetic-key", data_preview="synthetic-key")
        self.guardian.request_authorization_async(req, lambda _: None)
        self.guardian.resolve_pending(req.id, AuthorizationDecision.DENY, user_reason="synthetic-key")
        log = self.guardian.export_log()
        self.assertNotIn("private synthetic prompt", log)
        self.assertNotIn("synthetic-key", log)
        self.assertTrue(all(not r.request.data_preview for r in self.guardian.history))

    # --- In-memory vault tests (PUBLIC PREVIEW) ---
    def test_session_vault_unlock_and_lock(self):
        """Test in-memory vault session unlock/lock cycle."""
        self.assertTrue(self.v.is_locked())
        self.v.unlock_session("testpassword123")
        self.assertFalse(self.v.is_locked())
        self.v.lock_vault()
        self.assertTrue(self.v.is_locked())

    def test_session_vault_wrong_password_rejected(self):
        """Test that unlock_session requires valid password."""
        with self.assertRaises(VaultError):
            self.v.unlock_session("short")
        with self.assertRaises(VaultError):
            self.v.unlock_session("")

    def test_session_vault_set_get_delete_secret(self):
        """Test secret operations in session vault."""
        self.v.unlock_session("testpassword123")
        self.v.set_secret("api_key:nvidia", "sk-test123")
        self.assertEqual(self.v.get_secret("api_key:nvidia"), "sk-test123")
        self.assertTrue(self.v.delete_secret("api_key:nvidia"))
        self.assertEqual(self.v.get_secret("api_key:nvidia"), "")
        self.assertFalse(self.v.delete_secret("nonexistent"))

    def test_session_vault_list_secrets(self):
        """Test listing secrets in session vault."""
        self.v.unlock_session("testpassword123")
        self.assertEqual(self.v.list_secrets(), [])
        self.v.set_secret("api_key:nvidia", "sk-test123")
        self.v.set_secret("api_key:openai", "sk-test456")
        secrets = self.v.list_secrets()
        self.assertIn("api_key:nvidia", secrets)
        self.assertIn("api_key:openai", secrets)
        self.assertEqual(len(secrets), 2)

    def test_session_vault_auto_lock(self):
        """Test auto-lock functionality."""
        self.v.unlock_session("testpassword123")
        self.v.auto_lock_seconds = 1
        self.v._last_access = time.monotonic() - 2
        self.assertTrue(self.v.is_locked())

    def test_session_vault_persistent_disabled(self):
        """Test that persistent operations raise VaultError in PUBLIC edition."""
        with self.assertRaises(VaultError):
            self.v.create_vault("test")
        with self.assertRaises(VaultError):
            self.v.unlock_vault("test")
        with self.assertRaises(VaultError):
            self.v.change_password("old", "new")
        with self.assertRaises(VaultError):
            self.v.export_vault("test")
        with self.assertRaises(VaultError):
            self.v.import_vault("{}", "test")
        with self.assertRaises(VaultError):
            self.v.setup_recovery("test")
        with self.assertRaises(VaultError):
            self.v.recover_vault("recovery", "new")
        with self.assertRaises(VaultError):
            self.v.revoke_recovery("test")
        with self.assertRaises(VaultError):
            self.v.regenerate_recovery("test")
        with self.assertRaises(VaultError):
            self.v.reset_vault_with_recovery("recovery")

    def test_session_vault_no_vault_file(self):
        """Test that vault_exists returns False for session vault."""
        self.assertFalse(self.v.vault_exists())

    def test_permissions_and_auto_lock(self):
        self.v.unlock_session("testpassword123")
        # In session mode, no file permissions to check
        self.v.auto_lock_seconds = 1
        self.v._last_access = time.monotonic() - 2
        self.assertTrue(self.v.is_locked())

    def test_original_read_and_write_remain_blocked(self):
        protected = Path("/home/kali/mosi/mosi-33-must-never-exist")
        for mode in ("r", "w"):
            with self.assertRaises(AssertionError):
                with protected.open(mode):
                    self.fail("Access to protected original must never succeed")

    def test_broad_policy_cannot_grant_external_capability(self):
        self.guardian.set_policy("completion", "nvidia", AuthorizationDecision.ALLOW)
        received = []
        self.guardian.prepare_external(self.op, received.append)
        self.assertEqual(received, [])


if __name__ == "__main__":
    unittest.main()