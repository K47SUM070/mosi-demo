"""Mapamundi dot-matrix de MOSI 3.1.

Mejora el recurso local: los continentes se rellenan con puntos calculados
desde las costas del proyecto. No se descargan datos ni se geolocaliza.
Solo el nodo local se muestra, marcado como aproximado.
"""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import (
    QBrush, QPainter, QPainterPath, QPen, QPixmap,
)
from PyQt6.QtWidgets import QSizePolicy, QWidget

from ui3.assets.world_coasts import (
    LAT_BOTTOM, LAT_TOP, LOCAL_NODE, WORLD_COASTS,
)
from ui3.theme import (
    BG, BORDER, BORDER_SOFT, CYAN, CYAN_DIM, CYAN_FAINT, GREEN,
    MUTED, RED, font, qcolor,
)


class WorldMap(QWidget):
    """Mapa de puntos pre-renderizado; sin consultas externas."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(96)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)
        self._base: QPixmap | None = None
        self._base_size = QSize()
        self._phase = 0.0
        self._reduced = True

    def set_reduced(self, reduced: bool) -> None:
        self._reduced = bool(reduced)

    def tick(self, step: int) -> None:
        if self._reduced:
            return
        self._phase = (step % 40) / 40.0
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._base = None
        super().resizeEvent(event)

    @staticmethod
    def _project(lon: float, lat: float, rect: QRectF) -> QPointF:
        x = rect.left() + (lon + 180.0) / 360.0 * rect.width()
        y = rect.top() + (LAT_TOP - lat) / (LAT_TOP - LAT_BOTTOM) * rect.height()
        return QPointF(x, y)

    def _plot(self):
        available = QRectF(self.rect()).adjusted(7, 19, -7, -17)
        ratio = 360.0 / (LAT_TOP - LAT_BOTTOM)
        width = min(available.width(), available.height() * ratio)
        height = width / ratio
        return QRectF(available.center().x() - width / 2, available.center().y() - height / 2,
                      width, height)

    def _render_base(self) -> None:
        ratio = self.devicePixelRatioF() or 1.0
        size = QSize(max(80, int(self.width() * ratio)),
                     max(60, int(self.height() * ratio)))
        if self._base is not None and self._base_size == size:
            return
        pixmap = QPixmap(size)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.scale(ratio, ratio)
        rect = QRectF(0, 0, self.width(), self.height())
        plot = self._plot()

        painter.setPen(QPen(qcolor(BORDER_SOFT), 1))
        painter.setBrush(qcolor(BG, 235))
        painter.drawRect(rect.adjusted(0.5, 0.5, -0.5, -0.5))

        # Grilla discreta.
        painter.setPen(QPen(qcolor(CYAN_FAINT, 55), 1))
        for lon in range(-150, 181, 30):
            x = self._project(lon, 0, plot).x()
            painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        for lat in range(-60, 81, 20):
            y = self._project(0, lat, plot).y()
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
        painter.setPen(QPen(qcolor(CYAN_FAINT, 110), 1, Qt.PenStyle.DotLine))
        y_eq = self._project(0, 0, plot).y()
        painter.drawLine(QPointF(plot.left(), y_eq), QPointF(plot.right(), y_eq))

        painter.setClipRect(plot)
        # Relleno dot-matrix a partir de las costas locales.
        paths: dict[str, QPainterPath] = {}
        for name, points in WORLD_COASTS.items():
            if len(points) < 3:
                continue
            path = QPainterPath()
            first = self._project(points[0][0], points[0][1], plot)
            path.moveTo(first)
            for lon, lat in points[1:]:
                path.lineTo(self._project(lon, lat, plot))
            path.closeSubpath()
            paths[name] = path

        step = 3.4
        y = plot.top()
        while y <= plot.bottom():
            x = plot.left()
            while x <= plot.right():
                point = QPointF(x, y)
                inside = any(path.contains(point) for path in paths.values())
                if inside:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(qcolor(CYAN, 155))
                    painter.drawEllipse(point, 0.85, 0.85)
                x += step
            y += step

        # Costas resaltadas y siluetas para legibilidad.
        for name, path in paths.items():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(qcolor(CYAN, 105), 0.9))
            painter.drawPath(path)

        # Islas menores: puntos agrupados, sin inventar nodos.
        for lon, lat in (
            (-3, 53), (-19, 65), (12, 42), (14, 37), (25, 35),
            (79, 7), (81, 7), (98, 8), (103, 1), (107, -6), (112, -7),
            (118, 15), (122, 12), (125, 9), (136, -4), (140, -5),
            (147, -6), (152, -9), (160, -9), (172, -42), (176, -38),
            (144, -42), (146, -41), (-77, 21), (-72, 19), (-60, 15),
        ):
            point = self._project(lon, lat, plot)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(qcolor(CYAN, 150))
            painter.drawEllipse(point, 1.0, 1.0)
        painter.setClipping(False)

        # Nodo local honesto: aproximado, nunca una ubicación medida.
        node = self._project(*LOCAL_NODE, plot)
        painter.setPen(QPen(qcolor(GREEN, 190), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(node, 5.5, 5.5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(qcolor(GREEN))
        painter.drawEllipse(node, 2.4, 2.4)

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
        if not self._reduced:
            radius = 3.0 + self._phase * 9.0
            alpha = int(110 * (1.0 - self._phase))
            painter.setPen(QPen(qcolor(GREEN, alpha), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(node, radius, radius)

        painter.setFont(font(7))
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(10, 2, self.width() - 20, 16),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         "DOT-MATRIX · COSTAS LOCALES")
        painter.setPen(qcolor(GREEN))
        painter.drawText(QRectF(10, self.height() - 17, 150, 16),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         "● AURORA · FICTICIO")
        painter.setPen(qcolor(RED))
        painter.drawText(QRectF(self.width() - 170, self.height() - 17, 160, 16),
                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         "REMOTOS: NO CONFIG.")
