"""Widgets base y utilidades de dibujo de MOSI 3.0."""

from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QBrush, QColor, QFontMetrics, QLinearGradient, QPainter,
    QPainterPath, QPen, QPolygonF,
)
from PyQt6.QtWidgets import (
    QAbstractButton, QFrame, QHBoxLayout, QLabel, QSizePolicy,
    QToolButton, QVBoxLayout, QWidget,
)

from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, CYAN_DIM,
    CYAN_FAINT, DIM, GREEN, MUTED, PANEL, PANEL_ALT, PANEL_HI,
    RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font, qcolor,
)


def chamfer_path(rect: QRectF, cut: float = 8.0) -> QPainterPath:
    path = QPainterPath()
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    cut = min(cut, w / 3, h / 3)
    path.moveTo(x + cut, y)
    path.lineTo(x + w, y)
    path.lineTo(x + w, y + h - cut)
    path.lineTo(x + w - cut, y + h)
    path.lineTo(x, y + h)
    path.lineTo(x, y + cut)
    path.closeSubpath()
    return path


def draw_panel(painter: QPainter, rect: QRectF, fill: str = PANEL,
               border: str = BORDER, cut: float = 8.0,
               accent: str | None = None) -> None:
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(qcolor(fill)))
    painter.drawPath(chamfer_path(rect, cut))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(qcolor(border), 1))
    painter.drawPath(chamfer_path(rect.adjusted(0.5, 0.5, -0.5, -0.5), cut))
    if accent:
        painter.setPen(QPen(qcolor(accent, 185), 1.4))
        painter.drawLine(QPointF(rect.x() + cut, rect.y() + 1),
                         QPointF(rect.x() + rect.width() - cut, rect.y() + 1))


def draw_icon(painter: QPainter, name: str, rect: QRectF,
              color: str = CYAN, width: float = 1.5) -> None:
    """Iconos lineales dibujados localmente; no dependen de fuentes de iconos."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(qcolor(color), width, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    cx, cy = x + w / 2, y + h / 2

    if name == "home":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .12, y + h * .48), QPointF(cx, y + h * .12),
            QPointF(x + w * .88, y + h * .48),
        ]))
        painter.drawRect(QRectF(x + w * .23, y + h * .45, w * .54, h * .42))
        painter.drawLine(QPointF(cx, y + h * .66), QPointF(cx, y + h * .87))
    elif name == "terminal":
        painter.drawRect(QRectF(x + w * .08, y + h * .16, w * .84, h * .68))
        painter.drawLine(QPointF(x + w * .24, y + h * .38), QPointF(x + w * .40, y + h * .50))
        painter.drawLine(QPointF(x + w * .40, y + h * .50), QPointF(x + w * .24, y + h * .62))
        painter.drawLine(QPointF(x + w * .50, y + h * .64), QPointF(x + w * .72, y + h * .64))
    elif name == "chip":
        painter.drawRect(QRectF(x + w * .26, y + h * .26, w * .48, h * .48))
        for i in (0.18, 0.38, 0.62, 0.82):
            painter.drawLine(QPointF(x + w * i, y + h * .08), QPointF(x + w * i, y + h * .24))
            painter.drawLine(QPointF(x + w * i, y + h * .76), QPointF(x + w * i, y + h * .92))
            painter.drawLine(QPointF(x + w * .08, y + h * i), QPointF(x + w * .24, y + h * i))
            painter.drawLine(QPointF(x + w * .76, y + h * i), QPointF(x + w * .92, y + h * i))
    elif name == "users":
        painter.drawEllipse(QRectF(x + w * .34, y + h * .18, w * .28, h * .28))
        painter.drawArc(QRectF(x + w * .18, y + h * .48, w * .58, h * .46), 0, 180 * 16)
        painter.drawEllipse(QRectF(x + w * .08, y + h * .30, w * .18, h * .18))
        painter.drawArc(QRectF(x + w * .02, y + h * .52, w * .32, h * .30), 15 * 16, 150 * 16)
    elif name == "mail":
        painter.drawRect(QRectF(x + w * .10, y + h * .22, w * .80, h * .56))
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .12, y + h * .25), QPointF(cx, y + h * .55),
            QPointF(x + w * .88, y + h * .25),
        ]))
    elif name == "memory":
        painter.drawRect(QRectF(x + w * .10, y + h * .22, w * .80, h * .56))
        for i in (0.25, 0.45, 0.65, 0.85):
            painter.drawLine(QPointF(x + w * i, y + h * .34), QPointF(x + w * i, y + h * .66))
        painter.drawLine(QPointF(x + w * .24, y + h * .10), QPointF(x + w * .24, y + h * .22))
        painter.drawLine(QPointF(x + w * .76, y + h * .78), QPointF(x + w * .76, y + h * .90))
    elif name == "book":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .14, y + h * .16), QPointF(x + w * .46, y + h * .16),
            QPointF(x + w * .46, y + h * .84), QPointF(x + w * .14, y + h * .84),
            QPointF(x + w * .14, y + h * .16),
        ]))
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .54, y + h * .16), QPointF(x + w * .86, y + h * .16),
            QPointF(x + w * .86, y + h * .84), QPointF(x + w * .54, y + h * .84),
        ]))
    elif name == "tools":
        painter.drawLine(QPointF(x + w * .24, y + h * .76), QPointF(x + w * .62, y + h * .38))
        painter.drawLine(QPointF(x + w * .55, y + h * .24), QPointF(x + w * .76, y + h * .45))
        painter.drawLine(QPointF(x + w * .16, y + h * .84), QPointF(x + w * .28, y + h * .72))
        painter.drawEllipse(QRectF(x + w * .64, y + h * .12, w * .20, h * .20))
    elif name == "globe":
        painter.drawEllipse(QRectF(x + w * .12, y + h * .12, w * .76, h * .76))
        painter.drawEllipse(QRectF(x + w * .35, y + h * .12, w * .30, h * .76))
        painter.drawLine(QPointF(x + w * .14, cy), QPointF(x + w * .86, cy))
        painter.drawArc(QRectF(x + w * .12, y + h * .28, w * .76, h * .44), 0, 180 * 16)
    elif name == "cpu":
        painter.drawRect(QRectF(x + w * .16, y + h * .16, w * .68, h * .68))
        painter.drawRect(QRectF(x + w * .32, y + h * .32, w * .36, h * .36))
    elif name == "disk":
        painter.drawEllipse(QRectF(x + w * .14, y + h * .18, w * .72, h * .28))
        painter.drawLine(QPointF(x + w * .14, y + h * .32), QPointF(x + w * .14, y + h * .72))
        painter.drawLine(QPointF(x + w * .86, y + h * .32), QPointF(x + w * .86, y + h * .72))
        painter.drawArc(QRectF(x + w * .14, y + h * .58, w * .72, h * .28), 180 * 16, 180 * 16)
    elif name == "logs":
        painter.drawRect(QRectF(x + w * .16, y + h * .10, w * .68, h * .80))
        for yy in (0.28, 0.42, 0.56, 0.70):
            painter.drawLine(QPointF(x + w * .28, y + h * yy), QPointF(x + w * .72, y + h * yy))
    elif name == "editor":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .18, y + h * .76), QPointF(x + w * .24, y + h * .52),
            QPointF(x + w * .64, y + h * .12), QPointF(x + w * .84, y + h * .32),
            QPointF(x + w * .44, y + h * .72), QPointF(x + w * .18, y + h * .76),
        ]))
    elif name == "settings":
        painter.drawEllipse(QRectF(x + w * .34, y + h * .34, w * .32, h * .32))
        painter.drawEllipse(QRectF(x + w * .12, y + h * .12, w * .76, h * .76))
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            painter.drawLine(
                QPointF(cx + math.cos(rad) * w * .38, cy + math.sin(rad) * h * .38),
                QPointF(cx + math.cos(rad) * w * .48, cy + math.sin(rad) * h * .48),
            )
    elif name == "shield":
        painter.drawPolyline(QPolygonF([
            QPointF(cx, y + h * .10), QPointF(x + w * .82, y + h * .22),
            QPointF(x + w * .74, y + h * .66), QPointF(cx, y + h * .90),
            QPointF(x + w * .26, y + h * .66), QPointF(x + w * .18, y + h * .22),
            QPointF(cx, y + h * .10),
        ]))
    elif name == "folder":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .10, y + h * .28), QPointF(x + w * .42, y + h * .28),
            QPointF(x + w * .50, y + h * .38), QPointF(x + w * .90, y + h * .38),
            QPointF(x + w * .90, y + h * .80), QPointF(x + w * .10, y + h * .80),
            QPointF(x + w * .10, y + h * .28),
        ]))
    elif name == "doc":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .22, y + h * .10), QPointF(x + w * .62, y + h * .10),
            QPointF(x + w * .80, y + h * .30), QPointF(x + w * .80, y + h * .90),
            QPointF(x + w * .22, y + h * .90), QPointF(x + w * .22, y + h * .10),
        ]))
        painter.drawLine(QPointF(x + w * .32, y + h * .46), QPointF(x + w * .68, y + h * .46))
        painter.drawLine(QPointF(x + w * .32, y + h * .60), QPointF(x + w * .68, y + h * .60))
    elif name == "paperclip":
        painter.drawArc(QRectF(x + w * .30, y + h * .10, w * .34, h * .70), 20 * 16, 300 * 16)
        painter.drawLine(QPointF(x + w * .42, y + h * .28), QPointF(x + w * .42, y + h * .74))
    elif name == "braces":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .38, y + h * .16), QPointF(x + w * .22, y + h * .28),
            QPointF(x + w * .22, y + h * .44), QPointF(x + w * .12, y + h * .50),
            QPointF(x + w * .22, y + h * .56), QPointF(x + w * .22, y + h * .72),
            QPointF(x + w * .38, y + h * .84),
        ]))
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .62, y + h * .16), QPointF(x + w * .78, y + h * .28),
            QPointF(x + w * .78, y + h * .44), QPointF(x + w * .88, y + h * .50),
            QPointF(x + w * .78, y + h * .56), QPointF(x + w * .78, y + h * .72),
            QPointF(x + w * .62, y + h * .84),
        ]))
    elif name == "send":
        painter.drawPolygon(QPolygonF([
            QPointF(x + w * .10, y + h * .50), QPointF(x + w * .88, y + h * .12),
            QPointF(x + w * .62, y + h * .88), QPointF(x + w * .46, y + h * .56),
            QPointF(x + w * .10, y + h * .50),
        ]))
    elif name == "menu":
        for yy in (0.28, 0.50, 0.72):
            painter.drawLine(QPointF(x + w * .16, y + h * yy), QPointF(x + w * .84, y + h * yy))
    elif name == "collapse":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .62, y + h * .20), QPointF(x + w * .36, y + h * .50),
            QPointF(x + w * .62, y + h * .80),
        ]))
    elif name == "expand":
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .38, y + h * .20), QPointF(x + w * .64, y + h * .50),
            QPointF(x + w * .38, y + h * .80),
        ]))
    elif name == "close":
        painter.drawLine(QPointF(x + w * .22, y + h * .22), QPointF(x + w * .78, y + h * .78))
        painter.drawLine(QPointF(x + w * .78, y + h * .22), QPointF(x + w * .22, y + h * .78))
    elif name == "minimize":
        painter.drawLine(QPointF(x + w * .22, y + h * .60), QPointF(x + w * .78, y + h * .60))
    elif name == "maximize":
        painter.drawRect(QRectF(x + w * .22, y + h * .22, w * .56, h * .56))
    elif name == "arrow":
        painter.drawLine(QPointF(x + w * .14, y + h * .50), QPointF(x + w * .84, y + h * .50))
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .62, y + h * .28), QPointF(x + w * .86, y + h * .50),
            QPointF(x + w * .62, y + h * .72),
        ]))
    elif name == "refresh":
        painter.drawArc(QRectF(x + w * .16, y + h * .16, w * .68, h * .68), 30 * 16, 280 * 16)
        painter.drawPolyline(QPolygonF([
            QPointF(x + w * .64, y + h * .12), QPointF(x + w * .86, y + h * .22),
            QPointF(x + w * .76, y + h * .42),
        ]))
    painter.restore()


class TechPanel(QFrame):
    """Panel con esquinas cortadas y título técnico."""

    def __init__(self, title: str = "", accent: str = CYAN,
                 parent=None, cut: float = 8.0):
        super().__init__(parent)
        self._title = title
        self._accent = accent
        self._cut = cut
        self._badge = ""
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.body = QWidget(self)
        self.body.setStyleSheet("background: transparent;")
        self.layout = QVBoxLayout(self)
        margins = (10, 27 if title else 10, 10, 9)
        self.layout.setContentsMargins(*margins)
        self.layout.setSpacing(6)
        self.layout.addWidget(self.body)
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(5)

    def set_title(self, title: str) -> None:
        if title != self._title:
            self._title = title
            self.layout.setContentsMargins(
                10, 27 if title else 10, 10, 9
            )
            self.update()

    def set_badge(self, text: str) -> None:
        self._badge = text
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        draw_panel(painter, rect, PANEL, BORDER, self._cut, self._accent)
        if self._title:
            painter.setFont(font(9, bold=True))
            painter.setPen(qcolor(RED_BRIGHT if self._accent == RED else CYAN))
            painter.drawText(
                QRectF(12, 4, self.width() - (90 if self._badge else 24), 20),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                self._title,
            )
            painter.setPen(QPen(qcolor(BORDER), 1))
            painter.drawLine(QPointF(12, 25), QPointF(self.width() - 10, 25))
            if self._badge:
                painter.setFont(font(8))
                painter.setPen(qcolor(MUTED))
                painter.drawText(
                    QRectF(10, 4, self.width() - 20, 20),
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    self._badge,
                )


class NavButton(QAbstractButton):
    def __init__(self, key: str, label: str, icon: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.label = label
        self.icon_name = icon
        self.collapsed = False
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolTip(label)
        self._hover = False

    def set_collapsed(self, collapsed: bool) -> None:
        self.collapsed = collapsed
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(62 if self.collapsed else 196, 28)

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.isChecked():
            gradient = QLinearGradient(rect.left(), 0, rect.right(), 0)
            gradient.setColorAt(0.0, qcolor(RED_DARK, 245))
            gradient.setColorAt(0.55, qcolor("#26080b", 230))
            gradient.setColorAt(1.0, qcolor(PANEL, 200))
            painter.setPen(QPen(qcolor(RED, 210), 1))
            painter.setBrush(QBrush(gradient))
            painter.drawRect(rect)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(qcolor(RED_BRIGHT))
            painter.drawRect(QRectF(rect.left(), rect.top(), 2.5, rect.height()))
        elif self._hover:
            painter.setPen(QPen(qcolor(BORDER), 1))
            painter.setBrush(qcolor(PANEL_ALT, 210))
            painter.drawRect(rect)
        else:
            painter.setPen(QPen(qcolor(BORDER_SOFT, 120), 1))
            painter.setBrush(qcolor(BG_DEEP, 90))
            painter.drawRect(rect)

        if self.collapsed:
            icon_rect = QRectF(rect.center().x() - 8, rect.center().y() - 8, 16, 16)
        else:
            icon_rect = QRectF(rect.left() + 13, rect.center().y() - 8, 16, 16)
        color = WHITE if self.isChecked() else (CYAN if self._hover else MUTED)
        draw_icon(painter, self.icon_name, icon_rect, color, 1.4)

        if not self.collapsed:
            painter.setFont(font(9, bold=self.isChecked()))
            painter.setPen(qcolor(WHITE if self.isChecked() else TEXT))
            painter.drawText(
                QRectF(rect.left() + 38, rect.top(), rect.width() - 48, rect.height()),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                self.label,
            )
            painter.setPen(qcolor(RED_BRIGHT if self.isChecked() else DIM))
            painter.drawText(
                QRectF(rect.right() - 18, rect.top(), 10, rect.height()),
                Qt.AlignmentFlag.AlignCenter, "›",
            )


class LegendRow(QWidget):
    def __init__(self, label: str, status: str, color: str,
                 active: bool = True, parent=None):
        super().__init__(parent)
        self.label = label
        self.status = status
        self.color = color
        self.active = active
        self.setFixedHeight(20)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        y = self.height() / 2
        if self.active:
            painter.setPen(QPen(qcolor(self.color), 1.2))
            painter.setBrush(qcolor(self.color))
            painter.drawEllipse(QPointF(7, y), 3.2, 3.2)
        else:
            painter.setPen(QPen(qcolor(MUTED), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(7, y), 3.0, 3.0)
        painter.setFont(font(8, bold=self.active))
        painter.setPen(qcolor(WHITE if self.active else MUTED))
        painter.drawText(QRectF(16, 0, self.width() - 16, self.height()),
                         Qt.AlignmentFlag.AlignVCenter, self.label)
        painter.setFont(font(7))
        painter.setPen(qcolor(self.color if self.active else DIM))
        painter.drawText(QRectF(16, 0, self.width() - 16, self.height()),
                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         self.status)


class MetricRow(QWidget):
    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self.label = label
        self.value = "N/D"
        self.percent = 0.0
        self.color = CYAN
        self.setFixedHeight(23)

    def set_value(self, value: str, percent: float, color: str) -> None:
        self.value = value
        self.percent = max(0.0, min(100.0, percent))
        self.color = color
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setFont(font(8, bold=True))
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(0, 0, 48, self.height()),
                         Qt.AlignmentFlag.AlignVCenter, self.label)
        bar_x = 50
        bar_w = max(20, self.width() - 136)
        bar_rect = QRectF(bar_x, self.height() / 2 - 4, bar_w, 8)
        painter.setPen(QPen(qcolor(BORDER_SOFT), 1))
        painter.setBrush(qcolor(BG_DEEP))
        painter.drawRect(bar_rect)
        fill = QRectF(bar_rect.x() + 1, bar_rect.y() + 1,
                      (bar_rect.width() - 2) * self.percent / 100.0,
                      bar_rect.height() - 2)
        if fill.width() > 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(qcolor(self.color, 220))
            painter.drawRect(fill)
        painter.setFont(font(8))
        painter.setPen(qcolor(WHITE))
        painter.drawText(QRectF(self.width() - 82, 0, 82, self.height()),
                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         self.value)


class Sparkline(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.cpu: list[float] = []
        self.temp: list[float] = []
        self.setMinimumHeight(42)
        self.setMaximumHeight(50)

    def set_data(self, cpu: list[float], temp: list[float]) -> None:
        self.cpu = list(cpu[-60:])
        self.temp = list(temp[-60:])
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(0, 2, self.width(), self.height() - 4)
        painter.setPen(QPen(qcolor(BORDER_SOFT), 1))
        painter.setBrush(qcolor(BG_DEEP, 130))
        painter.drawRect(rect)
        for i in range(1, 4):
            y = rect.top() + rect.height() * i / 4
            painter.setPen(QPen(qcolor(BORDER_SOFT, 120), 1, Qt.PenStyle.DotLine))
            painter.drawLine(QPointF(rect.left() + 2, y), QPointF(rect.right() - 2, y))
        if len(self.cpu) < 2:
            painter.setFont(font(7))
            painter.setPen(qcolor(DIM))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "recopilando telemetría…")
            return
        self._line(painter, rect, self.cpu, 0.0, 100.0, CYAN)
        if len(self.temp) >= 2:
            self._line(painter, rect, self.temp, 30.0, 100.0, RED_BRIGHT)

    @staticmethod
    def _line(painter, rect, values, low, high, color):
        step = rect.width() / max(1, len(values) - 1)
        path = QPainterPath()
        for index, value in enumerate(values):
            ratio = (value - low) / max(1.0, high - low)
            ratio = max(0.0, min(1.0, ratio))
            point = QPointF(rect.left() + index * step,
                            rect.bottom() - ratio * (rect.height() - 4) - 2)
            if index == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(qcolor(color), 1.5))
        painter.drawPath(path)


class QuickTile(QAbstractButton):
    clicked_page = pyqtSignal(str)

    def __init__(self, page: str, label: str, icon: str, parent=None):
        super().__init__(parent)
        self.page = page
        self.label = label
        self.icon_name = icon
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(62)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._hover = False
        self.clicked.connect(lambda: self.clicked_page.emit(self.page))

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        draw_panel(painter, rect, PANEL_ALT if self._hover else BG_DEEP,
                   CYAN_DIM if self._hover else BORDER, 5,
                   RED if self._hover else None)
        draw_icon(painter, self.icon_name, QRectF(9, 10, 17, 17),
                  CYAN if self._hover else CYAN_DIM, 1.3)
        painter.setFont(font(7))
        painter.setPen(qcolor(TEXT if self._hover else MUTED))
        painter.drawText(QRectF(6, 32, self.width() - 12, 24),
                         Qt.AlignmentFlag.AlignCenter, self.label)


class CollapsibleSection(QWidget):
    toggled = pyqtSignal(bool)

    def __init__(self, title: str, content: QWidget, expanded: bool = True,
                 parent=None):
        super().__init__(parent)
        self.title = title
        self.content = content
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        self.header = QToolButton(self)
        self.header.setCheckable(True)
        self.header.setChecked(expanded)
        self.header.setText(("▾ " if expanded else "▸ ") + title)
        self.header.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header.setStyleSheet(
            f"QToolButton {{ background: {PANEL_ALT}; border: 1px solid {BORDER_SOFT};"
            f" color: {CYAN}; text-align: left; padding: 3px 8px;"
            f" font-family: 'DejaVu Sans Mono'; font-size: 8pt; font-weight: bold; }}"
            f"QToolButton:hover {{ border-color: {CYAN_DIM}; color: {WHITE}; }}"
        )
        layout.addWidget(self.header)
        layout.addWidget(content)
        self.content.setVisible(expanded)
        self.header.toggled.connect(self._toggle)

    def _toggle(self, checked: bool) -> None:
        self.header.setText(("▾ " if checked else "▸ ") + self.title)
        self.content.setVisible(checked)
        self.toggled.emit(checked)


class Badge(QLabel):
    def __init__(self, text: str, color: str = CYAN, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(
            f"QLabel {{ color: {color}; border: 1px solid {color};"
            f" padding: 1px 6px; font-family: 'DejaVu Sans Mono';"
            f" font-size: 7pt; background: {BG_DEEP}; }}"
        )


def hline() -> QFrame:
    line = QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet(f"background: {BORDER_SOFT};")
    return line


def label(text: str, color: str = TEXT, size: int = 8, bold: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setFont(font(size, bold=bold))
    widget.setStyleSheet(f"color: {color}; background: transparent;")
    return widget
