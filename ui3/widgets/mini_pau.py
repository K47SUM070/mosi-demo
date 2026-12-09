"""Mini Pau P3: recurso maestro compartido por carga y workspace.

Se utilizan dos recortes del mismo recurso aprobado: cuerpo completo y
retrato. El escalado es nearest-neighbor para conservar los píxeles.
Los estados quedan preparados; solo se activan por eventos reales de la UI.
"""

from __future__ import annotations

import math
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QSizePolicy, QWidget

from ui3.theme import (
    AMBER, BORDER, GREEN, RED, RED_DARK, qcolor,
)

ASSETS = Path(__file__).resolve().parents[1] / "assets"
MASTER = ASSETS / "mini_pau_master.png"
PORTRAIT = ASSETS / "mini_pau_portrait.png"

STATES = {
    "idle": ("IDLE", GREEN),
    "think": ("THINK", AMBER),
    "work": ("WORK", RED),
    "auth": ("AUTH", AMBER),
    "success": ("SUCCESS", GREEN),
    "error": ("ERROR", RED),
    "offline": ("OFFLINE", AMBER),
}


class MiniPau(QWidget):
    """Retrato o cuerpo completo, sin animaciones simuladas."""

    def __init__(self, variant: str = "full", framed: bool = True,
                 parent=None):
        super().__init__(parent)
        self.variant = "portrait" if variant == "portrait" else "full"
        self.framed = framed
        self.state = "offline"
        self._pixmap: QPixmap | None = None
        self._reduced = False
        self._boot = False
        self._phase = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)
        self.setMinimumSize(64, 64)

    # ------------------------------------------------------------------
    def _load(self) -> QPixmap | None:
        if self._pixmap is not None:
            return self._pixmap
        path = PORTRAIT if self.variant == "portrait" else MASTER
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            return None
        self._pixmap = pixmap
        return pixmap

    def set_state(self, state: str) -> None:
        if state in STATES and state != self.state:
            self.state = state
            self.update()

    def state_label(self) -> str:
        return STATES.get(self.state, ("IDLE", GREEN))[0]

    def set_reduced(self, reduced: bool) -> None:
        self._reduced = bool(reduced)

    def set_boot_animation(self, enabled: bool) -> None:
        """Respiración sutil solo durante la presentación de arranque."""
        self._boot = bool(enabled)
        if not self._boot:
            self._phase = 0.0
        self.update()

    def tick(self, step: int) -> None:
        """Avanza la respiración del arranque; no simula IA desconectada."""
        if not self._boot or self._reduced:
            return
        self._phase = (self._phase + 1.0) % 120.0
        self.update()

    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.framed:
            painter.setPen(QPen(qcolor(BORDER), 1))
            painter.setBrush(qcolor("#070404"))
            painter.drawRect(rect)
            painter.setPen(QPen(qcolor(RED_DARK), 1))
            painter.drawLine(QPointF(rect.left() + 1, rect.top() + 1),
                             QPointF(rect.right() - 6, rect.top() + 1))

        pixmap = self._load()
        if pixmap is None:
            painter.setPen(qcolor(AMBER))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter,
                             "Mini Pau no disponible")
            return

        target = rect.adjusted(6, 6, -6, -6) if self.framed else rect
        scale = min(target.width() / pixmap.width(),
                    target.height() / pixmap.height())
        if scale <= 0:
            return
        # Enteros cuando se amplía: conserva el bloque de píxel original.
        if scale >= 1.0:
            scale = max(1.0, float(int(scale)))
        width = pixmap.width() * scale
        height = pixmap.height() * scale
        x = target.center().x() - width / 2
        y = target.center().y() - height / 2
        if self._boot and not self._reduced:
            # Respiración de un píxel, perceptible pero sin deformar el arte.
            breath = math.sin(self._phase / 120.0 * math.tau)
            y += -1.0 if breath > 0.55 else 0.0
        painter.drawPixmap(QRectF(x, y, width, height), pixmap,
                           QRectF(pixmap.rect()))
