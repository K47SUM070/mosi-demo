"""Barra superior compacta de MOSI 3.1 con selector de modo."""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (
    QAbstractButton, QHBoxLayout, QLabel, QSizePolicy, QWidget,
)

from ui3.theme import (
    AMBER, BG, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED, PANEL,
    RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font, qcolor,
)
from ui3.widgets.common import draw_icon
from ui3.widgets.pixel_text import draw_pixel_text

MODES = (
    ("classic", "CLASSIC"),
    ("workspace", "WORKSPACE"),
    ("command", "COMMAND"),
)


class WindowButton(QAbstractButton):
    def __init__(self, icon: str, danger: bool = False, parent=None):
        super().__init__(parent)
        self.icon_name = icon
        self.danger = danger
        self.setFixedSize(32, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip({"minimize": "Minimizar", "maximize": "Maximizar",
                         "close": "Cerrar"}.get(icon, icon))
        self._hover = False

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect()).adjusted(2, 1, -2, -1)
        if self._hover:
            painter.setPen(QPen(qcolor(RED if self.danger else RED_DARK), 1))
            painter.setBrush(qcolor(RED_DARK if self.danger else PANEL))
            painter.drawRect(rect)
        draw_icon(painter, self.icon_name,
                  QRectF(rect.center().x() - 6, rect.center().y() - 6, 12, 12),
                  WHITE if self._hover else MUTED, 1.3)


class ModeSelector(QWidget):
    mode_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mode = "workspace"
        self._hover = -1
        self.setMouseTracking(True)
        self.setFixedSize(268, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Cambiar modo: Ctrl+1 Classic · Ctrl+2 Workspace · "
                        "Ctrl+3 Command Center")
        self._rects = []

    def set_mode(self, mode: str) -> None:
        if mode != self._mode:
            self._mode = mode
            self.update()

    def mode(self) -> str:
        return self._mode

    def _layout(self):
        self._rects = []
        width = (self.width() - 4) / len(MODES)
        for index, _ in enumerate(MODES):
            self._rects.append(QRectF(2 + index * width, 2, width, 22))
        return self._rects

    def _index_at(self, pos) -> int:
        for index, rect in enumerate(self._layout()):
            if rect.contains(QPointF(pos)):
                return index
        return -1

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        hover = self._index_at(event.position())
        if hover != self._hover:
            self._hover = hover
            self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = -1
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        index = self._index_at(event.position())
        if 0 <= index < len(MODES):
            key = MODES[index][0]
            if key != self._mode:
                self._mode = key
                self.update()
                self.mode_changed.emit(key)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(BG))
        painter.drawRect(rect)
        for index, (key, label) in enumerate(MODES):
            box = self._layout()[index]
            active = key == self._mode
            if active:
                painter.setPen(QPen(qcolor(RED), 1))
                painter.setBrush(qcolor(RED_DARK))
                painter.drawRect(box)
            elif index == self._hover:
                painter.setPen(QPen(qcolor(BORDER), 1))
                painter.setBrush(qcolor(PANEL))
                painter.drawRect(box)
            painter.setFont(font(7, bold=active))
            painter.setPen(qcolor(WHITE if active else MUTED))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, label)


class BrandWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self.setMinimumWidth(236)
        self.setMaximumWidth(252)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        pixel = 3.0
        draw_pixel_text(painter, "MOSI", 2, 7, pixel, RED)
        text_font = font(12, bold=True)
        painter.setFont(text_font)
        painter.setPen(qcolor(WHITE))
        painter.drawText(QRectF(80, 4, 168, 18),
                         Qt.AlignmentFlag.AlignLeft |
                         Qt.AlignmentFlag.AlignVCenter, "ASSIST 3.1")
        small = font(6)
        small.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
        painter.setFont(small)
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(81, 25, 170, 10),
                         Qt.AlignmentFlag.AlignLeft,
                         "UNIVERSAL INTELLIGENCE")
        painter.setPen(QPen(qcolor(RED, 160), 1))
        painter.drawLine(QPointF(2, 39), QPointF(244, 39))


class InfoChip(QWidget):
    def __init__(self, text: str = "", color: str = MUTED, dot: bool = False,
                 parent=None):
        super().__init__(parent)
        self.text = text
        self.color = color
        self.dot = dot
        self.setFixedHeight(22)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def set_text(self, text: str, color: str | None = None) -> None:
        self.text = text
        if color:
            self.color = color
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        width = QFontMetrics(font(7)).horizontalAdvance(self.text) + 24
        return QSize(width, 22)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        x = 2
        if self.dot:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(qcolor(self.color))
            painter.drawEllipse(QRectF(2, 8, 6, 6))
            x = 13
        painter.setFont(font(7))
        painter.setPen(qcolor(self.color))
        painter.drawText(QRectF(x, 0, self.width() - x, self.height()),
                         Qt.AlignmentFlag.AlignVCenter, self.text)


class TitleBar(QWidget):
    mode_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(44)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(8)

        self.brand = BrandWidget(self)
        layout.addWidget(self.brand)
        layout.addSpacing(4)

        self.mode_selector = ModeSelector(self)
        self.mode_selector.mode_changed.connect(self.mode_changed.emit)
        layout.addWidget(self.mode_selector)

        layout.addStretch(1)
        self.local = InfoChip("LOCAL", GREEN, True, self)
        self.motor = InfoChip("OFFLINE", AMBER, True, self)
        layout.addWidget(self.local)
        layout.addWidget(self.motor)

        self.kernel = InfoChip("", MUTED, False, self)
        self.date = InfoChip("", MUTED, False, self)
        self.clock = InfoChip("", WHITE, False, self)
        layout.addWidget(self.kernel)
        layout.addWidget(self.date)
        layout.addWidget(self.clock)

        self.minimize = WindowButton("minimize", parent=self)
        self.maximize = WindowButton("maximize", parent=self)
        self.close = WindowButton("close", danger=True, parent=self)
        for button in (self.minimize, self.maximize, self.close):
            layout.addWidget(button)
        self.minimize.clicked.connect(lambda: self.window().showMinimized())
        self.maximize.clicked.connect(self._toggle_max)
        self.close.clicked.connect(lambda: self.window().close())

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh_clock)
        self._timer.start(1000)
        self.refresh_clock()

    def set_mode(self, mode: str) -> None:
        self.mode_selector.set_mode(mode)

    def _toggle_max(self) -> None:
        window = self.window()
        if hasattr(window, "toggle_geometry"):
            window.toggle_geometry()

    def refresh_clock(self) -> None:
        now = datetime.now().astimezone()
        offset = now.strftime("%z")
        offset = f"UTC{offset[:3]}" if offset else "local"
        self.clock.set_text(f"{now:%H:%M:%S} ({offset})")
        self.date.set_text(f"{now:%d} {_month(now.month)} {now.year}")

    def set_system(self, kernel: str) -> None:
        self.kernel.set_text(kernel)

    def set_engine(self, connected: bool = False) -> None:
        if connected:
            self.motor.set_text("MOTOR: CONECTADO", GREEN)
        else:
            self.motor.set_text("OFFLINE", AMBER)

    def set_local(self, ok: bool) -> None:
        self.local.set_text("LOCAL OK" if ok else "LOCAL: REVISAR",
                            GREEN if ok else RED)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), qcolor(BG))
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        painter.setPen(QPen(qcolor(RED, 170), 1))
        painter.drawLine(0, self.height() - 2, 300, self.height() - 2)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None and hasattr(handle, "startSystemMove"):
                handle.startSystemMove()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_max()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


def _month(number: int) -> str:
    return ("Ene", "Feb", "Mar", "Abr", "May", "Jun",
            "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")[number - 1]
