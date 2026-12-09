"""MOSI PUBLIC 3.2 — Seguridad: Secure Vault y Guardian Public."""

from __future__ import annotations

from pathlib import Path
from mosi_app import data_path

# Directorio de datos seguros
def get_secure_dir() -> Path:
    """Obtiene el directorio seguro multiplataforma."""
    import os
    secure_dir = data_path() / "secure"
    secure_dir.mkdir(parents=True, exist_ok=True)
    # Permisos restrictivos en Unix
    if os.name != "nt":
        secure_dir.chmod(0o700)
    return secure_dir


SECURE_DIR = get_secure_dir()
VAULT_PATH = SECURE_DIR / "vault.enc"
VAULT_META_PATH = SECURE_DIR / "vault.meta"
