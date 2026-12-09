"""Terminal de MOSI 3.1: historial, Markdown, tablas y compositor."""

from __future__ import annotations

import html
import re
from datetime import datetime

from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget,
)

from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font,
)
from ui3.widgets.common import Badge, label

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
                  r'<span style="color:#00BCD4;background:#0C0C0C;">'
                  r'\1</span>', text)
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
    """Conversor local para Markdown: títulos, listas, tablas y código."""
    parts: list[str] = []
    buffer: list[str] = []
    table: list[str] = []
    code: list[str] = []
    in_code = False
    language = ""

    def flush_table() -> None:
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


class ChatHistory(QWidget):
    """Historial con selección, copiado, Markdown y bloques de código."""

    def __init__(self, parent=None):
        super().__init__(parent)
        from PyQt6.QtWidgets import QTextBrowser

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.view = QTextBrowser(self)
        self.view.setOpenExternalLinks(False)
        self.view.setFrameShape(self.view.Shape.NoFrame)
        self.view.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse |
            Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        self.view.setStyleSheet(
            f"QTextBrowser {{ background: {BG}; border: none;"
            f" color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}"
        )
        layout.addWidget(self.view)
        self._messages: list[str] = []
        self._raw: list[tuple[str, str]] = []
        self.welcome()

    # ------------------------------------------------------------------
    def _wrap(self, tag: str, title: str, body: str, color: str) -> str:
        stamp = datetime.now().strftime("%H:%M:%S")
        return (
            f'<table width="100%" cellspacing="0" cellpadding="6" '
            f'style="border-left:2px solid {color};background:{PANEL};'
            f'margin-bottom:5px;"><tr><td>'
            f'<p style="margin:0 0 3px 0;color:{color};font-size:8pt;">'
            f'<b>{html.escape(tag)}</b> <span style="color:{DIM};">· {stamp}'
            f' · {html.escape(title)}</span></p>'
            f'{body}</td></tr></table>'
        )

    def welcome(self) -> None:
        banner = html.escape(ASCII_BANNER)
        body = (
            f'<pre style="color:{RED};font-family:DejaVu Sans Mono;'
            f'font-size:8pt;line-height:1.05;margin:0 0 6px 0;">{banner}</pre>'
            f'<p style="margin:0;color:{WHITE};">'
            f'<b>MOSI ASSIST 3.1</b> · UNIVERSAL INTELLIGENCE · CLASSIC</p>'
            f'<p style="margin:2px 0;color:{MUTED};">'
            f'Conversación ilustrativa · respuestas predefinidas locales.</p>'
            f'<p style="margin:2px 0;color:{MUTED};">'
            f'Escribí <span style="color:{RED};">ayuda</span> para ver los '
            f'comandos internos de la demostración.</p>'
        )
        self._messages.append(self._wrap("SISTEMA", "BIENVENIDA", body, GREEN))
        self._raw.append(("SISTEMA · BIENVENIDA", ASCII_BANNER))
        self._render()

    def _render(self) -> None:
        self.view.setHtml("".join(self._messages))
        self.view.moveCursor(QTextCursor.MoveOperation.End)

    def _notice(self, title: str, body: str, color: str = CYAN,
                tag: str = "SISTEMA") -> None:
        self._messages.append(self._wrap(tag, title,
                                         markdown_to_html(body), color))
        self._raw.append((f"{tag} · {title}", body))
        self._render()

    def append_system(self, body: str, title: str = "AVISO") -> None:
        self._notice(title, body, AMBER)

    def append_error(self, body: str, title: str = "ERROR") -> None:
        self._notice(title, body, RED_BRIGHT, "ERROR")

    def append_result(self, body: str, title: str = "RESULTADO") -> None:
        self._notice(title, body, GREEN, "RESULTADO")

    def append_exchange(self, emitter: str, body: str) -> None:
        color = {"MOSI": RED, "USUARIO": CYAN, "SISTEMA": GREEN}.get(
            emitter.upper(), WHITE)
        self._messages.append(self._wrap(emitter, "MENSAJE",
                                         markdown_to_html(body), color))
        self._raw.append((emitter, body))
        self._render()

    def clear(self) -> None:
        self._messages.clear()
        self._raw.clear()
        self.view.clear()

    def plain_text(self) -> str:
        chunks = []
        for title, body in self._raw:
            chunks.append(f"{title}\n{'-' * min(60, len(title))}\n{body}\n")
        return "\n".join(chunks)

    def set_reduced(self, reduced: bool) -> None:
        return


class Composer(QWidget):
    """Compositor anclado al pie. No ejecuta comandos del sistema."""

    send_requested = pyqtSignal()
    prompts_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(96)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        prompt = QLabel("mosi ❯", self)
        prompt.setStyleSheet(
            f"color: {RED}; background: transparent;"
            " font-family: 'DejaVu Sans Mono'; font-size: 11pt;"
            " font-weight: bold; padding-top: 5px;"
        )
        prompt.setFixedWidth(62)
        prompt.setAlignment(Qt.AlignmentFlag.AlignTop |
                            Qt.AlignmentFlag.AlignHCenter)
        row.addWidget(prompt)

        self.edit = QPlainTextEdit(self)
        self.edit.setPlaceholderText(
            "Escribí una instrucción para MOSI. Ctrl+Enter para enviar."
        )
        self.edit.setFixedHeight(56)
        self.edit.setTabChangesFocus(True)
        self.edit.setCursorWidth(8)
        row.addWidget(self.edit, 1)
        layout.addLayout(row)

        bar = QHBoxLayout()
        bar.setContentsMargins(68, 0, 0, 0)
        bar.setSpacing(6)
        self.status = Badge("DEMOSTRACIÓN", AMBER)
        bar.addWidget(self.status)
        bar.addStretch(1)
        self.count = label("0 / 4000", DIM, 7)
        bar.addWidget(self.count)
        self.prompts = QPushButton("PROMPTS", self)
        self.prompts.setToolTip("Abrir la biblioteca de prompts y superprompts.")
        self.prompts.clicked.connect(self.prompts_requested.emit)
        self.attach = QPushButton("ADJUNTAR", self)
        self.attach.setEnabled(False)
        self.attach.setToolTip("La demo utiliza únicamente texto.")
        self.code_button = QPushButton("CÓDIGO", self)
        self.code_button.setToolTip("Insertar un bloque de código.")
        self.code_button.clicked.connect(self._insert_code)
        self.send = QPushButton("ENVIAR  ›", self)
        self.send.setEnabled(True)
        self.send.setToolTip("Enviar al motor demostrativo local.")
        self.send.setStyleSheet(
            f"QPushButton {{ background: {RED_DARK}; border: 1px solid {RED};"
            f" color: {DIM}; padding: 4px 14px; }}"
            f"QPushButton:disabled {{ background: {PANEL}; color: {DIM};"
            f" border-color: {BORDER_SOFT}; }}"
        )
        for widget in (self.prompts, self.attach, self.code_button, self.send):
            bar.addWidget(widget)
        layout.addLayout(bar)

        self.edit.textChanged.connect(self._update_count)

    def _update_count(self) -> None:
        text = self.edit.toPlainText()
        if len(text) > 4000:
            cursor = self.edit.textCursor()
            position = cursor.position()
            self.edit.setPlainText(text[:4000])
            cursor = self.edit.textCursor()
            cursor.setPosition(min(position, 4000))
            self.edit.setTextCursor(cursor)
            text = self.edit.toPlainText()
        self.count.setText(f"{len(text)} / 4000")

    def _insert_code(self) -> None:
        cursor = self.edit.textCursor()
        cursor.insertText("```\n\n```")
        cursor.movePosition(QTextCursor.MoveOperation.Up)
        self.edit.setTextCursor(cursor)
        self.edit.setFocus()

    def text(self) -> str:
        return self.edit.toPlainText().strip()

    def set_text(self, text: str) -> None:
        self.edit.setPlainText(text)
        self.edit.moveCursor(QTextCursor.MoveOperation.End)

    def append_text(self, text: str) -> None:
        current = self.edit.toPlainText()
        prefix = "\n\n" if current.strip() else ""
        self.edit.setPlainText(current + prefix + text)
        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        self.edit.setFocus()
