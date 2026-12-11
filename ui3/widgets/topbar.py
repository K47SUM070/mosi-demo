"""Barra superior compacta MOSI 3.4.1 — versión, modo, modelo, conectividad, seguridad, controles."""

from __future__ import annotations

from datetime import datetime
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (
    QAbstractButton, QComboBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget,
)

from ui3.theme import (
    AMBER, BG, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED, PANEL,
    RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font, qcolor,
)
from ui3.widgets.common import draw_icon
from ui3.widgets.pixel_text import draw_pixel_text
from ui3.version import VERSION, RELEASE_NAME, EDITION_LABEL
from ui3.widgets.selectors import ReliableComboBox


class TopBarWindowButton(QAbstractButton):
    """Botón de ventana (minimizar, maximizar, cerrar)."""

    def __init__(self, icon: str, danger: bool = False, parent=None):
        super().__init__(parent)
        self.icon_name = icon
        self.danger = danger
        self.setFixedSize(32, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip({"minimize": "Minimizar", "maximize": "Maximizar", "close": "Cerrar"}.get(icon, icon))
        self._hover = False

    def enterEvent(self, event):  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event):  # noqa: N802
        self._hover = False
        self.update()

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect()).adjusted(2, 1, -2, -1)
        if self._hover:
            painter.setPen(QPen(qcolor(RED if self.danger else RED_DARK), 1))
            painter.setBrush(qcolor(RED_DARK if self.danger else PANEL))
            painter.drawRect(rect)
        draw_icon(painter, self.icon_name,
                  QRectF(rect.center().x() - 6, rect.center().y() - 6, 12, 12),
                  WHITE if self._hover else MUTED, 1.3)


class TopBarModeSelector(QWidget):
    """Selector compacto de modo visual: Classic / Workspace / Command Center."""

    mode_changed = pyqtSignal(str)

    MODES = (
        ("classic", "CLASSIC"),
        ("workspace", "WORKSPACE"),
        ("command", "COMMAND"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mode = "workspace"
        self._hover = -1
        self.setMouseTracking(True)
        self.setFixedSize(240, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Ctrl+1 Classic · Ctrl+2 Workspace · Ctrl+3 Command Center")
        self._rects = []

    def set_mode(self, mode: str) -> None:
        if mode != self._mode:
            self._mode = mode
            self.update()

    def _layout(self):
        self._rects = []
        width = (self.width() - 4) / len(self.MODES)
        for index, _ in enumerate(self.MODES):
            self._rects.append(QRectF(2 + index * width, 2, width, 22))
        return self._rects

    def _index_at(self, pos) -> int:
        for index, rect in enumerate(self._layout()):
            if rect.contains(QPointF(pos)):
                return index
        return -1

    def mouseMoveEvent(self, event):  # noqa: N802
        hover = self._index_at(event.position())
        if hover != self._hover:
            self._hover = hover
            self.update()

    def leaveEvent(self, event):  # noqa: N802
        self._hover = -1
        self.update()

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        index = self._index_at(event.position())
        if 0 <= index < len(self.MODES):
            key = self.MODES[index][0]
            if key != self._mode:
                self._mode = key
                self.update()
                self.mode_changed.emit(key)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(BG))
        painter.drawRect(rect)
        for index, (key, label) in enumerate(self.MODES):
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


class InfoChip(QWidget):
    """Chip informativo compacto con punto de estado opcional."""

    def __init__(self, text: str = "", color: str = MUTED, dot: bool = False, parent=None):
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
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        width = QFontMetrics(font(7)).horizontalAdvance(self.text) + (24 if self.dot else 12)
        return QSize(width, 22)

    def paintEvent(self, event):  # noqa: N802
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


class ModelSelector(ReliableComboBox):
    """Selector de modelo activo compacto."""

    model_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFont(font(7))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(140)
        self.setMaximumWidth(220)
        self.currentIndexChanged.connect(self._emit_change)

    def _emit_change(self, index: int) -> None:
        value = self.itemData(index)
        if value:
            self.model_changed.emit(str(value))

    def add_models(self, rows: list[dict]) -> None:
        for row in rows:
            self.addItem(row["label"], row["name"])
            self.setItemData(self.count() - 1, row.get("detail", ""), Qt.ItemDataRole.ToolTipRole)

    def select_model(self, name: str) -> None:
        index = self.findData(name)
        if index >= 0:
            self.blockSignals(True)
            self.setCurrentIndex(index)
            self.blockSignals(False)


class OnlineOfflineSelector(QWidget):
    """Selector permanente ONLINE/OFFLINE — estado de conectividad, no modalidad."""

    connectivity_changed = pyqtSignal(bool)  # True = ONLINE, False = OFFLINE

    def __init__(self, parent=None):
        super().__init__(parent)
        self._online = False
        self._hover = -1
        self.setMouseTracking(True)
        self.setFixedSize(160, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Estado de conectividad · Click para alternar · Ctrl+O")

    def is_online(self) -> bool:
        return self._online

    def set_online(self, online: bool) -> None:
        if self._online != online:
            self._online = online
            self.update()

    def _layout(self):
        self._rects = []
        width = (self.width() - 4) / 2
        for index in range(2):
            self._rects.append(QRectF(2 + index * width, 2, width, 22))
        return self._rects

    def _index_at(self, pos) -> int:
        for index, rect in enumerate(self._layout()):
            if rect.contains(QPointF(pos)):
                return index
        return -1

    def mouseMoveEvent(self, event):  # noqa: N802
        hover = self._index_at(event.position())
        if hover != self._hover:
            self._hover = hover
            self.update()

    def leaveEvent(self, event):  # noqa: N802
        self._hover = -1
        self.update()

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        index = self._index_at(event.position())
        if index == 0:
            self._online = False
        elif index == 1:
            self._online = True
        self.update()
        self.connectivity_changed.emit(self._online)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(BG))
        painter.drawRect(rect)
        for index, label in enumerate(("OFFLINE", "ONLINE")):
            box = self._layout()[index]
            active = (index == 1 and self._online) or (index == 0 and not self._online)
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


class ConnectivityChip(QWidget):
    """Chip compacto que muestra estado de conectividad y proveedor/modelo."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._text = "OFFLINE"
        self._color = AMBER
        self._detail = ""

    def set_state(self, online: bool, provider: str = "", model: str = "") -> None:
        if online and provider:
            self._text = f"ONLINE · {provider}"
            self._color = GREEN
            self._detail = model
        else:
            self._text = "OFFLINE"
            self._color = AMBER
            self._detail = ""
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        width = QFontMetrics(font(7)).horizontalAdvance(self._text + "  " + self._detail) + 24
        return QSize(max(120, width), 22)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(qcolor(self._color))
        painter.drawEllipse(QRectF(2, 8, 6, 6))
        painter.setFont(font(7))
        painter.setPen(qcolor(self._color))
        # Draw main text
        text_rect = QRectF(12, 0, self.width() - 12, self.height())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter, self._text)
        if self._detail:
            painter.setPen(qcolor(MUTED))
            # Reserve space for main text to avoid overlap
            fm = QFontMetrics(font(7))
            main_text_width = fm.horizontalAdvance(self._text) + 4
            detail_rect = QRectF(12 + main_text_width, 0, self.width() - 12 - main_text_width, self.height())
            painter.drawText(detail_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, self._detail)


class SecurityChip(QLabel):
    """Chip de estado de seguridad (OFFLINE / CONECTADO / GUARDIAN)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignHCenter)
        self.setStyleSheet(f"QLabel {{ color: {AMBER}; border: 1px solid {AMBER}; "
                           f"padding: 1px 8px; font-family: 'DejaVu Sans Mono'; "
                           f"font-size: 7pt; background: {BG}; }}")
        self.set_text("OFFLINE")

    def set_text(self, text: str, connected: bool = False, guardian: bool = False) -> None:
        self.setText(text)
        if guardian:
            color = CYAN
        elif connected:
            color = GREEN
        else:
            color = AMBER
        self.setStyleSheet(f"QLabel {{ color: {color}; border: 1px solid {color}; "
                           f"padding: 1px 8px; font-family: 'DejaVu Sans Mono'; "
                           f"font-size: 7pt; background: {BG}; }}")


class BrandWidget(QWidget):
    """Marca MOSI ASSIST 3.4.1 compacta con logo pixel."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(36)
        self.setFixedWidth(286)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        pixel = 3.0
        draw_pixel_text(painter, "MOSI", 2, 7, pixel, RED)
        text_font = font(10, bold=True)
        painter.setFont(text_font)
        painter.setPen(qcolor(WHITE))
        painter.drawText(QRectF(70, 2, 216, 18),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"ASSIST {VERSION} {RELEASE_NAME}")
        small = font(6)
        small.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
        painter.setFont(small)
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(71, 22, 180, 10),
                         Qt.AlignmentFlag.AlignLeft, EDITION_LABEL)
        painter.setPen(QPen(qcolor(RED, 160), 1))
        painter.drawLine(QPointF(2, 35), QPointF(self.width() - 2, 35))


class TopBar(QWidget):
    """Barra superior completa MOSI 3.4.1."""

    mode_changed = pyqtSignal(str)
    model_changed = pyqtSignal(str)
    inspector_requested = pyqtSignal()
    dashboard_requested = pyqtSignal()
    pc_info_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(8)

        # Marca
        self.brand = BrandWidget(self)
        layout.addWidget(self.brand)
        layout.addSpacing(4)

        # Selector de modo visual
        self.mode_selector = TopBarModeSelector(self)
        self.mode_selector.mode_changed.connect(self.mode_changed.emit)
        layout.addWidget(self.mode_selector)

        # Separador flexible
        layout.addStretch(1)

        # Modelo activo
        self.model_selector = ModelSelector(self)
        self.model_selector.model_changed.connect(self.model_changed.emit)
        layout.addWidget(self.model_selector)

        # Selector ONLINE/OFFLINE (reemplaza chip de conexión)
        self.connectivity_selector = OnlineOfflineSelector(self)
        layout.addWidget(self.connectivity_selector)

        # Chip de conectividad con proveedor/modelo
        self.connectivity_chip = ConnectivityChip(self)
        layout.addWidget(self.connectivity_chip)

        # Estado de seguridad
        self.security_chip = SecurityChip(self)
        layout.addWidget(self.security_chip)

        # Reloj
        self.clock = InfoChip("", WHITE, False, self)
        self.clock.hide()
        self.inspector_btn = QPushButton("INSPECTOR")
        self.inspector_btn.setToolTip("Mostrar/ocultar inspector · Ctrl+I")
        self.inspector_btn.clicked.connect(self.inspector_requested.emit)
        layout.addWidget(self.inspector_btn)
        self.pc_info_btn = QPushButton("PC INFO")
        self.pc_info_btn.setToolTip("Ver información completa del equipo")
        self.pc_info_btn.clicked.connect(self.pc_info_requested.emit)
        layout.addWidget(self.pc_info_btn)
        self.dashboard_btn = QPushButton("PAU / MAPA")
        self.dashboard_btn.clicked.connect(self.dashboard_requested.emit)
        layout.addWidget(self.dashboard_btn)

        # Botones de ventana
        self.minimize = TopBarWindowButton("minimize", parent=self)
        self.maximize = TopBarWindowButton("maximize", parent=self)
        self.close = TopBarWindowButton("close", danger=True, parent=self)
        # XFCE ya proporciona controles nativos de ventana. No duplicarlos.
        for button in (self.minimize, self.maximize, self.close):
            button.hide()
        self.minimize.clicked.connect(lambda: self.window().showMinimized())
        self.maximize.clicked.connect(self._toggle_max)
        self.close.clicked.connect(lambda: self.window().close())

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh_clock)
        # No despertar cada segundo para un reloj oculto.
        self.refresh_clock()

    def set_mode(self, mode: str) -> None:
        self.mode_selector.set_mode(mode)

    def set_model(self, name: str) -> None:
        self.model_selector.select_model(name)

    def set_connection(self, connected: bool, model_name: str = "") -> None:
        self.connectivity_selector.set_online(connected)
        self.connectivity_chip.set_state(connected, "", model_name if connected else "")

    def set_security(self, text: str, connected: bool = False, guardian: bool = False) -> None:
        self.security_chip.set_text(text, connected, guardian)

    def _toggle_max(self) -> None:
        window = self.window()
        if hasattr(window, "toggle_geometry"):
            window.toggle_geometry()

    def refresh_clock(self) -> None:
        now = datetime.now().astimezone()
        offset = now.strftime("%z")
        offset = f"UTC{offset[:3]}" if offset else "local"
        self.clock.set_text(f"{now:%H:%M:%S} ({offset})")

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), qcolor(BG))
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        painter.setPen(QPen(qcolor(RED, 170), 1))
        painter.drawLine(0, self.height() - 2, 280, self.height() - 2)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None and hasattr(handle, "startSystemMove"):
                handle.startSystemMove()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_max()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)