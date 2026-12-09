"""Se carga ANTES de los módulos de aplicación, también en discovery completo."""

import os
from pathlib import Path
import sys
import tempfile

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



def guard(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "subprocess.Popen", "os.system"):
        raise AssertionError(f"Acción externa bloqueada en pruebas: {event}")
    if event in ("open", "sqlite3.connect") and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if path.is_relative_to(Path("/home/kali/mosi")):
            raise AssertionError("Acceso al CORE privado bloqueado")
        if event == "sqlite3.connect" and not path.is_relative_to(HOME):
            raise AssertionError("SQLite fuera del HOME aislado")


sys.addaudithook(guard)
