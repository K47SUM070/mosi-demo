"""Small frozen smoke acceptance; never contacts an external provider."""
import hashlib
import platform
from pathlib import Path
import sys

from mosi_app import APP


def validate(window):
    assert APP.edition == "public"
    assert APP.data_slug == "mosi-public-demo"
    assets = Path(__file__).parent / "assets"
    expected = {
        "mini_pau_master.png": "5fef2b202efa696998a64b8c8c2a898d8e5d40c0383a8a61da17dbe3e8951a82",
        "mini_pau_portrait.png": "2c3a18438d9b74e6fe2efca628b5a82502152a71f5294868e1cb4dff4a66e678",
    }
    for name, digest in expected.items():
        assert hashlib.sha256((assets / name).read_bytes()).hexdigest() == digest, name
    checks = ["public_identity", "original_mini_pau_assets"]
    for mode in ("classic", "workspace", "command"):
        window.set_mode(mode)
        assert window.composer.isVisible(), mode
        checks.append(mode)
    window.inspector._toggle_pc_info(True)
    assert window.inspector.pc_info_panel.isVisible()
    window.inspector._toggle_pc_info(False)
    checks.append("pc_info")
    assert window._current_model == "demo"
    assert "NO IA GENERATIVA" in window.inspector.model_panel.detail.text()
    checks.append("offline_simulation_label")
    return {
        "ok": True, "system": platform.system(), "machine": platform.machine(),
        "frozen": bool(getattr(sys, "frozen", False)), "checks": checks,
        "scope": "automated native smoke; not manual desktop/hardware acceptance",
    }
