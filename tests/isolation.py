"""Se carga ANTES de los módulos de aplicación, también en discovery completo."""

import os
from pathlib import Path
import sys
import tempfile
import socket
import threading

HOME = Path(tempfile.mkdtemp(prefix="mosi-tests-")).resolve()
os.environ.update(
    HOME=str(HOME),
    USERPROFILE=str(HOME),
    LOCALAPPDATA=str(HOME / "local"),
    APPDATA=str(HOME / "config"),
    XDG_DATA_HOME=str(HOME / "data"),
    XDG_CONFIG_HOME=str(HOME / "config"),
    QT_QPA_PLATFORM="offscreen",
    QT_QPA_PLATFORMTHEME="basic",
)




# Internal Windows asyncio socketpair.
_socketpair_scope = threading.local()
_original_socketpair = socket.socketpair

def _isolated_socketpair(*args, **kwargs):
    previous = getattr(_socketpair_scope, "active", False)
    _socketpair_scope.active = True
    try:
        return _original_socketpair(*args, **kwargs)
    finally:
        _socketpair_scope.active = previous

if os.name == "nt":
    socket.socketpair = _isolated_socketpair

def guard(event, args):
    if event == "socket.connect":
        address = args[1]
        internal_pair = (
            os.name == "nt"
            and getattr(_socketpair_scope, "active", False)
            and isinstance(address, tuple)
            and address[0] in ("127.0.0.1", "::1")
        )
        if not internal_pair:
            raise AssertionError("Conexion externa bloqueada en pruebas")
    elif event in ("socket.getaddrinfo", "subprocess.Popen", "os.system"):
        raise AssertionError(f"Acción externa bloqueada en pruebas: {event}")
    if event in ("open", "sqlite3.connect") and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if path.is_relative_to(Path("/home/kali/mosi").resolve()):
            raise AssertionError("Acceso al CORE privado bloqueado")
        if event == "sqlite3.connect" and not path.is_relative_to(HOME):
            raise AssertionError("SQLite fuera del HOME aislado")


sys.addaudithook(guard)

# Keep Qt settings inside the isolated test directory,
# including Windows, where NativeFormat uses the registry.
from PyQt6.QtCore import QSettings

QSettings.setDefaultFormat(QSettings.Format.IniFormat)

QSettings.setPath(
    QSettings.Format.IniFormat,
    QSettings.Scope.UserScope,
    str(HOME / "config"),
)

QSettings.setPath(
    QSettings.Format.IniFormat,
    QSettings.Scope.SystemScope,
    str(HOME / "system-config"),
)
