"""Menú lateral rediseñado MOSI 3.2 — colapsable, redimensionable, tooltips, navegación teclado."""

from __future__ import annotations

import os

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QCursor, QLinearGradient, QPainter, QPen, QPolygonF, QPixmap
from PyQt6.QtWidgets import (
    QAbstractButton, QButtonGroup, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, CYAN_DIM, DIM, GREEN,
    MUTED, PANEL, PANEL_ALT, RED, RED_BRIGHT, RED_DARK, TEXT, WHITE,
    font, qcolor,
)
from ui3.widgets.common import draw_icon
from ui3.version import VERSION, RELEASE_NAME


NAV_ITEMS = [
    ("inicio", "INICIO", "home"),
    ("terminal", "TERMINAL", "terminal"),
    ("debug", "CONTROL CENTER", "terminal"),
    ("help", "COMMAND REFERENCE", "book"),
    ("modelos", "MODELOS IA", "chip"),
    ("especialistas", "ESPECIALISTAS", "users"),
    ("misiones", "MISIONES", "mail"),
    ("memoria", "MEMORIA", "memory"),
    ("knowledge", "KNOWLEDGE", "book"),
    ("herramientas", "HERRAMIENTAS", "tools"),
    ("guardian", "GUARDIAN", "shield"),
    ("vault", "SECURE VAULT", "shield"),
    ("hardware", "HARDWARE", "cpu"),
    ("disco", "DISCO / STORAGE", "disk"),
    ("logs", "LOGS", "logs"),
    ("config", "CONFIGURACIÓN", "settings"),
]


class ActivityBars(QWidget):
    """Barras reales de actividad de CPU."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.value = 0.0
        self.setFixedHeight(18)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_value(self, value: float) -> None:
        self.value = max(0.0, min(100.0, float(value)))
        self.update()

    def paintEvent(self, event):  # noqa: N802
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
    """Estado global compacto."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.overall = "DEMOSTRACIÓN LOCAL"
        self.detail = "CATÁLOGO AURORA · OFFLINE"
        self.thermal = "TÉRMICO —"
        self.color = AMBER
        self.setFixedHeight(56)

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

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(BG_DEEP, 210))
        painter.drawRect(rect)
        painter.setPen(QPen(qcolor(RED, 110), 1))
        painter.drawLine(8, 16, self.width() - 8, 16)

        painter.setPen(QPen(qcolor(self.color), 1.2))
        painter.setBrush(qcolor(self.color))
        painter.drawEllipse(QRectF(8, 23, 6, 6))
        painter.setFont(font(7, bold=True))
        painter.setPen(qcolor(self.color))
        painter.drawText(QRectF(18, 18, self.width() - 24, 14),
                         Qt.AlignmentFlag.AlignVCenter, self.overall[:28])
        painter.setFont(font(6))
        painter.setPen(qcolor(TEXT))
        painter.drawText(QRectF(8, 33, self.width() - 16, 12),
                         Qt.AlignmentFlag.AlignLeft, self.thermal[:38])
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(8, 45, self.width() - 16, 12),
                         Qt.AlignmentFlag.AlignLeft, self.detail[:42])


class SidebarV2(QWidget):
    """Sidebar rediseñado: colapsable a iconos, redimensionable, tooltips, selección roja, teclado."""

    navigate = pyqtSignal(str)
    collapsed_changed = pyqtSignal(bool)
    width_changed = pyqtSignal(int)

    DEFAULT_WIDTH = 200
    COLLAPSED_WIDTH = 56
    MIN_WIDTH = 56
    MAX_WIDTH = 320

    def __init__(self, parent=None):
        super().__init__(parent)
        self._collapsed = False
        self._active = "inicio"
        self._drag_active = False
        self._drag_start_x = 0
        self._drag_start_width = self.DEFAULT_WIDTH
        self.resize(self.DEFAULT_WIDTH, self.height())
        self.setMinimumWidth(self.MIN_WIDTH)
        self.setMaximumWidth(self.MAX_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        self.setMinimumHeight(0)
        self.setMouseTracking(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(4)

        # Header con marca y botón colapsar
        header = QWidget(self)
        header.setFixedHeight(48)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(2, 2, 2, 2)
        header_layout.setSpacing(6)
        self.brand = _SidebarBrand(header)
        header_layout.addWidget(self.brand, 1)
        self.collapse_button = _CollapseButton(header)
        self.collapse_button.clicked.connect(self.toggle_collapsed)
        header_layout.addWidget(self.collapse_button, 0, Qt.AlignmentFlag.AlignTop)
        outer.addWidget(header)

        # Barras de actividad CPU
        self.activity = ActivityBars(self)
        outer.addWidget(self.activity)

        # Botones de navegación
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setMinimumSize(0, 0)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        nav_content = QWidget()
        nav_layout = QVBoxLayout(nav_content)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(3)
        self.scroll.setWidget(nav_content)
        outer.addWidget(self.scroll, 1)
        self.buttons: dict[str, NavButtonV2] = {}
        for key, label, icon in NAV_ITEMS:
            button = NavButtonV2(key, label, icon, self)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.setAccessibleName(label)
            button.clicked.connect(lambda checked=False, k=key: self._on_nav(k))
            self.group.addButton(button)
            self.buttons[key] = button
            nav_layout.addWidget(button)
        nav_layout.addStretch(1)

        # Nota inferior
        self.note = _SidebarNote(self)
        outer.addWidget(self.note)

        # Estado global
        self.status = GlobalStatus(self)
        outer.addWidget(self.status)

        self._select("inicio")

    def _on_nav(self, key: str) -> None:
        self._select(key)
        self.scroll.ensureWidgetVisible(self.buttons[key])
        self.navigate.emit(key)

    def _select(self, key: str) -> None:
        button = self.buttons.get(key)
        if button is not None and not getattr(self, '_selecting', False):
            self._selecting = True
            # Desconectar temporalmente la señal clicked
            try:
                button.clicked.disconnect()
            except TypeError:
                pass  # No estaba conectado
            button.setChecked(True)
            # Reconectar
            button.clicked.connect(lambda checked=False, k=key: self._on_nav(k))
            self._active = key
            self._selecting = False

    def set_active(self, key: str) -> None:
        if key in self.buttons:
            self._select(key)

    def toggle_collapsed(self) -> None:
        self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = bool(collapsed)
        new_width = self.COLLAPSED_WIDTH if collapsed else self.DEFAULT_WIDTH
        if collapsed:
            self.setFixedWidth(new_width)
        else:
            self.setMinimumWidth(self.DEFAULT_WIDTH)
            self.setMaximumWidth(self.MAX_WIDTH)
            self.resize(new_width, self.height())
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

    # Redimensionamiento con el borde derecho
    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag_active:
            delta = event.globalPosition().x() - self._drag_start_x
            new_width = int(max(self.MIN_WIDTH, min(self.MAX_WIDTH, self._drag_start_width + delta)))
            self.setFixedWidth(new_width)
            self.width_changed.emit(new_width)
            event.accept()
            return
        # Cursor de resize en el borde derecho (últimos 6px)
        if event.position().x() >= self.width() - 6 and not self._collapsed:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and event.position().x() >= self.width() - 6 and not self._collapsed:
            self._drag_active = True
            self._drag_start_x = event.globalPosition().x()
            self._drag_start_width = self.width()
            self.setCursor(Qt.CursorShape.SizeHorCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if self._drag_active:
            self._drag_active = False
            self.unsetCursor()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        if not self._drag_active:
            self.unsetCursor()
        super().leaveEvent(event)

    # Navegación por teclado
    def keyPressEvent(self, event):  # noqa: N802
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
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            self.navigate.emit(self._active)
            event.accept()
            return
        super().keyPressEvent(event)


class NavButtonV2(QAbstractButton):
    """Botón de navegación con soporte colapsado, tooltip, selección roja."""

    def __init__(self, key: str, label: str, icon: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.label = label
        self.icon_name = icon
        self.collapsed = False
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(30)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._hover = False

    def set_collapsed(self, collapsed: bool) -> None:
        self.collapsed = collapsed
        self.updateGeometry()
        self.update()
        if collapsed:
            self.setToolTip(self.label)
        else:
            self.setToolTip("")

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(66 if self.collapsed else 200, 30)

    def enterEvent(self, event):  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event):  # noqa: N802
        self._hover = False
        self.update()

    def paintEvent(self, event):  # noqa: N802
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
            painter.drawRect(QRectF(rect.left(), rect.top(), 3, rect.height()))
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
            icon_rect = QRectF(rect.left() + 12, rect.center().y() - 8, 16, 16)
        color = WHITE if self.isChecked() else (CYAN if self._hover else MUTED)
        draw_icon(painter, self.icon_name, icon_rect, color, 1.4)

        if not self.collapsed:
            painter.setFont(font(9, bold=self.isChecked()))
            painter.setPen(qcolor(WHITE if self.isChecked() else TEXT))
            painter.drawText(
                QRectF(rect.left() + 36, rect.top(), rect.width() - 46, rect.height()),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                self.label,
            )
            painter.setPen(qcolor(RED_BRIGHT if self.isChecked() else DIM))
            painter.drawText(
                QRectF(rect.right() - 16, rect.top(), 10, rect.height()),
                Qt.AlignmentFlag.AlignCenter, "›",
            )


class _SidebarBrand(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.collapsed = False
        self.setMinimumWidth(48)
        # Load the new logo image
        from PyQt6.QtGui import QPixmap
        import os
        logo_path = os.path.join(os.path.dirname(__file__), "..", "assets", "mosi_symbol_32.png")
        self._logo = QPixmap(logo_path)
        if self._logo.isNull():
            # Fallback to larger size if 32px not found
            logo_path = os.path.join(os.path.dirname(__file__), "..", "assets", "mosi_symbol_48.png")
            self._logo = QPixmap(logo_path)

    def set_collapsed(self, collapsed: bool) -> None:
        self.collapsed = collapsed
        self.update()

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self.collapsed:
            # In collapsed mode, show just the logo
            if not self._logo.isNull():
                # Draw logo centered in the collapsed widget
                logo_size = 32
                x = (self.width() - logo_size) // 2
                y = (self.height() - logo_size) // 2
                painter.drawPixmap(x, y, logo_size, logo_size, self._logo)
            return
        
        # Expanded mode - draw background and logo with text
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(PANEL_ALT, 160))
        painter.drawRoundedRect(QRectF(0, 0, self.width() - 4, 48), 3, 3)
        
        # Draw logo on the left
        if not self._logo.isNull():
            logo_size = 36
            x = 6
            y = (48 - logo_size) // 2
            painter.drawPixmap(x, y, logo_size, logo_size, self._logo)
        
        # Draw text
        painter.setFont(font(12, bold=True))
        painter.setPen(qcolor(WHITE))
        painter.drawText(48, 22, "MOSI")
        painter.setFont(font(7, bold=True))
        painter.setPen(qcolor(RED))
        painter.drawText(48, 35, f"{VERSION} {RELEASE_NAME}")
        painter.setFont(font(6))
        painter.setPen(qcolor(MUTED))
        painter.drawText(48, 44, "UNIV. INTELLIGENCE")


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

    def enterEvent(self, event):  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event):  # noqa: N802
        self._hover = False
        self.update()

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event):  # noqa: N802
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
        self.setFixedHeight(38)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER_SOFT), 1))
        painter.setBrush(qcolor("#02090e", 190))
        painter.drawRect(rect)
        painter.setFont(font(6, bold=True))
        painter.setPen(qcolor(RED))
        painter.drawText(QRectF(8, 4, self.width() - 16, 11),
                          Qt.AlignmentFlag.AlignLeft, f"PUBLIC · {VERSION} {RELEASE_NAME}")
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(8, 16, self.width() - 16, 10),
                         Qt.AlignmentFlag.AlignLeft, "CTRL+ENTER · ENVIAR")
        painter.setPen(qcolor(DIM))
        painter.drawText(QRectF(8, 27, self.width() - 16, 10),
                         Qt.AlignmentFlag.AlignLeft, "/AYUDA · COMANDOS")
