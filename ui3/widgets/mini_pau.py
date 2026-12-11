"""Mini Pau P3: recurso maestro compartido por carga y workspace.

Se utilizan dos recortes del mismo recurso aprobado: cuerpo completo y
retrato. El escalado es nearest-neighbor para conservar los píxeles.
Los estados quedan preparados; solo se activan por eventos reales de la UI.
Incluye animaciones live: parpadeo, respiración, movimiento sutil, Matrix RED.
"""

from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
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

# --- Matrix RED Engine ---------------------------------------------------
MATRIX_CHARS = "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MATRIX_COLUMNS = 30
MATRIX_FPS = 12
MATRIX_MIN_SPEED = 0.3
MATRIX_MAX_SPEED = 1.0


@lru_cache(maxsize=2)
def transparent_character(path: str) -> QImage:
    """Extrae la silueta del recurso RGB existente, sin modificar el archivo.

    Conserva los negros interiores del abrigo. El fondo exterior y los puntos
    rojos puros se vuelven transparentes; no se importa otra aplicación.
    """
    image = QImage(path).convertToFormat(QImage.Format.Format_ARGB32)
    if image.isNull():
        return image
    for y in range(image.height()):
        pixels = [image.pixel(x, y) for x in range(image.width())]

        def backdrop(pixel):
            r, g, b = (pixel >> 16) & 255, (pixel >> 8) & 255, pixel & 255
            return r > 12 and g < 16 and b < 20 and r > 3 * max(g, b)

        foreground = [
            x for x, pixel in enumerate(pixels)
            if max((pixel >> 16) & 255, (pixel >> 8) & 255, pixel & 255) > 36
            and not backdrop(pixel)
        ]
        left = max(0, foreground[0] - 2) if foreground else image.width()
        right = min(image.width() - 1, foreground[-1] + 2) if foreground else -1
        for x, pixel in enumerate(pixels):
            if x < left or x > right or backdrop(pixel):
                image.setPixel(x, y, pixel & 0x00FFFFFF)
    return image


class MatrixColumn:
    """Columna individual de caracteres Matrix."""

    __slots__ = ("x", "y", "speed", "length", "chars", "brightness", "trail_length")

    def __init__(self, x: float, width: float, height: float):
        self.x = x
        self.y = random.uniform(-height * .5, height)
        self.speed = random.uniform(MATRIX_MIN_SPEED, MATRIX_MAX_SPEED)
        self.length = random.randint(8, 20)
        self.chars = [random.choice(MATRIX_CHARS) for _ in range(self.length)]
        self.brightness = [random.randint(80, 255) for _ in range(self.length)]
        self.trail_length = random.randint(3, 8)

    def update(self, height: float, dt: float) -> None:
        self.y += self.speed * dt * 60.0
        if self.y > height + self.length * 14:
            self.y = random.uniform(-self.length * 14, 0)
            self.speed = random.uniform(MATRIX_MIN_SPEED, MATRIX_MAX_SPEED)
            self.length = random.randint(8, 20)
            self.chars = [random.choice(MATRIX_CHARS) for _ in range(self.length)]
            self.brightness = [random.randint(80, 255) for _ in range(self.length)]
            self.trail_length = random.randint(3, 8)

    def draw(self, painter: QPainter, char_width: float, char_height: float) -> None:
        for i, (char, bright) in enumerate(zip(self.chars, self.brightness)):
            y_pos = self.y - i * char_height
            if y_pos < -char_height:
                continue
            # Head character - brightest
            if i == 0:
                color = QColor(255, 60, 60, bright)
            # Trail - fading
            elif i < self.trail_length:
                alpha = int(bright * (1.0 - i / self.trail_length))
                color = QColor(200, 40, 40, alpha)
            # Rest - dim
            else:
                alpha = int(bright * 0.3)
                color = QColor(120, 20, 20, alpha)
            painter.setPen(color)
            painter.drawText(
                QPointF(self.x, y_pos), char
            )


# -------------------------------------------------------------------------

class MiniPau(QWidget):
    """Retrato o cuerpo completo con animaciones live y Matrix RED."""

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
        self._animations_enabled = True

        # Animaciones live
        self._blink_timer = 0.0
        self._blink_state = 0  # 0=open, 1=closing, 2=closed, 3=opening
        self._blink_duration = 0.15
        self._next_blink = random.uniform(2.0, 6.0)
        self._breath_phase = 0.0
        self._sway_phase = 0.0
        self._head_tilt = 0.0

        # Matrix RED
        self._matrix_columns: list[MatrixColumn] = []
        self._matrix_char_size = 12
        self._matrix_initialized = False

        # Timer limitado a 12 FPS; no se ejecuta oculto ni en modo reducido.
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(1000 // MATRIX_FPS)
        self._anim_timer.timeout.connect(self._animation_tick)

        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)
        self.setMinimumSize(64, 64)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

    # ------------------------------------------------------------------
    def _load(self) -> QPixmap | None:
        if self._pixmap is not None:
            return self._pixmap
        path = PORTRAIT if self.variant == "portrait" else MASTER
        pixmap = QPixmap.fromImage(transparent_character(str(path)))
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
        self._sync_animation_timer()
        self.update()

    def set_boot_animation(self, enabled: bool) -> None:
        """Respiración sutil solo durante la presentación de arranque."""
        self._boot = bool(enabled)
        if not self._boot:
            self._phase = 0.0
        self.update()

    def set_animations_enabled(self, enabled: bool) -> None:
        """Activa/desactiva todas las animaciones (para optimización)."""
        self._animations_enabled = enabled
        self._sync_animation_timer()
        self.update()

    def _sync_animation_timer(self) -> None:
        if self._animations_enabled and not self._reduced and self.isVisible():
            if not self._anim_timer.isActive():
                self._anim_timer.start()
        else:
            self._anim_timer.stop()

    def set_conservative(self, enabled: bool) -> None:
        """Sin sensores, mantener movimiento con un presupuesto de 4 FPS."""
        self._anim_timer.setInterval(250 if enabled else 1000 // MATRIX_FPS)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._sync_animation_timer()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._anim_timer.stop()
        super().hideEvent(event)

    def tick(self, step: int) -> None:
        """Avanza la respiración del arranque; no simula IA desconectada."""
        if not self._boot or self._reduced:
            return
        self._phase = (self._phase + 1.0) % 120.0
        self.update()

    # ------------------------------------------------------------------
    def _animation_tick(self) -> None:
        """Tick principal de animaciones live (~12 FPS para Matrix)."""
        if not self._animations_enabled or self._reduced or not self.isVisible():
            return

        # Inicializar Matrix columns si es necesario
        if not self._matrix_initialized and self.width() > 0:
            self._init_matrix_columns()

        # Actualizar Matrix
        dt = self._anim_timer.interval() / 1000.0
        h = self.height()
        for col in self._matrix_columns:
            col.update(h, dt)

        # Animaciones de Mini Pau
        self._blink_timer += dt
        self._breath_phase += dt * 0.8
        self._sway_phase += dt * 0.4
        self._head_tilt = math.sin(self._sway_phase * 0.7) * 0.08

        # Parpadeo
        if self._blink_state == 0:
            if self._blink_timer >= self._next_blink:
                self._blink_state = 1
                self._blink_timer = 0.0
        elif self._blink_timer < .12:
            self._blink_state = 1
        elif self._blink_timer < .20:
            self._blink_state = 2
        elif self._blink_timer < .32:
            self._blink_state = 3
        else:
            self._blink_state = 0
            self._blink_timer = 0.0
            self._next_blink = random.uniform(3.0, 8.0)

        self.update()

    def _init_matrix_columns(self) -> None:
        """Inicializa columnas Matrix adaptadas al tamaño del widget."""
        self._matrix_columns.clear()
        w = self.width()
        h = self.height()
        if w < 50 or h < 50:
            return
        cols = min(MATRIX_COLUMNS, max(8, w // 20))
        char_w = w / cols
        for i in range(cols):
            x = i * char_w + char_w * 0.5
            col = MatrixColumn(x, w, h)
            self._matrix_columns.append(col)
        self._matrix_initialized = True

    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

        # Pintar SIEMPRE el fondo opaco primero. El marco no debe tapar Matrix.
        painter.fillRect(self.rect(), qcolor("#070404"))
        painter.save()
        painter.setClipRect(rect.adjusted(1, 1, -1, -1))
        if not self._matrix_initialized:
            self._init_matrix_columns()
        # --- Fondo Matrix RED (detrás de Mini Pau) ---
        # En modo reducido conserva un frame estático y no corre ningún timer.
        if self._matrix_columns:
            self._draw_matrix(painter, rect)
        painter.restore()

        # --- Marco ---
        if self.framed:
            painter.setPen(QPen(qcolor(BORDER), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)
            painter.setPen(QPen(qcolor(RED_DARK), 1))
            painter.drawLine(QPointF(rect.left() + 1, rect.top() + 1),
                             QPointF(rect.right() - 6, rect.top() + 1))

        # --- Mini Pau (delante de Matrix) ---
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

        # Animaciones live: respiración, balanceo, inclinación cabeza
        x = target.center().x() - width / 2
        y = target.center().y() - height / 2

        if self._animations_enabled and not self._boot and not self._reduced:
            # Respiración suave
            breath = math.sin(self._breath_phase) * 1.5
            y += breath
            # Balanceo lateral muy sutil
            sway = math.sin(self._sway_phase * 0.6) * 1.0
            x += sway

        if self._boot and not self._reduced:
            # Respiración de arranque (legacy)
            breath = math.sin(self._phase / 120.0 * math.tau)
            y += -1.0 if breath > 0.55 else 0.0

        painter.save()
        painter.setClipRect(target)
        if self._animations_enabled and not self._boot and not self._reduced:
            pivot = QPointF(x + width / 2, y + height * .6)
            painter.translate(pivot)
            painter.rotate(math.degrees(self._head_tilt) * .15)
            painter.translate(-pivot)
        painter.drawPixmap(QRectF(x, y, width, height), pixmap,
                           QRectF(pixmap.rect()))
        # Párpados SOBRE la imagen: antes el pixmap los ocultaba por completo.
        if self._blink_state and not self._reduced and self._animations_enabled:
            if self._blink_state == 1:
                progress = min(1.0, self._blink_timer / .12)
            elif self._blink_state == 2:
                progress = 1.0
            else:
                progress = max(0.0, 1.0 - (self._blink_timer - .20) / .12)
            # Coordenadas del recurso original, no una franja sobre toda la cara.
            eyes = ((179, 111, 34, 16), (232, 117, 10, 10)) if self.variant == "full" else (
                (152, 104, 34, 16), (205, 110, 10, 10))
            for ex, ey, ew, eh in eyes:
                painter.fillRect(QRectF(x + ex * scale, y + ey * scale,
                                       ew * scale, max(0.0, eh * scale * progress)),
                                 QColor("#A76537"))
        painter.restore()

    def _draw_matrix(self, painter: QPainter, rect: QRectF) -> None:
        """Dibuja el efecto Matrix RED detrás de Mini Pau."""
        # Configurar fuente para caracteres Matrix
        font = painter.font()
        font.setFamily("DejaVu Sans Mono")
        font.setPointSize(self._matrix_char_size)
        font.setFixedPitch(True)
        painter.setFont(font)

        fm = painter.fontMetrics()
        char_width = fm.horizontalAdvance("M")
        char_height = fm.height()

        # Dibujar columnas
        for col in self._matrix_columns:
            col.draw(painter, char_width, char_height)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        # Re-inicializar columnas Matrix al cambiar tamaño
        self._matrix_initialized = False
        self._init_matrix_columns()
