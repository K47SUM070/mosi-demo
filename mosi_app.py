"""Central build identity. Missing/invalid config fails to isolated PUBLIC data."""
from dataclasses import dataclass
import json
import os
import sys
from pathlib import Path


@dataclass(frozen=True)
class Identity:
    edition: str
    data_slug: str
    db_name: str
    settings_org: str
    settings_app: str
    launcher: str

    @property
    def label(self):
        return "PERSONAL EDITION" if self.edition == "personal" else "PUBLIC DEMO EDITION"


def identity(edition):
    if edition == "personal":
        # Retain deployed 3.3 paths, including the existing encrypted Vault.
        return Identity("personal", "mosi-public", "mosi_public.db", "K47SUM070", "MOSI-PUBLIC-3.2", "k47sum070")
    return Identity("public", "mosi-public-demo", "mosi_public_demo.db", "MOSI", "PUBLIC-DEMO-4.0", "MOSI-DEMO")


def _get_base_path() -> Path:
    """Get base path, compatible with PyInstaller --onefile/--onedir."""
    if getattr(sys, 'frozen', False):
        # Running in PyInstaller bundle
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


try:
    CONFIG = json.loads((_get_base_path() / "edition.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    CONFIG = {"edition": "public"}
APP = identity("public")
PROTECTED_ROOTS = tuple(Path(p).resolve() for p in CONFIG.get("protected_roots", []) if isinstance(p, str))


def data_path(app=APP, environ=None, platform=None):
    env = os.environ if environ is None else environ
    platform = os.name if platform is None else platform
    home = Path(env.get("HOME", str(Path.home())))
    if platform == "nt":
        root = Path(env.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
    else:
        root = Path(env.get("XDG_DATA_HOME", str(home / ".local" / "share")))
    return root / app.data_slug