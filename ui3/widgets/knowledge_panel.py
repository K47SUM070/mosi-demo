"""Panel Knowledge Engine MOSI 3.2 — Biblioteca documental con búsqueda FTS5."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QInputDialog, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from mosi_data.database import db
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_DARK, TEXT, WHITE, font,
)
from ui3.widgets.common import TechPanel, label


class DocumentViewer(QWidget):
    """Visor de documento con metadatos."""

    closed = pyqtSignal()
    deleted = pyqtSignal(int)

    def __init__(self, doc_id: int | None = None, parent=None):
        super().__init__(parent)
        self.doc_id = doc_id
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Header
        header = QHBoxLayout()
        header.addWidget(label("DOCUMENTO", RED, 9, bold=True))
        header.addStretch(1)
        self.close_btn = QPushButton("CERRAR")
        self.close_btn.clicked.connect(self.closed.emit)
        header.addWidget(self.close_btn)
        layout.addLayout(header)

        # Metadatos
        meta_row = QHBoxLayout()
        self.title_label = QLabel()
        self.title_label.setStyleSheet(f"color: {WHITE}; font-family: 'DejaVu Sans Mono'; font-size: 10pt; font-weight: bold;")
        meta_row.addWidget(self.title_label)
        meta_row.addStretch(1)
        self.type_label = QLabel()
        self.type_label.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-size: 8pt;")
        meta_row.addWidget(self.type_label)
        self.source_label = QLabel()
        self.source_label.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
        meta_row.addWidget(self.source_label)
        layout.addLayout(meta_row)

        # Contenido
        self.content_view = QPlainTextEdit()
        self.content_view.setReadOnly(True)
        self.content_view.setStyleSheet(
            f"QPlainTextEdit {{ background: {BG}; border: 1px solid {BORDER_SOFT}; "
            f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; padding: 6px; }}"
        )
        layout.addWidget(self.content_view, 1)

        # Footer con acciones
        footer = QHBoxLayout()
        self.export_btn = QPushButton("EXPORTAR")
        self.export_btn.clicked.connect(self._export)
        footer.addWidget(self.export_btn)
        self.delete_btn = QPushButton("ELIMINAR")
        self.delete_btn.setStyleSheet(f"color: {RED};")
        self.delete_btn.clicked.connect(self._delete)
        footer.addWidget(self.delete_btn)
        footer.addStretch(1)
        layout.addLayout(footer)

        if doc_id:
            self._load(doc_id)

    def _load(self, doc_id: int):
        doc = db.get_document(doc_id)
        if doc:
            self.title_label.setText(doc["title"])
            self.content_view.setPlainText(doc["content"])
            self.type_label.setText(f"Tipo: {doc['file_type']}")
            source = doc["source_path"] or "Importado manualmente"
            self.source_label.setText(f"Origen: {source}")

    def _export(self):
        if not self.doc_id:
            return
        doc = db.get_document(self.doc_id)
        if not doc:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar documento", f"{doc['title']}.{doc['file_type']}",
            "Markdown (*.md);;Texto (*.txt);;JSON (*.json)"
        )
        if path:
            try:
                if path.endswith(".json"):
                    import json
                    content = json.dumps(doc, ensure_ascii=False, indent=2)
                else:
                    content = doc["content"]
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "Exportado", f"Documento exportado a:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")

    def _delete(self):
        if self.doc_id:
            reply = QMessageBox.question(
                self, "Confirmar", "¿Eliminar este documento permanentemente?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                db.delete_document(self.doc_id, confirm=True)
                self.deleted.emit(self.doc_id)


class DocumentListItem(QListWidgetItem):
    def __init__(self, doc: dict):
        super().__init__()
        self.doc_data = doc
        self.setText(f"{doc['title']}  ·  {doc['file_type'].upper()}")
        self.setToolTip(f"Origen: {doc['source_path'] or 'Manual'}\n{doc['content'][:150]}...")


class KnowledgePanel(QWidget):
    """Panel principal Knowledge Engine."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(6)

        toolbar.addWidget(label("KNOWLEDGE ENGINE", RED, 9, bold=True))
        toolbar.addStretch(1)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar en documentos... (Enter)")
        self.search_input.setFixedWidth(220)
        self.search_input.setStyleSheet(
            f"QLineEdit {{ background: {BG}; border: 1px solid {BORDER}; "
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; padding: 2px 6px; }}"
        )
        self.search_input.returnPressed.connect(self._search)
        toolbar.addWidget(self.search_input)

        self.type_filter = QComboBox()
        self.type_filter.setFont(font(7))
        self.type_filter.addItem("Todos los tipos", "")
        self.type_filter.addItems(["md", "txt", "log", "json", "csv", "py", "js", "rs", "go"])
        self.type_filter.currentIndexChanged.connect(self._filter_type)
        toolbar.addWidget(self.type_filter)

        self.import_btn = QPushButton("IMPORTAR")
        self.import_btn.setStyleSheet(
            f"QPushButton {{ background: {RED_DARK}; border: 1px solid {RED}; "
            f"color: {WHITE}; padding: 3px 10px; font-family: 'DejaVu Sans Mono'; font-size: 8pt; }}"
        )
        self.import_btn.clicked.connect(self._import_files)
        toolbar.addWidget(self.import_btn)

        self.new_btn = QPushButton("NUEVO DOC")
        self.new_btn.clicked.connect(self._new_document)
        toolbar.addWidget(self.new_btn)

        layout.addLayout(toolbar)

        # Splitter
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        layout.addWidget(self.splitter, 1)

        # Lista
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(
            f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; "
            f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}"
        )
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        self.splitter.addWidget(self.list_widget)

        # Visor (oculto inicialmente)
        self.viewer = None
        self.splitter.setSizes([self.width(), 0])

        # Status
        self.status_label = label("0 documentos", MUTED, 7)
        layout.addWidget(self.status_label)

        self._load_documents()

    def _load_documents(self, file_type: str | None = None, search: str | None = None):
        self.list_widget.clear()
        if search:
            docs = db.search_documents(search)
        elif file_type:
            docs = db.list_documents(file_type=file_type)
        else:
            docs = db.list_documents()
        for doc in docs:
            self.list_widget.addItem(DocumentListItem(doc))
        self.status_label.setText(f"{len(docs)} documentos")

    def _on_item_clicked(self, item: DocumentListItem):
        self._show_viewer(item.doc_data["id"])

    def _show_viewer(self, doc_id: int):
        if self.viewer:
            self.viewer.deleteLater()
        self.viewer = DocumentViewer(doc_id)
        self.viewer.closed.connect(self._hide_viewer)
        self.viewer.deleted.connect(self._on_deleted)
        old = self.splitter.widget(1)
        if old:
            old.deleteLater()
        self.splitter.insertWidget(1, self.viewer)
        self.splitter.setSizes([300, 500])

    def _hide_viewer(self):
        self.splitter.setSizes([self.width(), 0])
        if self.viewer:
            self.viewer.deleteLater()
            self.viewer = None

    def _on_deleted(self, doc_id: int):
        self._load_documents(file_type=self.type_filter.currentData() or None)
        self._hide_viewer()

    def _import_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Importar documentos", "",
            "Documentos (*.md *.txt *.log *.json *.csv *.py *.js *.rs *.go);;Todos (*.*)"
        )
        if not paths:
            return
        imported = 0
        for path in paths:
            try:
                from pathlib import Path
                from ui3.widgets.tools_panel import public_file
                p = public_file(path)
                content = p.read_text(encoding="utf-8")
                file_type = p.suffix.lstrip(".").lower() or "txt"
                db.create_document(
                    title=p.stem,
                    content=content,
                    source_path=str(p),
                    file_type=file_type,
                    metadata={"size": p.stat().st_size, "imported": True}
                )
                imported += 1
            except Exception as e:
                QMessageBox.warning(self, "Error importando", f"{p.name}: {e}")
        if imported:
            self._load_documents(file_type=self.type_filter.currentData() or None)
            QMessageBox.information(self, "Importado", f"{imported} documento(s) importado(s)")

    def _new_document(self):
        title, ok = QInputDialog.getText(self, "Nuevo documento", "Título:")
        if not ok or not title.strip():
            return
        content, ok = QInputDialog.getMultiLineText(self, "Contenido", "Escribí el contenido (Markdown):")
        if not ok:
            return
        file_type, ok = QInputDialog.getItem(self, "Tipo", "Tipo de documento:", ["md", "txt", "log", "json"], 0, False)
        if not ok:
            return
        db.create_document(title.strip(), content, None, file_type, {"manual": True})
        self._load_documents(file_type=self.type_filter.currentData() or None)

    def _search(self):
        query = self.search_input.text().strip()
        self._load_documents(search=query if query else None)

    def _filter_type(self):
        ftype = self.type_filter.currentData()
        self._load_documents(file_type=ftype if ftype else None)

    def _show_context_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; }}
            QMenu::item:selected {{ background: {RED_DARK}; color: {WHITE}; }}
        """)
        view_action = menu.addAction("Ver")
        export_action = menu.addAction("Exportar")
        delete_action = menu.addAction("Eliminar")
        action = menu.exec(self.list_widget.mapToGlobal(pos))
        if action == view_action:
            self._on_item_clicked(item)
        elif action == export_action:
            self._export_document(item.doc_data)
        elif action == delete_action:
            reply = QMessageBox.question(
                self, "Confirmar", "¿Eliminar este documento?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                db.delete_document(item.doc_data["id"], confirm=True)
                self._load_documents(file_type=self.type_filter.currentData() or None)

    def _export_document(self, doc: dict):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar", f"{doc['title']}.{doc['file_type']}",
            "Markdown (*.md);;Texto (*.txt);;JSON (*.json)"
        )
        if path:
            try:
                if path.endswith(".json"):
                    import json
                    content = json.dumps(doc, ensure_ascii=False, indent=2)
                else:
                    content = doc["content"]
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "Exportado", f"Exportado a:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")

    def export_inventory(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar inventario", "inventario_documentos.md",
            "Markdown (*.md);;JSON (*.json)"
        )
        if path:
            try:
                content = db.export_documents_inventory("markdown" if path.endswith(".md") else "json")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "Exportado", f"Inventario exportado a:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")
