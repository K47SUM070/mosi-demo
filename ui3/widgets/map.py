"""Mapamundi vectorial live de MOSI 4.0.

Continentes con contornos rojos, relleno sutil, grilla geográfica tenue.
Nodo Argentina con pulso radar continuo (~2s ciclo).
Optimizado para 1366x768 y hardware modesto.
"""

from __future__ import annotations

import math
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import (
    QBrush, QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
)
from PyQt6.QtWidgets import QSizePolicy, QWidget

from ui3.assets.world_coasts import (
    LAT_BOTTOM, LAT_TOP, LOCAL_NODE, WORLD_COASTS,
)
from ui3.theme import (
    BG, BORDER, BORDER_SOFT, CYAN, CYAN_DIM, CYAN_FAINT, GREEN,
    MUTED, RED, RED_BRIGHT, RED_DARK, font, qcolor,
)

# Configuración de animación
MAP_PULSE_FPS = 15
MAP_PULSE_PERIOD = 2.0  # segundos por ciclo completo


class WorldMap(QWidget):
    """Mapa vectorial live con contornos rojos y nodo pulsante."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(96)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)
        self._base: QPixmap | None = None
        self._base_size = QSize()
        self._phase = 0.0
        self._reduced = False
        self._animations_enabled = True

        # Contornos pre-calculados
        self._continent_paths: dict[str, QPainterPath] = {}
        self._paths_initialized = False

        # Timer para animación de pulso
        self._pulse_timer = QTimer(self)
        self._pulse_timer.setInterval(1000 // MAP_PULSE_FPS)
        self._pulse_timer.timeout.connect(self._pulse_tick)

    def set_reduced(self, reduced: bool) -> None:
        self._reduced = bool(reduced)
        self._sync_pulse_timer()
        self.update()

    def set_animations_enabled(self, enabled: bool) -> None:
        """Activa/desactiva animaciones para optimización."""
        self._animations_enabled = enabled
        self._sync_pulse_timer()
        self.update()

    def _sync_pulse_timer(self) -> None:
        if self._animations_enabled and not self._reduced and self.isVisible():
            if not self._pulse_timer.isActive():
                self._pulse_timer.start()
        else:
            self._pulse_timer.stop()

    def set_conservative(self, enabled: bool) -> None:
        self._pulse_timer.setInterval(250 if enabled else 1000 // MAP_PULSE_FPS)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._sync_pulse_timer()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._pulse_timer.stop()
        super().hideEvent(event)

    def _pulse_tick(self) -> None:
        if not self._animations_enabled or self._reduced or not self.isVisible():
            return
        # Fase 0.0-1.0 en MAP_PULSE_PERIOD segundos
        dt = self._pulse_timer.interval() / 1000.0
        self._phase = (self._phase + dt / MAP_PULSE_PERIOD) % 1.0
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._base = None
        self._paths_initialized = False
        super().resizeEvent(event)

    @staticmethod
    def _project(lon: float, lat: float, rect: QRectF) -> QPointF:
        x = rect.left() + (lon + 180.0) / 360.0 * rect.width()
        y = rect.top() + (LAT_TOP - lat) / (LAT_TOP - LAT_BOTTOM) * rect.height()
        return QPointF(x, y)

    def _plot(self) -> QRectF:
        available = QRectF(self.rect()).adjusted(5, 16, -5, -14)
        ratio = 360.0 / (LAT_TOP - LAT_BOTTOM)
        width = min(available.width(), available.height() * ratio)
        height = width / ratio
        return QRectF(available.center().x() - width / 2,
                      available.center().y() - height / 2,
                      width, height)

    def _init_paths(self, plot: QRectF) -> None:
        """Pre-calcula paths de continentes para renderizado eficiente."""
        self._continent_paths.clear()
        for name, points in WORLD_COASTS.items():
            if len(points) < 3:
                continue
            path = QPainterPath()
            first = self._project(points[0][0], points[0][1], plot)
            path.moveTo(first)
            for lon, lat in points[1:]:
                path.lineTo(self._project(lon, lat, plot))
            path.closeSubpath()
            self._continent_paths[name] = path
        self._paths_initialized = True

    def _render_base(self) -> None:
        if not self._paths_initialized:
            self._init_paths(self._plot())

        ratio = self.devicePixelRatioF() or 1.0
        size = QSize(max(100, int(self.width() * ratio)),
                     max(80, int(self.height() * ratio)))
        if self._base is not None and self._base_size == size:
            return

        pixmap = QPixmap(size)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        # Qt ya aplica devicePixelRatio; escalar otra vez recorta el mapa HiDPI.

        rect = QRectF(0, 0, self.width(), self.height())
        plot = self._plot()

        # Fondo negro
        painter.fillRect(rect, QColor(0, 0, 0))

        # Marco sutil
        painter.setPen(QPen(qcolor(BORDER_SOFT, 80), 1))
        painter.drawRect(rect.adjusted(0.5, 0.5, -0.5, -0.5))

        # --- Grilla geográfica tenue ---
        painter.setPen(QPen(qcolor(RED_DARK, 25), 0.5))
        # Meridianos cada 30°
        for lon in range(-150, 181, 30):
            x = self._project(lon, 0, plot).x()
            painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        # Paralelos cada 15° (más densidad)
        for lat in range(-60, 76, 15):
            y = self._project(0, lat, plot).y()
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
        # Ecuador más visible
        painter.setPen(QPen(qcolor(RED_DARK, 40), 0.7, Qt.PenStyle.DotLine))
        y_eq = self._project(0, 0, plot).y()
        painter.drawLine(QPointF(plot.left(), y_eq), QPointF(plot.right(), y_eq))

        # --- Continentes: relleno sutil + contorno rojo ---
        painter.setClipRect(plot)

        for name, path in self._continent_paths.items():
            # Relleno muy sutil (rojo oscuro, casi negro)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(qcolor(RED_DARK, 35))
            painter.drawPath(path)

        # Micropuntos terrestres cacheados: detalle visual, no hosts ni medidas.
        land = QPainterPath()
        land.setFillRule(Qt.FillRule.WindingFill)
        for path in self._continent_paths.values():
            land.addPath(path)
        painter.save()
        painter.setClipPath(land, Qt.ClipOperation.IntersectClip)
        painter.setPen(QPen(qcolor(RED_BRIGHT, 110), .8))
        spacing = 3.0
        dots = QPolygonF()
        row = 0
        y = plot.top()
        while y <= plot.bottom():
            x = plot.left() + (spacing / 2 if row % 2 else 0)
            while x <= plot.right():
                dots.append(QPointF(x, y))
                x += spacing
            row += 1
            y += spacing
        painter.drawPoints(dots)
        painter.restore()

        for path in self._continent_paths.values():
            # Contorno rojo definido, por encima de los micropuntos.
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(qcolor(RED_BRIGHT, 180), 1.1))
            painter.drawPath(path)

        # Islas menores: puntos rojos
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(qcolor(RED, 160))
        for lon, lat in (
            (-3, 53), (-19, 65), (12, 42), (14, 37), (25, 35),
            (79, 7), (81, 7), (98, 8), (103, 1), (107, -6), (112, -7),
            (118, 15), (122, 12), (125, 9), (136, -4), (140, -5),
            (147, -6), (152, -9), (160, -9), (172, -42), (176, -38),
            (144, -42), (146, -41), (-77, 21), (-72, 19), (-60, 15),
        ):
            point = self._project(lon, lat, plot)
            painter.drawEllipse(point, 1.2, 1.2)

        painter.setClipping(False)

        painter.end()
        self._base = pixmap
        self._base_size = size

    def paintEvent(self, event) -> None:  # noqa: N802
        self._render_base()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self._base is not None:
            painter.drawPixmap(0, 0, self._base)

        rect = QRectF(self.rect())
        plot = self._plot()
        node = self._project(*LOCAL_NODE, plot)

        # --- Nodo Argentina: pulso radar ---
        if not self._reduced and self._animations_enabled:
            # Ondas expansivas (3 ondas escalonadas)
            for wave in range(3):
                wave_phase = (self._phase + wave * 0.33) % 1.0
                radius = 4.0 + wave_phase * 22.0
                alpha = int(180 * (1.0 - wave_phase) * (1.0 - wave_phase))
                if alpha > 10:
                    painter.setPen(QPen(qcolor(GREEN, alpha), 1.5))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawEllipse(node, radius, radius)

        # El nodo no desaparece al pausar la animación por temperatura/accesibilidad.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(qcolor(GREEN, 220))
        painter.drawEllipse(node, 3.0, 3.0)
        painter.setPen(QPen(qcolor(GREEN, 150), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(node, 5.5, 5.5)

        # --- Etiquetas ---
        painter.setFont(font(7))
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(8, 2, self.width() - 16, 14),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         "MUNDO · COSTAS / MICROPUNTOS")
        painter.setPen(qcolor(GREEN))
        footer_width = max(0, (self.width() - 20) / 2)
        painter.drawText(QRectF(8, self.height() - 15, footer_width, 14),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         painter.fontMetrics().elidedText("● ARGENTINA · SIMBÓLICO",
                             Qt.TextElideMode.ElideRight, int(footer_width)))
        painter.setPen(qcolor(RED))
        painter.drawText(QRectF(self.width() - footer_width - 8, self.height() - 15, footer_width, 14),
                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         painter.fontMetrics().elidedText("GEOGRAFÍA LOCAL ESTILIZADA",
                             Qt.TextElideMode.ElideRight, int(footer_width)))
