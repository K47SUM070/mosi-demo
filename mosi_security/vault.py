"""Fernet (AES-128-CBC/HMAC-SHA256), PBKDF2-SHA256, atomic versioned envelope with recovery key support.
PUBLIC PREVIEW 4.0: Persistent storage DISABLED. Credentials stored in-memory only during session.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import string
import tempfile
import threading
import time
import weakref
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from mosi_security import VAULT_PATH
from mosi_app import APP


class VaultError(Exception):
    pass


class SecureVault:
    # Version 3: Envelope encryption with data key wrapped by master key and recovery key
    VERSION = 3
    ITERATIONS = 600_000
    MAX_BYTES = 4 * 1024 * 1024
    DATA_KEY_BYTES = 32
    MIN_ITERATIONS = 100_000
    MAX_ITERATIONS = 2_000_000

    def __init__(self, vault_path: Path = VAULT_PATH, auto_lock_seconds=300, persistent: bool = None):
        self.vault_path = Path(vault_path)
        self.meta_path = self.vault_path.with_suffix(".meta")
        self.auto_lock_seconds = auto_lock_seconds
        self._lock = threading.RLock()
        self._change_listeners = []
        self._persistent = persistent if persistent is not None else (APP.edition == "personal")
        self._memory_data: dict = {}
        self._memory_locked = True
        self._memory_password_hash: Optional[str] = None
        self.lock_vault()

    def add_change_listener(self, callback):
        self._change_listeners.append(weakref.WeakMethod(callback))

    def _secret_changed(self, key):
        live = []
        for ref in self._change_listeners:
            callback = ref()
            if callback:
                live.append(ref)
                try:
                    callback(key)
                except Exception:
                    pass
        self._change_listeners = live

    @staticmethod
    def _derive_key(password: str, salt: bytes, iterations: int = 100_000) -> bytes:
        """Derive a 32-byte key suitable for Fernet (url-safe base64 encoded)."""
        if not isinstance(password, str):
            raise VaultError("Contraseña debe ser string")
        if not isinstance(salt, bytes) or len(salt) != 16:
            raise VaultError("Salt inválido: debe ser 16 bytes")
        if not isinstance(iterations, int) or not (100_000 <= iterations <= 2_000_000):
            raise VaultError("Iteraciones inválidas")
        return base64.urlsafe_b64encode(PBKDF2HMAC(
            algorithm=hashes.SHA256(), length=32, salt=salt,
            iterations=iterations).derive(password.encode()))

    @staticmethod
    def _derive_recovery_key(recovery_key: str, salt: bytes, iterations: int = 600_000) -> bytes:
        if not isinstance(recovery_key, str):
            raise VaultError("Clave de recuperación debe ser string")
        if not isinstance(salt, bytes) or len(salt) != 16:
            raise VaultError("Recovery salt inválido: debe ser 16 bytes")
        if not isinstance(iterations, int) or not (100_000 <= iterations <= 2_000_000):
            raise VaultError("Iteraciones de recuperación inválidas")
        return base64.urlsafe_b64encode(PBKDF2HMAC(
            algorithm=hashes.SHA256(), length=32, salt=salt,
            iterations=iterations).derive(recovery_key.encode()))

    @staticmethod
    def _validate_data(data):
        if not isinstance(data, dict) or not all(
                isinstance(k, str) and (isinstance(v, (str, int, float, bool, dict, list)) or v is None) and len(k) <= 256
                for k, v in data.items()):
            raise VaultError("Formato de secretos inválido")
        for v in data.values():
            if isinstance(v, dict):
                for k2, v2 in v.items():
                    if not isinstance(k2, str) or not isinstance(v2, (str, int, float, bool)) or len(k2) > 256:
                        raise VaultError("Formato de secretos inválido en diccionario anidado")
        return data

    # --- In-memory mode (PUBLIC PREVIEW) ---
    def _memory_check(self):
        if self._memory_locked:
            raise VaultError("Vault bloqueado (modo sesión). Use unlock_session().")
        if self.auto_lock_seconds > 0 and (
                time.monotonic() - self._last_access >= self.auto_lock_seconds):
            self.lock_vault()
            raise VaultError("Vault bloqueado por inactividad")

    def unlock_session(self, password: str) -> bool:
        """Unlock in-memory vault for current session. No persistent storage."""
        with self._lock:
            self.lock_vault()
            if not password or not password.strip():
                raise VaultError("La contraseña no puede estar vacía")
            if len(password) < 8:
                raise VaultError("La contraseña debe tener al menos 8 caracteres")
            # Store password hash for verification (not the password itself)
            self._memory_password_hash = hashlib.sha256(password.encode()).hexdigest()
            self._memory_locked = False
            self._last_access = time.monotonic()
            return True

    def lock_vault(self):
        with self._lock:
            self._memory_data = {}
            self._memory_locked = True
            self._memory_password_hash = None
            self._last_access = 0

    def is_locked(self) -> bool:
        with self._lock:
            if self._memory_locked:
                return True
            if self.auto_lock_seconds > 0 and (
                    time.monotonic() - self._last_access >= self.auto_lock_seconds):
                self.lock_vault()
                return True
            return False

    def vault_exists(self) -> bool:
        # In PUBLIC PREVIEW, no persistent vault
        return False

    def set_secret(self, key: str, value: str):
        with self._lock:
            self._memory_check()
            self._memory_data[key] = value
            self._secret_changed(key)

    def get_secret(self, key: str, default: str = "") -> str:
        with self._lock:
            self._memory_check()
            self._last_access = time.monotonic()
            return self._memory_data.get(key, default)

    def delete_secret(self, key: str) -> bool:
        with self._lock:
            self._memory_check()
            if key not in self._memory_data:
                return False
            del self._memory_data[key]
            self._secret_changed(key)
            return True

    def list_secrets(self) -> list[str]:
        with self._lock:
            self._memory_check()
            return [k for k in self._memory_data.keys() if not k.startswith('_')]

    # --- Persistent mode (PERSONAL edition) - DISABLED in PUBLIC PREVIEW ---
    def create_vault(self, password: str, recovery_key: str = None):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW. Use unlock_session().")
        # Original implementation would go here
        raise VaultError("No disponible en esta edición")

    def unlock_vault(self, password: str, recovery_key: str = None):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW. Use unlock_session().")
        raise VaultError("No disponible en esta edición")

    def change_password(self, old_password: str, new_password: str):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW.")
        raise VaultError("No disponible en esta edición")

    def export_vault(self, password: str) -> str:
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW.")
        raise VaultError("No disponible en esta edición")

    def import_vault(self, export_json: str, password: str):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW.")
        raise VaultError("No disponible en esta edición")

    def setup_recovery(self, password: str, recovery_key: str = None):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW.")
        raise VaultError("No disponible en esta edición")

    def verify_recovery_key(self, recovery_key: str) -> bool:
        if not self._persistent:
            return False
        raise VaultError("No disponible en esta edición")

    def recover_vault(self, recovery_key: str, new_password: str):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW.")
        raise VaultError("No disponible en esta edición")

    def revoke_recovery(self, password: str):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW.")
        raise VaultError("No disponible en esta edición")

    def regenerate_recovery(self, password: str):
        if not self._persistent:
            raise VaultError("Almacenamiento persistente deshabilitado en PUBLIC PREVIEW.")
        raise VaultError("No disponible en esta edición")

    def get_recovery_status(self):
        if not self._persistent:
            return {"configured": False, "note": "Recovery not available in session-only mode"}
        raise VaultError("No disponible en esta edición")

    def reset_vault_with_recovery(self, recovery_key: str):
        """DISABLED: Insecure emergency reset removed in PUBLIC PREVIEW 4.0."""
        raise VaultError("Reset de emergencia deshabilitado en PUBLIC PREVIEW. No persistent vault exists.")

    # --- Compatibility stubs for PERSONAL edition ---
    def _read_vault_envelope(self) -> dict:
        raise VaultError("Persistent vault not available in PUBLIC PREVIEW")

    def _commit(self, *args, **kwargs):
        raise VaultError("Persistent vault not available in PUBLIC PREVIEW")

    def _parse_envelope(self, *args, **kwargs):
        raise VaultError("Persistent vault not available in PUBLIC PREVIEW")


# Global instance - uses in-memory mode for PUBLIC edition
vault = SecureVault(persistent=(APP.edition == "personal"))


def store_api_key(provider: str, api_key: str):
    return vault.set_secret(f"api_key:{provider}", api_key)


def get_api_key(provider: str) -> str:
    return vault.get_secret(f"api_key:{provider}", "")


def delete_api_key(provider: str):
    return vault.delete_secret(f"api_key:{provider}")


def list_stored_providers() -> list[str]:
    return [s.removeprefix("api_key:") for s in vault.list_secrets() if s.startswith("api_key:")]