"""Terminal MOSI 3.2 — historial mejorado, Markdown, tablas, código, copiar, exportar, búsqueda, indicadores."""

from __future__ import annotations

import html
import json
import re
import math
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QEvent, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QDesktopServices, QKeySequence, QTextCursor
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QMenu, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QTextBrowser, QToolButton, QVBoxLayout, QWidget, QDialog,
)

from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font,
)
from ui3.widgets.common import Badge, label
from ui3.version import SHORT


ASCII_BANNER = r"""
 ███╗   ███╗ ██████╗ ███████╗██╗
 ████╗ ████║██╔═══██╗██╔════╝██║
 ██╔████╔██║██║   ██║███████╗██║
 ██║╚██╔╝██║██║   ██║╚════██║██║
 ██║ ╚═╝ ██║╚██████╔╝███████║██║
 ╚═╝     ╚═╝ ╚═════╝ ╚══════╝╚═╝
""".strip("\n")


def _inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`",
                  r'<span style="color:#00BCD4;background:#0C0C0C;">\1</span>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
    return text


def _table_block(rows: list[str]) -> str:
    parsed: list[list[str]] = []
    for line in rows:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        parsed.append(cells)
    if not parsed:
        return ""
    separator = False
    if len(parsed) >= 2 and all(
        re.fullmatch(r":?-{2,}:?", cell.replace(" ", ""))
        for cell in parsed[1] if cell
    ):
        separator = True
    header = parsed[0]
    body = parsed[2:] if separator else parsed
    chunks = ['<table cellspacing="0" cellpadding="4" '
              'style="border-collapse:collapse;margin:4px 0;">']
    chunks.append("<tr>")
    for cell in header:
        chunks.append(
            f'<th style="border:1px solid {BORDER};color:{WHITE};'
            f'background:{BG_DEEP};padding:4px 8px;text-align:left;">'
            f'{_inline(cell)}</th>'
        )
    chunks.append("</tr>")
    for row in body:
        chunks.append("<tr>")
        for cell in row:
            chunks.append(
                f'<td style="border:1px solid {BORDER_SOFT};color:{TEXT};'
                f'padding:3px 8px;">{_inline(cell)}</td>'
            )
        chunks.append("</tr>")
    chunks.append("</table>")
    return "".join(chunks)


def markdown_to_html(text: str) -> str:
    """Conversor local Markdown: títulos, listas, tablas, código, enlaces."""
    if len(text) > 32000:
        # Render budget only. raw_body, Guardian payload, copy, export and text
        # viewer retain the entire content. Avoid unbounded rich-text layout.
        return (markdown_to_html(text[:8000]) +
                f"<p><b>VISTA COMPACTA: {len(text)} caracteres completos conservados. "
                "Use TEXTO COMPLETO, COPIAR o exportar; el envío no se recorta.</b></p>")
    parts: list[str] = []
    buffer: list[str] = []
    table: list[str] = []
    code: list[str] = []
    in_code = False
    language = ""

    def flush_table():
        nonlocal table
        if table:
            if buffer:
                parts.append(_paragraph(buffer))
                buffer.clear()
            parts.append(_table_block(table))
            table = []

    for line in text.splitlines():
        if line.strip().startswith("```"):
            if in_code:
                body = html.escape("\n".join(code))
                parts.append(
                    f'<pre style="background:{BG};border:1px solid {BORDER};'
                    f'padding:6px;color:{TEXT};font-family:DejaVu Sans Mono;'
                    f'font-size:9pt;"><span style="color:{MUTED};">'
                    f'{html.escape(language)}</span>\n{body}</pre>'
                )
                code = []
                in_code = False
                language = ""
            else:
                flush_table()
                if buffer:
                    parts.append(_paragraph(buffer))
                    buffer = []
                in_code = True
                language = line.strip()[3:].strip()
            continue
        if in_code:
            code.append(line)
            continue
        if line.strip().startswith("|") and line.strip().endswith("|"):
            if buffer:
                parts.append(_paragraph(buffer))
                buffer = []
            table.append(line)
            continue
        if table:
            flush_table()
        buffer.append(line)
    if in_code:
        body = html.escape("\n".join(code))
        parts.append(
            f'<pre style="background:{BG};border:1px solid {BORDER};'
            f'padding:6px;color:{TEXT};font-family:DejaVu Sans Mono;'
            f'font-size:9pt;">{body}</pre>'
        )
    if table:
        flush_table()
    if buffer:
        parts.append(_paragraph(buffer))
    return "".join(parts)


def _paragraph(lines: list[str]) -> str:
    chunks: list[str] = []
    for line in lines:
        stripped = line.rstrip()
        if not stripped:
            continue
        if stripped.startswith("### "):
            chunks.append(f'<p style="color:{CYAN};margin:4px 0;">'
                          f'<b>{_inline(stripped[4:])}</b></p>')
        elif stripped.startswith("## "):
            chunks.append(f'<p style="color:{WHITE};margin:4px 0;">'
                          f'<b>{_inline(stripped[3:])}</b></p>')
        elif stripped.startswith("# "):
            chunks.append(f'<p style="color:{RED_BRIGHT};font-size:11pt;'
                          f'margin:4px 0;"><b>{_inline(stripped[2:])}</b></p>')
        elif stripped.startswith(("- ", "* ")):
            chunks.append(f'<p style="margin:1px 0 1px 10px;">'
                          f'<span style="color:{RED};">▸</span> '
                          f'{_inline(stripped[2:])}</p>')
        elif re.fullmatch(r"-{3,}", stripped):
            chunks.append(f'<hr style="border:0;border-top:1px solid {BORDER};">')
        else:
            chunks.append(f'<p style="margin:2px 0;">{_inline(stripped)}</p>')
    return "".join(chunks)


class CodeBlockWidget(QWidget):
    """Widget para bloque de código con botón copiar individual."""

    def __init__(self, code: str, language: str = "", parent=None):
        super().__init__(parent)
        self.code = code
        self.language = language
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header con lenguaje y botón copiar
        header = QHBoxLayout()
        header.setContentsMargins(6, 4, 6, 4)
        header.setSpacing(6)
        lang_label = QLabel(language or "código")
        lang_label.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
        header.addWidget(lang_label)
        header.addStretch(1)
        self.copy_btn = QPushButton("COPIAR")
        self.copy_btn.setFixedSize(70, 22)
        self.copy_btn.setStyleSheet(
            f"QPushButton {{ background: {PANEL}; border: 1px solid {BORDER}; "
            f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; }}"
            f"QPushButton:hover {{ border-color: {CYAN}; color: {CYAN}; }}"
        )
        self.copy_btn.clicked.connect(self._copy)
        self._copy_timer = QTimer(self)
        self._copy_timer.setSingleShot(True)
        self._copy_timer.timeout.connect(lambda: self.copy_btn.setText("COPIAR"))
        header.addWidget(self.copy_btn)
        layout.addLayout(header)

        # Código
        self.code_view = QPlainTextEdit()
        self.code_view.setPlainText(code)
        self.code_view.setReadOnly(True)
        self.code_view.setFrameShape(self.code_view.Shape.NoFrame)
        self.code_view.setStyleSheet(
            f"QPlainTextEdit {{ background: {BG}; color: {TEXT}; "
            f"font-family: 'DejaVu Sans Mono'; font-size: 9pt; padding: 6px; }}"
        )
        self.code_view.setMaximumHeight(300)
        layout.addWidget(self.code_view)

    def _copy(self):
        QApplication.clipboard().setText(self.code)
        self.copy_btn.setText("COPIADO")
        self._copy_timer.start(1500)


class ContentBrowser(QTextBrowser):
    """La altura sigue al documento a su ancho real, no al ancho inicial."""

    def __init__(self, body, parent=None):
        super().__init__(parent)
        self._sizing = False
        self.setFrameShape(self.Shape.NoFrame)
        self.setOpenExternalLinks(False)
        self.setOpenLinks(False)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(0)
        self.setStyleSheet(
            f"QTextBrowser {{ background: transparent; border: none; color: {TEXT}; "
            "font-family: 'DejaVu Sans Mono'; font-size: 9pt; }"
        )
        self.document().setDocumentMargin(2)
        self.setHtml(body)
        self.document().documentLayout().documentSizeChanged.connect(self._fit)
        self._fit()

    def _fit(self, *args):
        if self._sizing:
            return
        self._sizing = True
        self.document().setTextWidth(max(40, self.viewport().width()))
        height = math.ceil(self.document().size().height()) + 4
        if self.horizontalScrollBar().maximum() > 0:
            height += self.horizontalScrollBar().sizeHint().height()
        if self.height() != height:
            self.setFixedHeight(height)
            self.updateGeometry()
        self._sizing = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit()


class ChatMessageWidget(QWidget):
    """Widget de mensaje individual con copiar, timestamp, emisor."""

    def __init__(self, emitter: str, body: str, timestamp: str, color: str, raw_body: str, parent=None):
        super().__init__(parent)
        self.raw_body = raw_body
        self.emitter = emitter
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)

        # Header: emisor, timestamp, botón copiar
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        emitter_label = QLabel(f"{emitter}")
        self.emitter_label = emitter_label
        emitter_label.setMinimumWidth(0)
        emitter_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        emitter_label.setToolTip(emitter)
        emitter_label.setStyleSheet(
            f"color: {color}; font-family: 'DejaVu Sans Mono'; "
            f"font-size: 8pt; font-weight: bold;")
        header.addWidget(emitter_label)

        time_label = QLabel(timestamp)
        time_label.setStyleSheet(f"color: {DIM}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
        header.addWidget(time_label)

        header.addStretch(1)

        self.copy_btn = QPushButton("COPIAR")
        self.copy_btn.setFixedSize(70, 22)
        self.copy_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: 1px solid {BORDER_SOFT}; "
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; }}"
            f"QPushButton:hover {{ border-color: {CYAN}; color: {CYAN}; }}"
        )
        self.copy_btn.clicked.connect(self._copy)
        self._copy_timer = QTimer(self)
        self._copy_timer.setSingleShot(True)
        self._copy_timer.timeout.connect(lambda: self.copy_btn.setText("COPIAR"))
        header.addWidget(self.copy_btn)

        layout.addLayout(header)

        # Contenido: detectar bloques de código y renderizar
        self.full_text_btn = QPushButton("TEXTO COMPLETO")
        self.full_text_btn.clicked.connect(self._show_full_text)
        header.addWidget(self.full_text_btn)
        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(6)
        self._render_content(body)
        layout.addLayout(self.content_layout)

        # Separador sutil
        sep = QWidget()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {BORDER_SOFT};")
        layout.addWidget(sep)

    def _render_content(self, body: str):
        # body ya es HTML escapado por markdown_to_html. Convertirlo nuevamente
        # imprimía las etiquetas y rompía código, tablas y bienvenida ASCII.
        self.browser = ContentBrowser(body, self)
        self.content_layout.addWidget(self.browser)

    def _copy(self):
        QApplication.clipboard().setText(self.raw_body)
        self.copy_btn.setText("COPIADO")
        self._copy_timer.start(1500)

    def _show_full_text(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"{self.emitter} · {len(self.raw_body)} caracteres completos")
        layout = QVBoxLayout(dialog)
        text = QPlainTextEdit()
        text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        text.setReadOnly(True)
        text.setPlainText(self.raw_body)
        layout.addWidget(text)
        dialog.resize(700, 450)
        dialog.exec()


class ChatHistoryV2(QWidget):
    """Historial mejorado: desplazable, Markdown, tablas, código, copiar, exportar, nueva sesión, búsqueda."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(0, 0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self._messages: list[dict] = []
        self._search_active = False
        self._search_query = ""
        self._search_matches = []
        self._current_match = -1

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Toolbar de búsqueda
        self.search_bar = QWidget()
        self.search_bar.setFixedHeight(32)
        self.search_bar.setVisible(False)
        search_layout = QHBoxLayout(self.search_bar)
        search_layout.setContentsMargins(8, 2, 8, 2)
        search_layout.setSpacing(6)

        search_layout.addWidget(label("BUSCAR:", CYAN, 7, bold=True))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar en conversación...")
        self.search_input.setStyleSheet(
            f"QLineEdit {{ background: {BG}; border: 1px solid {BORDER}; "
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; padding: 2px 6px; }}"
        )
        self.search_input.textChanged.connect(self._on_search)
        self.search_input.returnPressed.connect(self._next_match)
        search_layout.addWidget(self.search_input, 1)

        self.match_label = QLabel("0 / 0")
        self.match_label.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
        search_layout.addWidget(self.match_label)

        self.prev_btn = QPushButton("◀")
        self.prev_btn.setFixedSize(28, 24)
        self.prev_btn.clicked.connect(self._prev_match)
        search_layout.addWidget(self.prev_btn)

        self.next_btn = QPushButton("▶")
        self.next_btn.setFixedSize(28, 24)
        self.next_btn.clicked.connect(self._next_match)
        search_layout.addWidget(self.next_btn)

        self.close_search_btn = QPushButton("✕")
        self.close_search_btn.setFixedSize(28, 24)
        self.close_search_btn.clicked.connect(self._close_search)
        search_layout.addWidget(self.close_search_btn)

        layout.addWidget(self.search_bar)

        # Área de scroll con mensajes
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setStyleSheet(
            f"QScrollArea {{ background: {BG}; border: none; }}"
            f"QScrollBar:vertical {{ background: {BG}; width: 8px; }}"
            f"QScrollBar::handle:vertical {{ background: {BORDER}; min-height: 24px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {RED_DARK}; }}"
        )

        self.container = QWidget()
        self.container.setStyleSheet(f"background: {BG};")
        self.messages_layout = QVBoxLayout(self.container)
        self.messages_layout.setContentsMargins(4, 4, 4, 4)
        self.messages_layout.setSpacing(2)
        self.messages_layout.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinAndMaxSize)
        self.messages_layout.addStretch(1)

        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll, 1)
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.timeout.connect(self._scroll_now)

        # Menú contextual para exportar, nueva sesión, etc.
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

        # Atajos
        self.search_action = QAction("Buscar en conversación", self)
        self.search_action.setShortcut(QKeySequence("Ctrl+F"))
        self.search_action.triggered.connect(self._open_search)
        self.addAction(self.search_action)

        self.export_action = QAction("Exportar conversación", self)
        self.export_action.setShortcut(QKeySequence("Ctrl+E"))
        self.export_action.triggered.connect(self._export)
        self.addAction(self.export_action)

        self.new_session_action = QAction("Nueva sesión", self)
        self.new_session_action.setShortcut(QKeySequence("Ctrl+N"))
        self.new_session_action.triggered.connect(self._new_session)
        self.addAction(self.new_session_action)

        self.clear_action = QAction("Limpiar historial", self)
        self.clear_action.setShortcut(QKeySequence("Ctrl+L"))
        self.clear_action.triggered.connect(self.clear)
        self.addAction(self.clear_action)

        self.welcome()

    def welcome(self):
        banner = html.escape(ASCII_BANNER)
        body = (
            f'<pre style="color:{RED};font-family:DejaVu Sans Mono;'
            f'font-size:8pt;line-height:1.05;margin:0 0 6px 0;">{banner}</pre>'
            f'<p style="margin:0;color:{WHITE};">'
            f'<b>{SHORT}</b> · UNIVERSAL INTELLIGENCE</p>'
            f'<p style="margin:2px 0;color:{MUTED};">'
            f'Modo demostración offline · respuestas simuladas locales.</p>'
            f'<p style="margin:2px 0;color:{MUTED};">'
            f'Escribí <span style="color:{RED};">/ayuda</span> para comandos internos.</p>'
        )
        self._add_message("SISTEMA", "BIENVENIDA", body, GREEN, ASCII_BANNER)

    def _add_message(self, emitter: str, title: str, body_html: str, color: str, raw_body: str):
        stamp = datetime.now().strftime("%H:%M:%S")
        msg_widget = ChatMessageWidget(emitter, body_html, stamp, color, raw_body, self)
        self.messages_layout.insertWidget(self.messages_layout.count() - 1, msg_widget)
        self._messages.append({
            "emitter": emitter,
            "title": title,
            "body_html": body_html,
            "color": color,
            "raw_body": raw_body,
            "timestamp": stamp,
            "widget": msg_widget,
        })
        self._scroll_to_bottom()

    def append_exchange(self, emitter: str, body: str):
        color_map = {"MOSI": RED, "USUARIO": CYAN, "SISTEMA": GREEN, "ERROR": RED_BRIGHT, "RESULTADO": GREEN}
        color = color_map.get(emitter.upper(), WHITE)
        title = "MENSAJE"
        if emitter.upper() == "MOSI":
            title = "RESPUESTA"
        elif emitter.upper() == "ERROR":
            title = "ERROR"
        elif emitter.upper() == "RESULTADO":
            title = "RESULTADO"
        self._add_message(emitter, title, markdown_to_html(body), color, body)

    def update_stream(self, message, emitter, body):
        """Update the same bubble and export/copy source; never duplicate replies."""
        if message is None or message not in self._messages:
            self.append_exchange(emitter, body)
            message = self._messages[-1]
        message["emitter"] = emitter
        message["raw_body"] = body
        message["body_html"] = markdown_to_html(body)
        widget = message["widget"]
        widget.raw_body = body
        widget.emitter = emitter
        widget.emitter_label.setText(emitter)
        widget.emitter_label.setToolTip(emitter)
        widget.browser.setHtml(message["body_html"])
        self._scroll_to_bottom()
        return message

    def append_system(self, body: str, title: str = "AVISO"):
        self._add_message("SISTEMA", title, markdown_to_html(body), AMBER, body)

    def append_error(self, body: str, title: str = "ERROR"):
        self._add_message("ERROR", title, markdown_to_html(body), RED_BRIGHT, body)

    def append_result(self, body: str, title: str = "RESULTADO"):
        self._add_message("RESULTADO", title, markdown_to_html(body), GREEN, body)

    def clear(self):
        while self.messages_layout.count() > 1:
            widget = self.messages_layout.takeAt(0).widget()
            if widget:
                widget.hide()
                widget.deleteLater()
        self._messages.clear()
        self.welcome()

    def _scroll_to_bottom(self):
        self._scroll_timer.start(10)

    def _scroll_now(self):
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def plain_text(self) -> str:
        chunks = []
        for msg in self._messages:
            chunks.append(f"{msg['emitter']} · {msg['title']} · {msg['timestamp']}\n"
                          f"{'-' * 40}\n{msg['raw_body']}\n")
        return "\n".join(chunks)

    def to_json(self) -> str:
        exportable = [{
            "emitter": m["emitter"],
            "title": m["title"],
            "body": m["raw_body"],
            "timestamp": m["timestamp"],
        } for m in self._messages if m["emitter"] != "SISTEMA" or m["title"] != "BIENVENIDA"]
        return json.dumps(exportable, ensure_ascii=False, indent=2)

    def _show_context_menu(self, pos):
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; }}
            QMenu::item:selected {{ background: {RED_DARK}; color: {WHITE}; }}
        """)
        menu.addAction(self.new_session_action)
        menu.addAction(self.export_action)
        menu.addSeparator()
        menu.addAction(self.search_action)
        menu.addSeparator()
        menu.addAction(self.clear_action)
        menu.exec(self.mapToGlobal(pos))

    def _open_search(self):
        self.search_bar.setVisible(True)
        self.search_input.setFocus()
        self.search_input.selectAll()

    def _close_search(self):
        self.search_bar.setVisible(False)
        self.search_input.clear()
        self._search_active = False
        self._clear_highlights()

    def _on_search(self, text: str):
        self._search_query = text.strip().lower()
        if not self._search_query:
            self._clear_highlights()
            self.match_label.setText("0 / 0")
            return
        self._search_active = True
        self._search_matches = []
        for i, msg in enumerate(self._messages):
            if self._search_query in msg["raw_body"].lower():
                self._search_matches.append(i)
        self.match_label.setText(f"{len(self._search_matches)} coincidencias")
        if self._search_matches:
            self._current_match = 0
            self._highlight_match(0)

    def _highlight_match(self, index: int):
        self._clear_highlights()
        if 0 <= index < len(self._search_matches):
            msg_idx = self._search_matches[index]
            widget = self._messages[msg_idx]["widget"]
            # Scroll al widget
            self.scroll.ensureWidgetVisible(widget)
            # Resaltar visualmente (cambiar borde temporal)
            widget.setStyleSheet(f"border-left: 3px solid {CYAN};")

    def _clear_highlights(self):
        for msg in self._messages:
            msg["widget"].setStyleSheet("")

    def _next_match(self):
        if not self._search_matches:
            return
        self._current_match = (self._current_match + 1) % len(self._search_matches)
        self._highlight_match(self._current_match)

    def _prev_match(self):
        if not self._search_matches:
            return
        self._current_match = (self._current_match - 1) % len(self._search_matches)
        self._highlight_match(self._current_match)

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar conversación", "",
            "Markdown (*.md);;JSON (*.json);;Texto (*.txt)")
        if not path:
            return
        try:
            if path.endswith(".json"):
                content = self.to_json()
            elif path.endswith(".md"):
                content = self._to_markdown()
            else:
                content = self.plain_text()
            Path(path).write_text(content, encoding="utf-8")
            self.append_system(f"Conversación exportada a: {path}", "EXPORTADO")
        except Exception as e:
            self.append_error(f"No se pudo exportar: {e}", "ERROR EXPORTAR")

    def _to_markdown(self) -> str:
        lines = [f"# Conversación {SHORT}", "",
                 f"Exportada: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ""]
        for msg in self._messages:
            if msg["emitter"] == "SISTEMA" and msg["title"] == "BIENVENIDA":
                continue
            lines.append(f"## {msg['emitter']} · {msg['title']} · {msg['timestamp']}")
            lines.append("")
            lines.append(msg["raw_body"])
            lines.append("")
        return "\n".join(lines)

    def _new_session(self):
        self.clear()
        self.append_system("Nueva sesión iniciada. El historial anterior se ha limpiado.", "NUEVA SESIÓN")

    def set_reduced(self, reduced: bool):
        pass


class ProcessingIndicator(QWidget):
    """Indicador de procesamiento animado."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(24)
        self.setVisible(False)
        self._dots = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(6)
        self.label = QLabel("PROCESANDO")
        self.label.setStyleSheet(f"color: {AMBER}; font-family: 'DejaVu Sans Mono'; font-size: 8pt;")
        layout.addWidget(self.label)
        self.dots_label = QLabel("")
        self.dots_label.setStyleSheet(f"color: {AMBER}; font-family: 'DejaVu Sans Mono'; font-size: 10pt;")
        layout.addWidget(self.dots_label)
        layout.addStretch(1)
        self.cancel_btn = QPushButton("CANCELAR")
        self.cancel_btn.setFixedSize(80, 22)
        self.cancel_btn.setStyleSheet(
            f"QPushButton {{ background: {RED_DARK}; border: 1px solid {RED}; "
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; }}"
            f"QPushButton:hover {{ background: {RED}; }}"
        )
        layout.addWidget(self.cancel_btn)

    def start(self, text: str = "PROCESANDO"):
        self.label.setText(text)
        self.setVisible(True)
        self._dots = 0
        self._timer.start(400)

    def stop(self):
        self._timer.stop()
        self.setVisible(False)

    def _animate(self):
        self._dots = (self._dots + 1) % 4
        self.dots_label.setText("." * self._dots)


class ComposerV2(QWidget):
    """Compositor mejorado: multilínea, prompt común, superprompt, adjuntar, biblioteca, modelo, modalidad."""

    send_requested = pyqtSignal(str)
    prompts_requested = pyqtSignal()
    library_requested = pyqtSignal()
    attach_requested = pyqtSignal()
    cancel_requested = pyqtSignal()
    model_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(0)
        self._processing = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        layout.setContentsMargins(6, 4, 6, 4)

        tools = QHBoxLayout()
        tools.setSpacing(4)
        self.common_btn = QPushButton("PROMPT")
        self.common_btn.clicked.connect(lambda: self.append_text("Objetivo:\nContexto:\nResultado esperado:"))
        tools.addWidget(self.common_btn)
        self.prompts_btn = QPushButton("SUPERPROMPT")
        self.prompts_btn.clicked.connect(self.prompts_requested.emit)
        tools.addWidget(self.prompts_btn)
        self.library_btn = QPushButton("BIBLIOTECA")
        self.library_btn.clicked.connect(self.library_requested.emit)
        tools.addWidget(self.library_btn)
        self.attach_btn = QPushButton("ADJUNTAR")
        self.attach_btn.clicked.connect(self.attach_requested.emit)
        tools.addWidget(self.attach_btn)
        self.code_btn = QPushButton("CÓDIGO")
        self.code_btn.clicked.connect(self._insert_code)
        tools.addWidget(self.code_btn)
        tools.addStretch(1)
        layout.addLayout(tools)

        # Fila principal: prompt + editor + botones
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        self.prompt_label = QLabel("mosi ❯")
        self.prompt_label.setStyleSheet(
            f"color: {RED}; background: transparent;"
            " font-family: 'DejaVu Sans Mono'; font-size: 11pt;"
            " font-weight: bold; padding-top: 5px;"
        )
        self.prompt_label.setFixedWidth(62)
        self.prompt_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        row.addWidget(self.prompt_label)

        self.edit = QPlainTextEdit(self)
        # Qt wrapping a single 200k-character token can become quadratic.
        # Horizontal scrolling preserves every character, including huge prompts.
        self.edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.edit.setPlaceholderText(
            "Escribí una instrucción para MOSI. Enter para enviar (configurable), "
            "Shift+Enter para salto de línea, Ctrl+Enter alternativa."
        )
        self.edit.setFixedHeight(56)
        self.edit.setTabChangesFocus(True)
        self.edit.setCursorWidth(8)
        self.edit.installEventFilter(self)
        self.edit.textChanged.connect(self._update_count)
        row.addWidget(self.edit, 1)
        layout.addLayout(row)

        # Barra inferior: status, contador, prompts, adjuntar, código, modelo, modalidad, enviar/cancelar
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(6)

        self.status = Badge("LOCAL", AMBER)
        bar.addWidget(self.status)

        bar.addStretch(1)

        self.count = label("0 caracteres", DIM, 7)
        bar.addWidget(self.count)

        # Selector de modelo
        from ui3.widgets.selectors import ReliableComboBox as QComboBox
        self.model_combo = QComboBox()
        self.model_combo.setFont(font(7))
        self.model_combo.setMinimumWidth(90)
        self.model_combo.setMaximumWidth(140)
        self.model_combo.addItem("OFFLINE · DEMO", "demo")
        self.model_combo.setToolTip("Modelo activo")
        self.model_combo.currentIndexChanged.connect(self._on_model_change)
        bar.addWidget(self.model_combo)

        # Indicador de modalidad
        self.modality_label = label("DEMO", CYAN, 7, bold=True)
        self.modality_label.hide()  # Modalidad ya visible en el selector y barra superior.

        self.send_btn = QPushButton("ENVIAR  ›")
        self.send_btn.setToolTip("Enviar al motor (Enter / Ctrl+Enter)")
        self.send_btn.setStyleSheet(
            f"QPushButton {{ background: {RED_DARK}; border: 1px solid {RED}; "
            f"color: {WHITE}; padding: 4px 14px; font-family: 'DejaVu Sans Mono'; }}"
            f"QPushButton:disabled {{ background: {PANEL}; color: {DIM}; border-color: {BORDER_SOFT}; }}"
        )
        self.send_btn.clicked.connect(self._on_send)
        bar.addWidget(self.send_btn)

        self.cancel_btn = QPushButton("CANCELAR")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.setToolTip("Cancelar procesamiento actual")
        self.cancel_btn.clicked.connect(self.cancel_requested.emit)
        self.cancel_btn.setStyleSheet(
            f"QPushButton {{ background: {PANEL}; border: 1px solid {BORDER}; "
            f"color: {TEXT}; padding: 4px 10px; font-family: 'DejaVu Sans Mono'; }}"
            f"QPushButton:hover {{ border-color: {RED}; color: {RED}; }}"
        )
        bar.addWidget(self.cancel_btn)

        layout.addLayout(bar)

        # Indicador de procesamiento
        self.processing = ProcessingIndicator(self)
        self.processing.cancel_btn.clicked.connect(self.cancel_requested.emit)
        layout.addWidget(self.processing)

        # Atajos
        self.submit_action = QAction(self)
        self.submit_action.setShortcuts([QKeySequence("Ctrl+Return"), QKeySequence("Ctrl+Enter")])
        self.submit_action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.submit_action.triggered.connect(self._on_send)
        self.addAction(self.submit_action)

        self.enter_action = QAction(self)
        self.enter_action.setShortcut(QKeySequence("Return"))
        self.enter_action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.enter_action.triggered.connect(self._on_enter)
        self.addAction(self.enter_action)

        self.shift_enter_action = QAction(self)
        self.shift_enter_action.setShortcut(QKeySequence("Shift+Return"))
        self.shift_enter_action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.shift_enter_action.triggered.connect(self._on_shift_enter)
        self.addAction(self.shift_enter_action)

        self._enter_sends = True  # Configurable

    def eventFilter(self, watched, event):
        if watched is self.edit and event.type() in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress):
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                # QTextEdit acepta ShortcutOverride para Return: las QAction
                # solas no implementan Enter real mientras el editor tiene foco.
                event.accept()
                if event.type() == QEvent.Type.KeyPress:
                    mods = event.modifiers()
                    if mods & Qt.KeyboardModifier.ShiftModifier:
                        self._on_shift_enter()
                    elif mods & Qt.KeyboardModifier.ControlModifier or self._enter_sends:
                        self._on_send()
                    else:
                        self._on_shift_enter()
                return True
        return super().eventFilter(watched, event)

    def _update_count(self):
        text = self.edit.toPlainText()
        self.count.setText(f"{len(text)} caracteres")
        self.count.setToolTip("Sin recorte. Se valida el prompt completo y el historial antes de enviar.")

    def _insert_code(self):
        cursor = self.edit.textCursor()
        cursor.insertText("```\n\n```")
        cursor.movePosition(QTextCursor.MoveOperation.Up)
        self.edit.setTextCursor(cursor)
        self.edit.setFocus()

    def _on_send(self):
        if self._processing:
            return
        message = self.edit.toPlainText()
        if not message.strip():
            return
        self.edit.setPlainText("")
        self.send_requested.emit(message)

    def _on_enter(self):
        if self._enter_sends and not (QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier):
            self._on_send()
        else:
            self._on_shift_enter()

    def _on_shift_enter(self):
        cursor = self.edit.textCursor()
        cursor.insertText("\n")
        self.edit.setTextCursor(cursor)

    def _on_model_change(self, index: int):
        value = self.model_combo.itemData(index)
        if value:
            self.model_changed.emit(str(value))

    def text(self) -> str:
        return self.edit.toPlainText().strip()

    def set_text(self, text: str):
        self.edit.setPlainText(text)
        self.edit.moveCursor(QTextCursor.MoveOperation.End)

    def append_text(self, text: str):
        current = self.edit.toPlainText()
        prefix = "\n\n" if current.strip() else ""
        self.edit.setPlainText(current + prefix + text)
        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        self.edit.setFocus()

    def set_processing(self, processing: bool, text: str = "PROCESANDO"):
        self._processing = processing
        self.send_btn.setVisible(not processing)
        self.cancel_btn.setVisible(processing)
        self.edit.setReadOnly(processing)
        if processing:
            self.processing.start(text)
        else:
            self.processing.stop()

    def set_status(self, text: str, color: str = AMBER):
        self.status.setText(text)
        self.status.setStyleSheet(
            f"QLabel {{ color: {color}; border: 1px solid {color}; "
            f"padding: 1px 6px; font-family: 'DejaVu Sans Mono'; "
            f"font-size: 7pt; background: {BG_DEEP}; }}"
        )

    def set_modality(self, modality: str):
        colors = {"DEMO OFFLINE": CYAN, "FREE ONLY": GREEN, "MANUAL": AMBER, "AUTO": WHITE, "COUNCIL": RED}
        color = colors.get(modality, WHITE)
        self.modality_label.setText(modality)
        self.modality_label.setStyleSheet(f"color: {color}; background: transparent; font-family: 'DejaVu Sans Mono'; font-size: 7pt; font-weight: bold;")

    def set_model_list(self, models: list[dict]):
        current = self.model_combo.currentData()
        self.model_combo.blockSignals(True)
        self.model_combo.clear()
        for m in models:
            self.model_combo.addItem(m["label"], m["name"])
        if current:
            idx = self.model_combo.findData(current)
            if idx >= 0:
                self.model_combo.setCurrentIndex(idx)
        self.model_combo.blockSignals(False)

    def set_enter_sends(self, enabled: bool):
        self._enter_sends = enabled
