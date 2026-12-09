"""Menú lateral de MOSI 3.0."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QLinearGradient, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QButtonGroup, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget,
)

from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, CYAN_DIM, DIM, GREEN,
    MUTED, PANEL, PANEL_ALT, RED, RED_BRIGHT, RED_DARK, TEXT, WHITE,
    font, qcolor,
)
from ui3.widgets.common import NavButton, draw_icon

NAV_ITEMS = [
    ("inicio", "INICIO", "home"),
    ("terminal", "TERMINAL", "terminal"),
    ("modelos", "MODELOS IA", "chip"),
    ("especialistas", "ESPECIALISTAS", "users"),
    ("encomiendas", "ENCOMIENDAS", "mail"),
    ("memoria", "MEMORIA", "memory"),
    ("knowledge", "KNOWLEDGE", "book"),
    ("herramientas", "HERRAMIENTAS", "tools"),
    ("red", "RED / SOC", "globe"),
    ("hardware", "HARDWARE", "cpu"),
    ("disco", "DISCO / STORAGE", "disk"),
    ("logs", "LOGS", "logs"),
    ("editor", "EDITOR", "editor"),
    ("config", "CONFIGURACIÓN", "settings"),
]


class ActivityBars(QWidget):
    """Barras reales de actividad de CPU, no un ecualizador decorativo."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.value = 0.0
        self.setFixedHeight(18)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_value(self, value: float) -> None:
        self.value = max(0.0, min(100.0, float(value)))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        count = max(12, self.width() // 6)
        active = int(count * self.value / 100.0)
        for index in range(count):
            h = 4 + int(14 * ((index % 7) + 1) / 7)
            x = index * (self.width() / count)
            y = self.height() - h
            if index <= active:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(qcolor(RED_BRIGHT if index > count * .75 else RED))
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(qcolor("#24090c"))
            painter.drawRect(QRectF(x, y, max(2, self.width() / count - 2), h))


class GlobalStatus(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.overall = "DEMOSTRACIÓN LOCAL"
        self.detail = "CATÁLOGO AURORA · OFFLINE"
        self.thermal = "TÉRMICO —"
        self.color = AMBER
        self.setFixedHeight(62)

    def set_status(self, overall: str, detail: str, thermal: str, color: str) -> None:
        signature = (overall, detail, thermal, color)
        if getattr(self, "_sig", None) == signature:
            return
        self._sig = signature
        self.overall = overall
        self.detail = detail
        self.thermal = thermal
        self.color = color
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPolygonF([
            rect.topLeft(), rect.topRight(),
            rect.bottomRight(), rect.bottomLeft(),
        ])
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(BG_DEEP, 210))
        painter.drawRect(rect)
        painter.setFont(font(7, bold=True))
        painter.setPen(qcolor(RED))
        painter.drawText(QRectF(8, 3, self.width() - 16, 12),
                         Qt.AlignmentFlag.AlignLeft, "ESTADO GLOBAL")
        painter.setPen(QPen(qcolor(RED, 110), 1))
        painter.drawLine(8, 16, self.width() - 8, 16)

        painter.setPen(QPen(qcolor(self.color), 1.2))
        painter.setBrush(qcolor(self.color))
        painter.drawEllipse(QRectF(8, 23, 6, 6))
        painter.setFont(font(7, bold=True))
        painter.setPen(qcolor(self.color))
        painter.drawText(QRectF(18, 18, self.width() - 24, 14),
                         Qt.AlignmentFlag.AlignVCenter, self.overall[:26])
        painter.setFont(font(6))
        painter.setPen(qcolor(TEXT))
        painter.drawText(QRectF(8, 33, self.width() - 16, 12),
                         Qt.AlignmentFlag.AlignLeft, self.thermal[:34])
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(8, 45, self.width() - 16, 12),
                         Qt.AlignmentFlag.AlignLeft, self.detail[:38])


class Sidebar(QWidget):
    navigate = pyqtSignal(str)
    collapsed_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._collapsed = False
        self._active = "inicio"
        self.setFixedWidth(188)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(5, 4, 5, 4)
        outer.setSpacing(3)

        header = QWidget(self)
        header.setFixedHeight(54)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(2, 2, 2, 2)
        header_layout.setSpacing(6)
        self.brand = _SidebarBrand(header)
        header_layout.addWidget(self.brand, 1)
        self.collapse_button = _CollapseButton(header)
        self.collapse_button.clicked.connect(self.toggle_collapsed)
        header_layout.addWidget(self.collapse_button, 0, Qt.AlignmentFlag.AlignTop)
        outer.addWidget(header)

        self.activity = ActivityBars(self)
        outer.addWidget(self.activity)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[str, NavButton] = {}
        for key, label, icon in NAV_ITEMS:
            button = NavButton(key, label, icon, self)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.setAccessibleName(label)
            button.clicked.connect(lambda checked=False, k=key: self._on_nav(k))
            self.group.addButton(button)
            self.buttons[key] = button
            outer.addWidget(button)

        self.note = _SidebarNote(self)
        outer.addWidget(self.note)
        outer.addStretch(1)
        self.status = GlobalStatus(self)
        outer.addWidget(self.status)
        self._select("inicio")

    def _on_nav(self, key: str) -> None:
        self._active = key
        self.navigate.emit(key)

    def _select(self, key: str) -> None:
        button = self.buttons.get(key)
        if button is not None:
            button.setChecked(True)
            self._active = key

    def set_active(self, key: str) -> None:
        if key in self.buttons:
            self._select(key)

    def toggle_collapsed(self) -> None:
        self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = bool(collapsed)
        self.setFixedWidth(52 if collapsed else 188)
        self.brand.set_collapsed(collapsed)
        self.collapse_button.set_collapsed(collapsed)
        for button in self.buttons.values():
            button.set_collapsed(collapsed)
        self.status.setVisible(not collapsed)
        self.activity.setVisible(not collapsed)
        self.note.setVisible(not collapsed)
        self.collapsed_changed.emit(collapsed)

    def set_activity(self, cpu: float) -> None:
        self.activity.set_value(cpu)

    def set_status(self, overall: str, detail: str, thermal: str, color: str) -> None:
        self.status.set_status(overall, detail, thermal, color)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        keys = [item[0] for item in NAV_ITEMS]
        try:
            index = keys.index(self._active)
        except ValueError:
            index = 0
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Right):
            self._on_nav(keys[(index + 1) % len(keys)])
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Left):
            self._on_nav(keys[(index - 1) % len(keys)])
            event.accept()
            return
        super().keyPressEvent(event)


class _SidebarBrand(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.collapsed = False
        self.setMinimumWidth(90)

    def set_collapsed(self, collapsed: bool) -> None:
        self.collapsed = collapsed
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self.collapsed:
            painter.setPen(QPen(qcolor(RED_BRIGHT), 1.2))
            painter.setBrush(qcolor(RED_DARK))
            painter.drawPolygon(QPolygonF([
                QRectF(14, 12, 32, 32).topLeft(),
                QRectF(14, 12, 32, 32).topRight(),
                QRectF(14, 12, 32, 32).bottomRight(),
                QRectF(14, 12, 32, 32).bottomLeft(),
            ]))
            painter.setPen(QPen(qcolor(CYAN), 1.2))
            painter.drawEllipse(QRectF(24, 22, 12, 12))
            return
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(PANEL_ALT, 160))
        painter.drawRoundedRect(QRectF(0, 0, self.width() - 4, 54), 3, 3)
        painter.setPen(QPen(qcolor(RED_BRIGHT), 1.2))
        painter.setBrush(qcolor(RED_DARK, 220))
        painter.drawPolygon(QPolygonF([
            QRectF(8, 8, 36, 36).topLeft(),
            QRectF(8, 8, 36, 36).topRight(),
            QRectF(8, 8, 36, 36).bottomRight(),
            QRectF(8, 8, 36, 36).bottomLeft(),
        ]))
        painter.setPen(QPen(qcolor(CYAN), 1.2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QRectF(19, 19, 14, 14))
        painter.drawLine(12, 26, 40, 26)
        painter.setFont(font(12, bold=True))
        painter.setPen(qcolor(WHITE))
        painter.drawText(50, 24, "MOSI")
        painter.setFont(font(7, bold=True))
        painter.setPen(qcolor(RED))
        painter.drawText(50, 38, "3.1 CLASSIC")
        painter.setFont(font(6))
        painter.setPen(qcolor(MUTED))
        painter.drawText(50, 48, "UNIV. INTELLIGENCE")


class _CollapseButton(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.collapsed = False
        self.setFixedSize(22, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hover = False

    def set_collapsed(self, collapsed: bool) -> None:
        self.collapsed = collapsed
        self.update()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._hover:
            painter.setPen(QPen(qcolor(CYAN_DIM), 1))
            painter.setBrush(qcolor(PANEL))
            painter.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        draw_icon(painter, "expand" if self.collapsed else "collapse",
                  QRectF(4, 4, 14, 14), CYAN if self._hover else MUTED, 1.3)


class _SidebarNote(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(42)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER_SOFT), 1))
        painter.setBrush(qcolor("#02090e", 190))
        painter.drawRect(rect)
        painter.setFont(font(6, bold=True))
        painter.setPen(qcolor(RED))
        painter.drawText(QRectF(8, 4, self.width() - 16, 11),
                         Qt.AlignmentFlag.AlignLeft, "CLASSIC · DEMO EDITION")
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(8, 16, self.width() - 16, 10),
                         Qt.AlignmentFlag.AlignLeft, "CTRL+ENTER · ENVIAR")
        painter.setPen(qcolor(DIM))
        painter.drawText(QRectF(8, 27, self.width() - 16, 10),
                         Qt.AlignmentFlag.AlignLeft, "/AYUDA · COMANDOS")
