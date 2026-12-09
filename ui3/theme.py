"""Identidad visual MOSI 3.1 CLASSIC.

Tokens centralizados. El rojo domina; verde y amarillo se reservan para
estados reales. El cian se usa solo como apoyo informativo discreto.
"""

from __future__ import annotations

from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PyQt6.QtWidgets import QApplication

# --- Tokens oficiales de la misión -----------------------------------------
TOKENS = {
    "bg": "#050505",
    "bg_secondary": "#0C0C0C",
    "red": "#FF2020",
    "red_secondary": "#A01020",
    "border_idle": "#442020",
    "white": "#E5E5E5",
    "gray": "#909090",
    "green": "#32D74B",
    "yellow": "#E9B949",
    "cyan": "#00BCD4",
}

BG = TOKENS["bg"]
BG_DEEP = TOKENS["bg_secondary"]
PANEL = TOKENS["bg_secondary"]
PANEL_ALT = "#121010"
PANEL_HI = "#191313"
BORDER = TOKENS["border_idle"]
BORDER_SOFT = "#2C1717"
RED = TOKENS["red"]
RED_SECONDARY = TOKENS["red_secondary"]
RED_DARK = TOKENS["red_secondary"]
RED_BRIGHT = "#FF4747"
CYAN = TOKENS["cyan"]
CYAN_DIM = "#0C7D8C"
CYAN_FAINT = "#123D43"
GREEN = TOKENS["green"]
AMBER = TOKENS["yellow"]
WHITE = TOKENS["white"]
TEXT = TOKENS["white"]
MUTED = TOKENS["gray"]
DIM = "#5E5E5E"
BLACK = "#000000"

FONT_FAMILY = "DejaVu Sans Mono"

MONTHS_ES = (
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
)


def qcolor(value: str, alpha: int | None = None) -> QColor:
    color = QColor(value)
    if alpha is not None:
        color.setAlpha(alpha)
    return color


def font(size: int = 9, weight: QFont.Weight = QFont.Weight.Normal,
         bold: bool = False) -> QFont:
    f = QFont(FONT_FAMILY, size)
    f.setWeight(QFont.Weight.Bold if bold else weight)
    f.setStyleHint(QFont.StyleHint.Monospace)
    f.setFixedPitch(True)
    return f


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    families = set(QFontDatabase.families())
    family = FONT_FAMILY if FONT_FAMILY in families else "Monospace"
    base = QFont(family, 9)
    base.setStyleHint(QFont.StyleHint.Monospace)
    base.setFixedPitch(True)
    app.setFont(base)

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, qcolor(BG))
    palette.setColor(QPalette.ColorRole.WindowText, qcolor(TEXT))
    palette.setColor(QPalette.ColorRole.Base, qcolor(BG_DEEP))
    palette.setColor(QPalette.ColorRole.AlternateBase, qcolor(PANEL))
    palette.setColor(QPalette.ColorRole.Text, qcolor(TEXT))
    palette.setColor(QPalette.ColorRole.Button, qcolor(PANEL))
    palette.setColor(QPalette.ColorRole.ButtonText, qcolor(TEXT))
    palette.setColor(QPalette.ColorRole.Highlight, qcolor(RED_DARK))
    palette.setColor(QPalette.ColorRole.HighlightedText, qcolor(WHITE))
    palette.setColor(QPalette.ColorRole.ToolTipBase, qcolor(PANEL_HI))
    palette.setColor(QPalette.ColorRole.ToolTipText, qcolor(WHITE))
    app.setPalette(palette)

    app.setStyleSheet(STYLESHEET)


STYLESHEET = f"""
QWidget {{
    color: {TEXT};
    background: transparent;
    selection-background-color: {RED_DARK};
    selection-color: {WHITE};
}}
QMainWindow, QDialog {{
    background: {BG};
}}
QToolTip {{
    background: {PANEL_HI};
    color: {WHITE};
    border: 1px solid {BORDER};
    padding: 4px 7px;
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
}}
QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollBar:vertical {{
    background: {BG};
    width: 8px;
    margin: 2px 0 2px 0;
}}
QScrollBar::handle:vertical {{
    background: {BORDER};
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {RED_DARK};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: {BG};
    height: 8px;
    margin: 0 2px;
}}
QScrollBar::handle:horizontal {{
    background: {BORDER};
    min-width: 24px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}
QComboBox {{
    background: {BG};
    border: 1px solid {BORDER};
    color: {WHITE};
    padding: 4px 8px;
    min-height: 21px;
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
}}
QComboBox:hover, QComboBox:focus {{
    border-color: {RED};
}}
QComboBox::drop-down {{
    border-left: 1px solid {BORDER};
    width: 20px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-top: 5px solid {RED};
    width: 0;
    height: 0;
    margin-right: 6px;
}}
QComboBox QAbstractItemView {{
    background: {PANEL};
    border: 1px solid {BORDER};
    color: {TEXT};
    selection-background-color: {RED_DARK};
    selection-color: {WHITE};
    outline: 0;
}}
QPlainTextEdit, QTextEdit, QTextBrowser {{
    background: {BG};
    border: 1px solid {BORDER_SOFT};
    color: {TEXT};
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
    padding: 4px;
}}
QPlainTextEdit:focus, QTextEdit:focus {{
    border-color: {RED};
}}
QPushButton, QToolButton {{
    background: {PANEL};
    border: 1px solid {BORDER};
    color: {TEXT};
    padding: 4px 9px;
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
}}
QPushButton:hover, QToolButton:hover {{
    border-color: {RED};
    color: {WHITE};
}}
QPushButton:pressed, QToolButton:pressed {{
    background: {RED_DARK};
}}
QPushButton:disabled, QToolButton:disabled {{
    color: {DIM};
    border-color: {BORDER_SOFT};
}}
QTabWidget::pane {{
    border: 1px solid {BORDER};
    background: {PANEL};
    top: -1px;
}}
QTabBar::tab {{
    background: {BG};
    border: 1px solid {BORDER_SOFT};
    border-bottom: none;
    color: {MUTED};
    padding: 5px 16px;
    margin-right: 2px;
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
}}
QTabBar::tab:selected {{
    background: {PANEL};
    color: {WHITE};
    border-color: {BORDER};
    border-top: 2px solid {RED};
}}
QTabBar::tab:hover {{
    color: {WHITE};
}}
QListWidget {{
    background: {BG};
    border: 1px solid {BORDER_SOFT};
    color: {TEXT};
    outline: 0;
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
}}
QListWidget::item {{
    padding: 4px 7px;
    border-bottom: 1px solid {BORDER_SOFT};
}}
QListWidget::item:selected {{
    background: {RED_DARK};
    color: {WHITE};
}}
QListWidget::item:hover {{
    background: {PANEL_ALT};
}}
QCheckBox {{
    color: {TEXT};
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
    spacing: 7px;
}}
QCheckBox::indicator {{
    width: 12px;
    height: 12px;
    border: 1px solid {BORDER};
    background: {BG};
}}
QCheckBox::indicator:checked {{
    background: {RED};
    border-color: {RED};
}}
QLabel {{
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
}}
QSplitter::handle {{
    background: {BORDER_SOFT};
}}
QSplitter::handle:hover {{
    background: {RED_DARK};
}}
QMenu {{
    background: {PANEL};
    border: 1px solid {BORDER};
    color: {TEXT};
}}
QMenu::item:selected {{
    background: {RED_DARK};
    color: {WHITE};
}}
"""
