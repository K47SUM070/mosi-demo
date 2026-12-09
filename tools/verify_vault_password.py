#!/usr/bin/env python3
"""Comprueba, sin modificar nada, si una contraseña abre el Vault real.

PHOENIX: herramienta de diagnóstico. Lee el sobre version 2 con el mismo
PBKDF2-SHA256 + Fernet que la implementación histórica de MOSI (c40be60),
pide la contraseña por teclado y no la guarda ni la muestra.

Uso:
    python3 tools/verify_vault_password.py
    python3 tools/verify_vault_password.py /ruta/a/vault.enc

Nunca escribe en el Vault. Verifica el SHA-256 antes y después.
"""
from __future__ import annotations

import base64
import getpass
import hashlib
import json
from pathlib import Path
import sys

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

DEFAULT_VAULT = Path.home() / ".local/share/mosi-public/secure/vault.enc"
EXPECTED_SHA256 = "0a191bbeea7de7da539bf34cda3180d989fa6a98bba8f1ce5ad2697ed98a60ee"


def derive_key(password: str, salt: bytes, iterations: int) -> bytes:
    return base64.urlsafe_b64encode(PBKDF2HMAC(
        algorithm=hashes.SHA256(), length=32, salt=salt, iterations=iterations
    ).derive(password.encode()))


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else DEFAULT_VAULT
    if not path.is_file():
        print(f"No existe el Vault: {path}")
        return 2

    before = hashlib.sha256(path.read_bytes()).hexdigest()
    raw = path.read_bytes()
    if not raw.startswith(b"{"):
        print("Este diagnóstico solo cubre el formato v2 (sobre JSON).")
        print("Detectado formato legacy; no se toca el archivo.")
        return 2

    envelope = json.loads(raw)
    if envelope.get("version") != 2:
        print(f"Versión de sobre no soportada: {envelope.get('version')!r}")
        return 2
    iterations = envelope["iterations"]
    salt = base64.b64decode(envelope["salt"], altchars=b"-_", validate=True)
    ciphertext = envelope["ciphertext"].encode()

    print(f"Vault: {path}")
    print(f"SHA-256: {before}")
    if path == DEFAULT_VAULT and before != EXPECTED_SHA256:
        print("ADVERTENCIA: el SHA-256 no coincide con el valor registrado.")
    print(f"Formato: v2, PBKDF2-SHA256, {iterations} iteraciones, salt de {len(salt)} bytes")
    print("La contraseña no se muestra ni se almacena.\n")

    password = getpass.getpass("Contraseña maestra del Vault: ")
    try:
        data = json.loads(Fernet(derive_key(password, salt, iterations)).decrypt(ciphertext))
    except (InvalidToken, ValueError):
        print("\nRESULTADO: contraseña INCORRECTA (o sobre dañado).")
        result = 1
    else:
        names = list(data)
        print("\nRESULTADO: contraseña CORRECTA.")
        print(f"Claves almacenadas: {len(names)}")
        for name in names:
            print(f"  - {name}")
        result = 0

    after = hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"\nSHA-256 después: {after}")
    if before != after:
        print("ERROR: el archivo cambió durante la comprobación.")
        return 3
    print("El Vault no fue modificado.")
    return result


if __name__ == "__main__":
    sys.exit(main(sys.argv))
