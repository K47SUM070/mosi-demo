"""Tipografía pixel 5×7 dibujada localmente (sin fuentes externas).

Se usa para el logotipo MOSI de la pantalla de carga y la marca compacta.
"""

from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainter, QPen
from PyQt6.QtWidgets import QWidget

from ui3.theme import qcolor

GLYPHS: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("00000", "00110", "00110", "00000", "00110", "00110", "00000"),
    " ": ("00000",) * 7,
}

GLYPH_W = 5
GLYPH_H = 7


def text_units(text: str, spacing: int = 1) -> int:
    text = text.upper()
    return len(text) * GLYPH_W + max(0, len(text) - 1) * spacing


def text_width(text: str, pixel: float, spacing: int = 1) -> float:
    return text_units(text, spacing) * pixel


def draw_pixel_text(painter: QPainter, text: str, x: float, y: float,
                    pixel: float, color: str, spacing: int = 1,
                    limit: int | None = None) -> float:
    """Dibuja el texto y devuelve el ancho ocupado.

    ``limit`` permite revelar solo una cantidad de píxeles encendidos, útil
    para animaciones de encendido sin esperas artificiales.
    """
    text = text.upper()
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(qcolor(color))
    shown = 0
    cursor = x
    for char in text:
        glyph = GLYPHS.get(char, GLYPHS[" "])
        for row, line in enumerate(glyph):
            for col, value in enumerate(line):
                if value != "1":
                    continue
                if limit is not None and shown >= limit:
                    painter.restore()
                    return cursor + (GLYPH_W * pixel)
                painter.drawRect(QRectF(cursor + col * pixel,
                                        y + row * pixel,
                                        pixel, pixel))
                shown += 1
        cursor += (GLYPH_W + spacing) * pixel
    painter.restore()
    return cursor


def glow_text(painter: QPainter, text: str, x: float, y: float,
              pixel: float, color: str, glow: str, spacing: int = 1) -> float:
    """Copia desplazada para simular un resplandor pixelado barato."""
    painter.save()
    for dx, dy in ((pixel, 0), (0, pixel), (pixel, pixel)):
        draw_pixel_text(painter, text, x + dx, y + dy, pixel, glow, spacing)
    painter.restore()
    return draw_pixel_text(painter, text, x, y, pixel, color, spacing)


class PixelLogo(QWidget):
    """Logotipo pixel reutilizable con escalado entero."""

    def __init__(self, text: str = "MOSI", color: str = "#FF2020",
                 parent=None):
        super().__init__(parent)
        self.text = text
        self.color = color
        self.pixel = 4.0
        self._scale_to_height = 0

    def set_text(self, text: str) -> None:
        self.text = text
        self.update()

    def set_pixel(self, pixel: float) -> None:
        self.pixel = max(1.0, float(pixel))
        self.update()

    def set_fit_height(self, height: int) -> None:
        self._scale_to_height = max(1, int(height))
        self.update()

    def sizeHint(self):  # noqa: N802
        from PyQt6.QtCore import QSize
        height = self._scale_to_height or int(GLYPH_H * self.pixel + 2)
        return QSize(int(text_width(self.text, self.pixel) + 2), height)

    def paintEvent(self, event) -> None:  # noqa: N802
        if not self.text.strip():
            return
        painter = QPainter(self)
        pixel = self.pixel
        if self._scale_to_height:
            pixel = max(1.0, (self._scale_to_height - 2) / GLYPH_H)
            pixel = int(pixel) if pixel >= 2 else pixel
        width = text_width(self.text, pixel)
        height = GLYPH_H * pixel
        x = (self.width() - width) / 2
        y = (self.height() - height) / 2
        draw_pixel_text(painter, self.text, x, y, pixel, self.color)


class SegmentBar(QWidget):
    """Barra segmentada que refleja un progreso real, sin porcentajes fijos."""

    def __init__(self, segments: int = 24, parent=None):
        super().__init__(parent)
        self.segments = max(4, int(segments))
        self.value = 0.0
        self.color = "#FF2020"
        self.setFixedHeight(12)

    def set_value(self, value: float, color: str | None = None) -> None:
        self.value = max(0.0, min(100.0, float(value)))
        if color:
            self.color = color
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        gap = 2
        width = (self.width() - gap * (self.segments - 1)) / self.segments
        active = int(round(self.segments * self.value / 100.0))
        for index in range(self.segments):
            rect = QRectF(index * (width + gap), 0, width, self.height())
            painter.setPen(QPen(qcolor("#442020"), 1))
            painter.setBrush(qcolor("#1A0C0C" if index >= active else self.color))
            painter.drawRect(rect)
