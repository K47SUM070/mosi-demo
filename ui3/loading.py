"""Pantalla de carga MOSI 3.1 CLASSIC.

Refleja las ocho etapas reales del arranque. No inventa porcentajes,
temperaturas ni estados OK: muestra el resultado medido de cada etapa.
"""

from __future__ import annotations

import platform
import time
from datetime import datetime

from PyQt6.QtCore import (
    QPointF, QPropertyAnimation, QRectF, Qt, QTimer, pyqtSignal,
)
from PyQt6.QtGui import QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout,
    QWidget,
)

from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font, qcolor,
)
from ui3.version import MOTTO, SHORT, VERSION, EDITION_LINE
from ui3.widgets.mini_pau import MiniPau
from ui3.widgets.pixel_text import SegmentBar, draw_pixel_text, text_width

STAGES = (
    "Comprobación del entorno",
    "Inicialización de Qt",
    "Carga del tema",
    "Carga de catálogo local",
    "Inicialización de telemetría",
    "Carga de recursos gráficos",
    "Construcción de módulos de interfaz",
    "Apertura del workspace",
)

INTRO_DEFAULT = 7.0
INTRO_MIN = 0.0
INTRO_MAX = 15.0


def clamp_intro(seconds) -> float:
    """Duración visual válida, independiente de las comprobaciones reales."""
    try:
        value = float(seconds)
    except (TypeError, ValueError):
        return INTRO_DEFAULT
    return max(INTRO_MIN, min(INTRO_MAX, value))

# status: pending | active | done | warning | error
_PENDING, _ACTIVE, _DONE, _WARN, _ERROR = (
    "pending", "active", "done", "warning", "error",
)


class _TopBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(42)
        self.platform = "plataforma N/D"
        self.stamp = ""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 10, 0)
        layout.setSpacing(10)

        logo = QLabel("⬡", self)
        logo.setStyleSheet(
            f"color: {RED}; font-family: 'DejaVu Sans Mono'; font-size: 15pt;"
            f" font-weight: bold; background: transparent;"
        )
        layout.addWidget(logo)
        self.name = QLabel(SHORT, self)
        self.name.setStyleSheet(
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono';"
            " font-size: 12pt; font-weight: bold; background: transparent;"
        )
        layout.addWidget(self.name)
        edition = QLabel("UNIVERSAL INTELLIGENCE", self)
        edition.setStyleSheet(
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; letter-spacing: 2px; background: transparent;"
        )
        layout.addWidget(edition)
        layout.addStretch(1)
        self.platform_label = QLabel(self.platform, self)
        self.platform_label.setStyleSheet(
            f"color: {TEXT}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        layout.addWidget(self.platform_label)
        self.date_label = QLabel("", self)
        self.date_label.setStyleSheet(
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        layout.addWidget(self.date_label)
        self.clock_label = QLabel("", self)
        self.clock_label.setStyleSheet(
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono';"
            " font-size: 9pt; font-weight: bold; background: transparent;"
        )
        layout.addWidget(self.clock_label)

    def set_platform(self, text: str) -> None:
        self.platform = text
        self.platform_label.setText(text)

    def set_clock(self) -> None:
        now = datetime.now()
        self.date_label.setText(now.strftime("%d/%m/%Y"))
        self.clock_label.setText(now.strftime("%H:%M:%S"))

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), qcolor(BG))
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        painter.setPen(QPen(qcolor(RED, 180), 1))
        painter.drawLine(0, 0, self.width(), 0)
        # Pequeñas franjas rojas decorativas, sin degradados pesados.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(qcolor(RED_DARK))
        x = self.width() - 86
        for index in range(3):
            painter.drawRect(QRectF(x + index * 8, 6, 5, 3))


class _LogoBlock(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(104)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.reveal: int | None = 0

    def set_reveal(self, pixels) -> None:
        self.reveal = None if pixels is None else max(0, int(pixels))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        width = self.width()
        # Escala entera para conservar el píxel definido.
        pixel = max(3.0, min(9.0, (width - 150) / 65.0))
        pixel = float(int(pixel))
        text = "MOSI ASSIST"
        total = text_width(text, pixel)
        x = (width - total - 96) / 2
        y = 10
        limit = None if self.reveal is None else self.reveal
        draw_pixel_text(painter, text, x + pixel, y + pixel, pixel,
                        "#6B0A0A", limit=limit)
        draw_pixel_text(painter, text, x, y, pixel, RED, limit=limit)
        # Insignia derivada de la misma fuente de versión.
        box = QRectF(x + total + 8, y, 100, pixel * 7)
        painter.setPen(QPen(qcolor(RED), 2))
        painter.setBrush(qcolor("#0A0404"))
        painter.drawRect(box)
        draw_pixel_text(painter, VERSION, box.left() + 6, box.top() + 6, 3.0, RED)
        # Subtítulo con espaciado terminal.
        sub_font = font(10, bold=True)
        sub_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 3.2)
        painter.setFont(sub_font)
        painter.setPen(qcolor(WHITE))
        painter.drawText(QRectF(0, pixel * 7 + 16, width, 20),
                         Qt.AlignmentFlag.AlignHCenter, "UNIVERSAL INTELLIGENCE")


class _InitPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.status: list[str] = [_PENDING] * len(STAGES)
        self.details: list[str] = [""] * len(STAGES)
        self.active = -1
        self.changed_at: list[float] = [0.0] * len(STAGES)
        self.setMinimumHeight(252)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)

    def set_stage(self, index: int, status: str, detail: str = "") -> None:
        if 0 <= index < len(STAGES):
            self.status[index] = status
            self.details[index] = detail
            self.active = index
            self.changed_at[index] = time.perf_counter()
            self.update()

    def set_all_pending_after(self, index: int) -> None:
        for cursor in range(index + 1, len(STAGES)):
            if self.status[cursor] == _ACTIVE:
                self.status[cursor] = _PENDING

    @property
    def done_count(self) -> int:
        return sum(1 for value in self.status if value in (_DONE, _WARN))

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(RED), 1.4))
        painter.setBrush(qcolor("#080404"))
        painter.drawRect(rect)
        # Título con remates laterales.
        title = "INICIALIZANDO ENTORNO DE OPERACIÓN"
        painter.setFont(font(11, bold=True))
        painter.setPen(qcolor(RED_BRIGHT))
        painter.drawText(QRectF(0, 4, self.width(), 24),
                         Qt.AlignmentFlag.AlignCenter, title)
        painter.setPen(QPen(qcolor(RED_DARK), 1))
        painter.drawLine(QPointF(24, 29), QPointF(self.width() - 24, 29))

        top = 40
        row_h = 23
        marks = {
            _DONE: ("[✓]", GREEN), _WARN: ("[!]", AMBER),
            _ERROR: ("[×]", RED), _ACTIVE: ("[..]", WHITE),
            _PENDING: ("[ ]", DIM),
        }
        now = time.perf_counter()
        for index, stage in enumerate(STAGES):
            y = top + index * row_h
            mark, color = marks.get(self.status[index], marks[_PENDING])
            fade = max(0.0, 1.0 - (now - self.changed_at[index]) / 0.45)
            if fade > 0.0 and self.status[index] != _PENDING:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(qcolor(color, int(42 * fade)))
                painter.drawRect(QRectF(14, y, self.width() - 28, row_h - 2))
            painter.setFont(font(9, bold=True))
            painter.setPen(qcolor(color))
            painter.drawText(QRectF(20, y, 34, row_h),
                             Qt.AlignmentFlag.AlignVCenter, mark)
            painter.setFont(font(9))
            painter.setPen(qcolor(WHITE if self.status[index] in
                                  (_ACTIVE, _DONE) else
                                  (AMBER if self.status[index] == _WARN else
                                   (RED if self.status[index] == _ERROR else MUTED))))
            painter.drawText(QRectF(58, y, self.width() - 180, row_h),
                             Qt.AlignmentFlag.AlignVCenter, stage)
            detail = self.details[index]
            if detail:
                painter.setFont(font(7))
                painter.setPen(qcolor(MUTED))
                painter.drawText(QRectF(self.width() - 270, y, 180, row_h),
                                 Qt.AlignmentFlag.AlignRight |
                                 Qt.AlignmentFlag.AlignVCenter, detail[:30])
            painter.setFont(font(8, bold=True))
            painter.setPen(qcolor(color))
            label = {_DONE: "OK", _WARN: "AVISO", _ERROR: "ERROR",
                     _ACTIVE: "EN CURSO", _PENDING: "PENDIENTE"}.get(
                         self.status[index], "")
            painter.drawText(QRectF(self.width() - 82, y, 64, row_h),
                             Qt.AlignmentFlag.AlignRight |
                             Qt.AlignmentFlag.AlignVCenter, label)


class _Console(QWidget):
    def __init__(self, font_size: int = 9, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(106)
        self.message = "esperando etapas de inicialización"
        self._cursor_on = True
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._blink)
        self._timer.start(520)

    def _blink(self) -> None:
        self._cursor_on = not self._cursor_on
        self.update()

    def set_message(self, text: str) -> None:
        self.message = text
        self.update()

    def stop(self) -> None:
        self._timer.stop()
        self._cursor_on = True
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(BG))
        painter.drawRect(rect)
        painter.setFont(font(9))
        painter.setPen(qcolor(RED))
        prefix = "mosi-init > "
        painter.drawText(QRectF(10, 8, self.width() - 20, 20),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         prefix)
        metrics = QFontMetrics(painter.font())
        x = 10 + metrics.horizontalAdvance(prefix)
        painter.setPen(qcolor(MUTED))
        painter.drawText(QRectF(x, 8, self.width() - x - 30, 20),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         self.message)
        if self._cursor_on:
            cursor_x = min(self.width() - 22,
                           x + metrics.horizontalAdvance(self.message) + 2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(qcolor(RED))
            painter.drawRect(QRectF(cursor_x, 11, 7, 15))
        painter.setFont(font(7))
        painter.setPen(qcolor(DIM))
        painter.drawText(QRectF(10, self.height() - 20, self.width() - 20, 14),
                         Qt.AlignmentFlag.AlignLeft,
                         "sin conexiones externas · sin motor de IA · modo lectura")


class _TelemetryMini(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.snapshot: dict = {}
        self.setMinimumWidth(210)
        self.setMaximumWidth(260)

    def set_snapshot(self, snapshot: dict) -> None:
        self.snapshot = dict(snapshot or {})
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.setBrush(qcolor(BG_DEEP))
        painter.drawRect(rect)
        painter.setFont(font(9, bold=True))
        painter.setPen(qcolor(RED_BRIGHT))
        painter.drawText(QRectF(10, 4, self.width() - 20, 18),
                         Qt.AlignmentFlag.AlignLeft, "SISTEMA (LECTURA DIRECTA)")
        painter.setPen(QPen(qcolor(RED_DARK), 1))
        painter.drawLine(10, 23, self.width() - 10, 23)

        rows = (
            ("CPU", self.snapshot.get("cpu_percent"), "%", 100.0, CYAN),
            ("RAM", self.snapshot.get("ram_percent"), "%", 100.0, CYAN),
            ("TEMP", self.snapshot.get("temperature"), " °C", 100.0, self._temp_color()),
        )
        for index, (name, value, suffix, maximum, color) in enumerate(rows):
            y = 32 + index * 24
            painter.setFont(font(8))
            painter.setPen(qcolor(WHITE))
            painter.drawText(QRectF(10, y, 48, 16),
                             Qt.AlignmentFlag.AlignVCenter, name)
            text = "N/D" if value is None else f"{float(value):.0f}{suffix}"
            painter.drawText(QRectF(self.width() - 78, y, 68, 16),
                             Qt.AlignmentFlag.AlignRight |
                             Qt.AlignmentFlag.AlignVCenter, text)
            bar = QRectF(58, y + 4, self.width() - 144, 8)
            painter.setPen(QPen(qcolor(BORDER), 1))
            painter.setBrush(qcolor("#140808"))
            painter.drawRect(bar)
            if value is not None:
                fill = QRectF(bar.x() + 1, bar.y() + 1,
                              (bar.width() - 2) * min(100.0, float(value)) / maximum,
                              bar.height() - 2)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(qcolor(color))
                painter.drawRect(fill)

    def _temp_color(self) -> str:
        value = self.snapshot.get("temperature")
        if value is None:
            return MUTED
        if float(value) >= float(self.snapshot.get("temp_high", 72.0)):
            return AMBER
        return GREEN


class _BottomBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(34)
        self.v12 = ("CATÁLOGO LOCAL", MUTED)
        self.dbs = ("DATOS FICTICIOS", MUTED)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(14)
        self.mode = self._label("MODO: CARGA", RED)
        self.integrity = self._label(*self.v12)
        self.db = self._label(*self.dbs)
        self.net = self._label("OFFLINE", MUTED)
        self.motor = self._label("DEMO EDITION — OFFLINE — NO AI ENGINE", AMBER)
        for widget in (self.mode, self.integrity, self.db, self.net, self.motor):
            layout.addWidget(widget)
        layout.addStretch(1)
        motto = self._label(MOTTO, MUTED)
        layout.addWidget(motto)

    @staticmethod
    def _label(text: str, color: str) -> QLabel:
        widget = QLabel(text)
        widget.setStyleSheet(
            f"color: {color}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        return widget

    def set_integrity(self, v12: dict, dbs: dict) -> None:
        if v12.get("ok"):
            self.integrity.setText("V1.2: OK")
            self.integrity.setStyleSheet(
                f"color: {GREEN}; font-family: 'DejaVu Sans Mono';"
                " font-size: 8pt; background: transparent;")
        else:
            self.integrity.setText("V1.2: MISMATCH")
            self.integrity.setStyleSheet(
                f"color: {RED}; font-family: 'DejaVu Sans Mono';"
                " font-size: 8pt; background: transparent;")
        if dbs.get("ok"):
            self.db.setText("DB RO: OK")
            self.db.setStyleSheet(
                f"color: {GREEN}; font-family: 'DejaVu Sans Mono';"
                " font-size: 8pt; background: transparent;")
        else:
            self.db.setText("DB RO: REVISAR")
            self.db.setStyleSheet(
                f"color: {AMBER}; font-family: 'DejaVu Sans Mono';"
                " font-size: 8pt; background: transparent;")

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), qcolor(BG))
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.drawLine(0, 0, self.width(), 0)
        painter.setPen(QPen(qcolor(RED, 150), 1))
        painter.drawLine(0, 1, 180, 1)


class LoadingScreen(QWidget):
    """Carga real con una presentación visual acotada y omitible al final."""

    ready = pyqtSignal()

    def __init__(self, duration: float = INTRO_DEFAULT, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setFixedSize(1180, 680)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._started = time.perf_counter()
        self._visual_duration = clamp_intro(duration)
        self._real_done = False
        self._init_ms = 0.0
        self._warnings = False
        self._ready_emitted = False
        self._skipped = False
        self._finished = False
        self._closing = False
        self._reduced = False
        self._frame = 0
        self._fade: QPropertyAnimation | None = None
        self._progress = SegmentBar(24)
        self._center()

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)

        self.top = _TopBar(self)
        root.addWidget(self.top)
        self.top.set_platform(
            platform.system()
        )
        self.top.set_clock()
        self._clock = QTimer(self)
        self._clock.timeout.connect(self.top.set_clock)
        self._clock.start(1000)

        body = QWidget(self)
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(10)
        root.addWidget(body, 1)

        # Columna izquierda: Mini Pau de cuerpo completo.
        left = QWidget(body)
        left.setFixedWidth(272)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)
        self.pau = MiniPau("full", framed=True, parent=left)
        self.pau.set_state("work")
        self.pau.set_boot_animation(True)
        left_layout.addWidget(self.pau, 1)
        plate = QWidget(left)
        plate.setFixedHeight(42)
        plate_layout = QVBoxLayout(plate)
        plate_layout.setContentsMargins(8, 2, 8, 2)
        plate_layout.setSpacing(0)
        name = QLabel("MINI PAU P3", plate)
        name.setStyleSheet(
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono';"
            " font-size: 12pt; font-weight: bold; background: transparent;"
        )
        sub = QLabel("MASCOTA OFICIAL · " + EDITION_LINE, plate)
        sub.setStyleSheet(
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 7pt; background: transparent;"
        )
        plate_layout.addWidget(name)
        plate_layout.addWidget(sub)
        left_layout.addWidget(plate)
        body_layout.addWidget(left)

        # Columna derecha.
        right = QWidget(body)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)
        self.logo = _LogoBlock(right)
        right_layout.addWidget(self.logo)
        self.init = _InitPanel(right)
        right_layout.addWidget(self.init, 1)

        bottom = QWidget(right)
        bottom_layout = QHBoxLayout(bottom)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(8)
        self.console = _Console(parent=bottom)
        bottom_layout.addWidget(self.console, 1)
        self.telemetry = _TelemetryMini(bottom)
        bottom_layout.addWidget(self.telemetry)
        right_layout.addWidget(bottom)
        body_layout.addWidget(right, 1)

        progress_row = QWidget(self)
        progress_layout = QHBoxLayout(progress_row)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(8)
        label = QLabel("PROGRESO DE INICIALIZACIÓN", progress_row)
        label.setStyleSheet(
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 7pt; background: transparent;"
        )
        progress_layout.addWidget(label)
        progress_layout.addWidget(self._progress, 1)
        self.skip_hint = QLabel("", progress_row)
        self.skip_hint.setStyleSheet(
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 7pt; background: transparent;"
        )
        self.skip_hint.setVisible(False)
        progress_layout.addWidget(self.skip_hint)
        self.ready_label = QLabel("", progress_row)
        self.ready_label.setStyleSheet(
            f"color: {GREEN}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; font-weight: bold; background: transparent;"
        )
        self.ready_label.setVisible(False)
        progress_layout.addWidget(self.ready_label)
        self.progress_text = QLabel("0 / 8", progress_row)
        self.progress_text.setStyleSheet(
            f"color: {RED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        progress_layout.addWidget(self.progress_text)
        root.addWidget(progress_row)

        self.bottom = _BottomBar(self)
        root.addWidget(self.bottom)

        # La animación solo presenta: el progreso y los checks son reales.
        self._anim = QTimer(self)
        self._anim.timeout.connect(self._animate)
        self._anim.start(40)

    # ------------------------------------------------------------------
    def _center(self) -> None:
        screen = self.screen()
        if screen is not None:
            area = screen.availableGeometry()
            self.move(area.center().x() - self.width() // 2,
                      area.center().y() - self.height() // 2)

    def visual_duration(self) -> float:
        return self._visual_duration

    def set_visual_duration(self, seconds) -> None:
        self._visual_duration = clamp_intro(seconds)
        self._maybe_ready()

    def set_reduced(self, reduced: bool) -> None:
        self._reduced = bool(reduced)
        self.pau.set_reduced(self._reduced)
        if self._reduced:
            self.logo.set_reveal(None)

    def set_stage(self, index: int, message: str = "") -> None:
        if self._finished:
            return
        self.init.set_all_pending_after(index)
        self.init.set_stage(index, _ACTIVE)
        if message:
            self.console.set_message(message)
        self._sync_progress()

    def set_stage_result(self, index: int, ok: bool = True,
                         detail: str = "") -> None:
        self.init.set_stage(index, _DONE if ok else _WARN, detail)
        self._sync_progress()

    def set_stage_error(self, index: int, message: str) -> None:
        self.init.set_stage(index, _ERROR, message[:34])
        self.console.set_message(message)
        self._sync_progress()

    def set_checks(self, v12: dict, dbs: dict) -> None:
        self.bottom.set_integrity(v12, dbs)

    def set_telemetry(self, snapshot: dict) -> None:
        self.telemetry.set_snapshot(snapshot)
        # Protección térmica: si el sensor ya está alto, no animar la mascota.
        temperature = snapshot.get("temperature")
        self.pau.set_conservative(temperature is None)
        high = snapshot.get("temp_high", 72.0)
        if temperature is not None and float(temperature) >= float(high):
            self.set_reduced(True)

    def _animate(self) -> None:
        if self._closing:
            return
        self._frame += 1
        if self._reduced:
            self.logo.set_reveal(None)
        else:
            elapsed = time.perf_counter() - self._started
            span = 2.4 if self._visual_duration >= 2.4 else max(
                0.55, self._visual_duration)
            progress = min(1.0, elapsed / span)
            progress = 1.0 - (1.0 - progress) ** 3
            self.logo.set_reveal(
                None if progress >= 1.0 else int(260 * progress))
        self.pau.tick(self._frame)
        # Repinta el resaltado suave de las filas que acaban de cambiar.
        self.init.update()
        self._maybe_ready()

    def _maybe_ready(self) -> None:
        if not self._real_done or self._ready_emitted or self._closing:
            return
        elapsed = time.perf_counter() - self._started
        if not self._skipped and elapsed + 0.001 < self._visual_duration:
            return
        self._ready_emitted = True
        self.ready.emit()
        if not self._finished:
            self._show_ready_state()

    def mark_initialization_done(self, init_ms: float,
                                 warnings: bool = False) -> None:
        """La verificación real terminó; comienza/continúa la espera visual."""
        self._real_done = True
        self._init_ms = max(0.0, float(init_ms))
        self._warnings = bool(warnings)
        self.skip_hint.setText("ENTER / ESC PARA OMITIR")
        self.skip_hint.setVisible(True)
        self._maybe_ready()

    def skip(self) -> None:
        """Omitir solo es válido cuando la inicialización real ya terminó."""
        if not self._real_done or self._ready_emitted or self._closing:
            return
        self._skipped = True
        self._maybe_ready()

    def _show_ready_state(self) -> None:
        self._finished = True
        self.pau.set_state("success")
        self._sync_progress()
        warnings = self._warnings or any(
            value in (_WARN, _ERROR) for value in self.init.status
        )
        clean = not warnings
        color = GREEN if clean else AMBER
        complete = self.init.done_count == len(STAGES)
        text = ("SYSTEM READY" if clean else "SYSTEM READY · REVISAR") if complete else "WORKSPACE PENDIENTE"
        self.ready_label.setText(text)
        self.ready_label.setStyleSheet(
            f"color: {color}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; font-weight: bold; background: transparent;"
        )
        self.ready_label.setVisible(True)
        self.skip_hint.setVisible(False)
        self._progress.set_value(100.0 * self.init.done_count / len(STAGES), color)
        self.progress_text.setText(f"{self.init.done_count} / {len(STAGES)}")
        self.progress_text.setStyleSheet(
            f"color: {color}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        self.console.set_message(
            "SYSTEM READY · workspace listo" if clean
            else "SYSTEM READY · revisar avisos"
        )
        self.bottom.mode.setText("MODO: READY")
        self.bottom.mode.setStyleSheet(
            f"color: {color}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        self.update()

    def complete(self) -> None:
        """Inicia la transición suave hacia el workspace mostrado por la app."""
        if self._closing:
            return
        if not self._finished:
            self._show_ready_state()
        self._closing = True
        self._anim.stop()
        self._clock.stop()
        self.pau.set_boot_animation(False)
        self.console.stop()
        application = QApplication.instance()
        if application is not None and application.platformName() in (
                "offscreen", "minimal"):
            self.close()
            return
        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(260)
        self._fade.setStartValue(1.0)
        self._fade.setEndValue(0.0)
        self._fade.finished.connect(self.close)
        self._fade.start()

    def finish(self) -> None:
        """Compatibilidad: cierre inmediato con estado final honesto."""
        if not self._ready_emitted:
            self._ready_emitted = True
            self._show_ready_state()
        self.complete()

    def _sync_progress(self) -> None:
        done = self.init.done_count
        percent = 100.0 * done / len(STAGES)
        self._progress.set_value(percent)
        self.progress_text.setText(f"{done} / {len(STAGES)}")

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter,
                           Qt.Key.Key_Escape):
            if self._real_done and not self._ready_emitted:
                self.skip()
                event.accept()
                return
        super().keyPressEvent(event)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.activateWindow()
        self.setFocus()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._anim.stop()
        self.console.stop()
        self._clock.stop()
        self.pau.set_boot_animation(False)
        super().closeEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), qcolor(BG))
        painter.setPen(QPen(qcolor(BORDER), 1))
        painter.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        painter.setPen(QPen(qcolor(RED), 1))
        painter.drawLine(10, 2, 260, 2)
        painter.setPen(QPen(qcolor(RED_DARK), 1))
        painter.drawLine(self.width() - 260, self.height() - 3,
                         self.width() - 10, self.height() - 3)
