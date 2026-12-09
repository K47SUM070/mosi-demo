"""Superprompt Studio MOSI 3.2 — Editor estructurado con plantillas persistentes."""

from __future__ import annotations

import json
from pathlib import Path
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QInputDialog,
    QLabel, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)

from mosi_data.database import db
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_DARK, TEXT, WHITE, font,
)
from ui3.widgets.common import label
from ui3.version import SHORT, EDITION_LABEL


# Campos del superprompt extendidos
SUPERPROMPT_FIELDS = (
    ("title", "Título"),
    ("objective", "Objetivo"),
    ("context", "Contexto"),
    ("scope", "Alcance"),
    ("restrictions", "Restricciones"),
    ("tools", "Herramientas permitidas"),
    ("files", "Archivos relacionados"),
    ("procedure", "Procedimiento"),
    ("acceptance", "Criterios de aceptación"),
    ("expected", "Resultado esperado"),
)


class SuperpromptTemplate:
    """Representa una plantilla de superprompt."""

    def __init__(self, id: int = None, name: str = "", data: dict = None):
        self.id = id
        self.name = name
        self.data = data or {k: "" for k, _ in SUPERPROMPT_FIELDS}

    def to_markdown(self) -> str:
        lines = [f"# {self.data.get('title', self.name or 'Superprompt')}"]
        for key, label in SUPERPROMPT_FIELDS:
            if key == "title":
                continue
            value = self.data.get(key, "").strip()
            lines.append(f"\n## {label}\n\n{value or '—'}")
        return "\n".join(lines)

    @classmethod
    def from_markdown(cls, md: str, name: str = "") -> 'SuperpromptTemplate':
        data = {k: "" for k, _ in SUPERPROMPT_FIELDS}
        current_key = "title"
        current_value = []
        for line in md.splitlines():
            if line.startswith("## "):
                # Guardar valor anterior
                if current_key != "title":
                    data[current_key] = "\n".join(current_value).strip()
                # Nuevo campo
                label = line[3:].strip()
                current_key = next((k for k, l in SUPERPROMPT_FIELDS if l == label), "expected")
                current_value = []
            elif line.startswith("# "):
                data["title"] = line[2:].strip()
            else:
                current_value.append(line)
        if current_key != "title":
            data[current_key] = "\n".join(current_value).strip()
        return cls(name=name or data.get("title", "Sin título"), data=data)


class SuperpromptStudio(QDialog):
    """Studio completo de superprompts con plantillas persistentes."""

    template_saved = pyqtSignal(dict)  # template data
    template_loaded = pyqtSignal(str)  # markdown text

    def __init__(self, composer, parent=None):
        super().__init__(parent)
        self.composer = composer
        self.setWindowTitle(SHORT + " · Superprompt Studio")
        self.setMinimumSize(800, 450)
        area = self.screen().availableGeometry()
        self.resize(min(1000, area.width() - 40), min(650, area.height() - 60))
        self.setStyleSheet(f"QDialog {{ background: {BG}; }}")

        self.current_template: SuperpromptTemplate | None = None
        self.templates_list: list[SuperpromptTemplate] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)

        # Header
        header = QHBoxLayout()
        title = QLabel("SUPERPROMPT STUDIO · " + EDITION_LABEL, self)
        title.setStyleSheet(f"color: {RED}; font-family: 'DejaVu Sans Mono'; font-size: 13pt; font-weight: bold;")
        header.addWidget(title)
        header.addStretch(1)
        layout.addLayout(header)

        # Tabs principales
        self.tabs = QTabWidget(self)
        self.tabs.setDocumentMode(True)
        layout.addWidget(self.tabs, 1)

        self.tabs.addTab(self._templates_tab(), "PLANTILLAS")
        self.tabs.addTab(self._editor_tab(), "EDITOR")
        self.tabs.addTab(self._examples_tab(), "EJEMPLOS")

        # Footer
        footer = QHBoxLayout()
        footer.addStretch(1)
        close = QPushButton("CERRAR", self)
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        layout.addLayout(footer)

        self._load_templates()

    def _templates_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QHBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(8)

        # Lista de plantillas
        left = QWidget(page)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(5)
        left_layout.addWidget(self._caption("PLANTILLAS GUARDADAS"))

        self.templates_list_widget = QListWidget(left)
        self.templates_list_widget.itemClicked.connect(self._on_template_clicked)
        self.templates_list_widget.itemDoubleClicked.connect(self._on_template_double_clicked)
        self.templates_list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.templates_list_widget.customContextMenuRequested.connect(self._show_template_menu)
        left_layout.addWidget(self.templates_list_widget, 1)

        # Botones de lista
        list_btns = QHBoxLayout()
        new_btn = QPushButton("NUEVA PLANTILLA")
        new_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 10px;")
        new_btn.clicked.connect(self._new_template)
        list_btns.addWidget(new_btn)
        import_btn = QPushButton("IMPORTAR MD")
        import_btn.clicked.connect(self._import_template)
        list_btns.addWidget(import_btn)
        export_btn = QPushButton("EXPORTAR MD")
        export_btn.clicked.connect(self._export_template)
        list_btns.addWidget(export_btn)
        left_layout.addLayout(list_btns)

        layout.addWidget(left, 1)

        # Vista previa
        right = QWidget(page)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(5)
        right_layout.addWidget(self._caption("VISTA PREVIA"))
        self.template_preview = QPlainTextEdit(right)
        self.template_preview.setReadOnly(True)
        self.template_preview.setStyleSheet(f"background: {BG_DEEP}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt;")
        right_layout.addWidget(self.template_preview, 1)

        preview_btns = QHBoxLayout()
        load_btn = QPushButton("CARGAR EN EDITOR")
        load_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 12px;")
        load_btn.clicked.connect(self._load_selected_template)
        preview_btns.addWidget(load_btn)
        insert_btn = QPushButton("INSERTAR EN COMPOSITOR")
        insert_btn.clicked.connect(self._insert_preview_to_composer)
        preview_btns.addWidget(insert_btn)
        right_layout.addLayout(preview_btns)

        layout.addWidget(right, 2)
        return page

    def _editor_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        layout.addWidget(self._caption("EDITOR ESTRUCTURADO · CAMPOS DEL SUPERPROMPT"))

        # Formulario
        self.editor_scroll = QScrollArea()
        self.editor_scroll.setWidgetResizable(True)
        self.editor_scroll.setMinimumSize(0, 0)
        content = QWidget()
        form = QFormLayout(content)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(4)
        self.fields: dict[str, QPlainTextEdit] = {}

        for key, label_text in SUPERPROMPT_FIELDS:
            if key == "title":
                field = QComboBox(page)  # Usar combo para seleccionar plantilla base
                field.setEditable(True)
                field.setPlaceholderText("Título del superprompt")
                field.setMinimumWidth(400)
                form.addRow(self._field_label(label_text), field)
                self.title_field = field
                continue
            field = QPlainTextEdit(page)
            field.setFixedHeight(70)
            field.setPlaceholderText(f"{label_text}…")
            self.fields[key] = field
            form.addRow(self._field_label(label_text), field)

        self.editor_scroll.setWidget(content)
        layout.addWidget(self.editor_scroll, 1)

        # Botones de acción
        actions = QHBoxLayout()
        actions.addStretch(1)

        self.save_btn = QPushButton("GUARDAR PLANTILLA")
        self.save_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 6px 16px; font-weight: bold;")
        self.save_btn.clicked.connect(self._save_template)
        actions.addWidget(self.save_btn)

        self.duplicate_btn = QPushButton("DUPLICAR")
        self.duplicate_btn.clicked.connect(self._duplicate_template)
        actions.addWidget(self.duplicate_btn)

        self.preview_btn = QPushButton("VISTA PREVIA")
        self.preview_btn.clicked.connect(self._preview)
        actions.addWidget(self.preview_btn)

        self.insert_btn = QPushButton("INSERTAR EN COMPOSITOR")
        self.insert_btn.setStyleSheet(f"background: {GREEN}; border: 1px solid {GREEN}; color: {BG}; padding: 6px 16px; font-weight: bold;")
        self.insert_btn.clicked.connect(self._insert_to_composer)
        actions.addWidget(self.insert_btn)

        layout.addLayout(actions)
        return page

    def _examples_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        layout.addWidget(self._caption("EJEMPLOS DE SUPERPROMPTS · CLIC PARA CARGAR"))

        self.examples_list = QListWidget(page)
        examples = self._get_builtin_examples()
        for ex in examples:
            item = QListWidgetItem(f"{ex['name']}  ·  {ex['description']}")
            item.setData(Qt.ItemDataRole.UserRole, ex['template'])
            item.setToolTip(ex['description'])
            self.examples_list.addItem(item)
        self.examples_list.itemDoubleClicked.connect(self._load_example)
        layout.addWidget(self.examples_list, 1)

        return page

    @staticmethod
    def _caption(text: str) -> QLabel:
        widget = QLabel(text)
        widget.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; font-weight: bold;")
        return widget

    @staticmethod
    def _field_label(text: str) -> QLabel:
        widget = QLabel(text)
        widget.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 8pt;")
        return widget

    def _get_builtin_examples(self) -> list[dict]:
        return [
            {
                "name": "Analista de Código",
                "description": "Revisa código por bugs, seguridad y mejores prácticas",
                "template": SuperpromptTemplate(name="Analista de Código", data={
                    "title": "Analista de Código Senior",
                    "objective": "Revisar el código proporcionado identificando bugs, vulnerabilidades de seguridad, problemas de rendimiento y violaciones de mejores prácticas.",
                    "context": "El código puede ser de cualquier lenguaje. Se asume contexto de revisión de PR o auditoría técnica.",
                    "scope": "Análisis estático sin ejecutar el código. Enfocar en: corrección, seguridad, rendimiento, mantenibilidad, testing.",
                    "restrictions": "No modificar el código. Solo reportar hallazgos con severidad y ubicación. No inventar funcionalidad no presente.",
                    "tools": "Linters estáticos, analizadores de dependencias, grep/ripgrep para patrones",
                    "files": "Archivos de código fuente, configuración de build, tests existentes",
                    "procedure": "1. Leer arquitectura general. 2. Identificar puntos de entrada. 3. Analizar flujo de datos. 4. Verificar manejo de errores. 5. Comprobar seguridad (inyección, auth, crypto). 6. Revisar rendimiento (complejidad, queries N+1). 7. Verificar tests y documentación.",
                    "acceptance": "Informe con hallazgos categorizados por severidad (Crítico/Alto/Medio/Bajo), ubicación (archivo:línea), descripción y recomendación.",
                    "expected": "Documento Markdown estructurado listo para revisión de equipo."
                }),
            },
            {
                "name": "Arquitecto de Sistemas",
                "description": "Diseña arquitectura para nuevo sistema o migración",
                "template": SuperpromptTemplate(name="Arquitecto de Sistemas", data={
                    "title": "Arquitecto de Sistemas - Diseño Técnico",
                    "objective": "Crear documento de arquitectura técnica para un nuevo sistema o migración, cubriendo componentes, interfaces, datos, infraestructura y operaciones.",
                    "context": "Proyecto greenfield o brownfield. Stakeholders: desarrollo, ops, seguridad, negocio. Requisitos funcionales y no funcionales conocidos.",
                    "scope": "Arquitectura de alto nivel + decisiones clave (ADR). Incluir diagramas C4 (contexto, contenedores, componentes).",
                    "restrictions": "Decisiones deben ser justificadas con trade-offs. Preferir estándares abiertos. Documentar supuestos.",
                    "tools": "Diagramas Mermaid/PlantUML, ADR template, threat modeling STRIDE",
                    "files": "Requisitos, RFCs previos, diagramas existentes, catálogo de servicios",
                    "procedure": "1. Recopilar requisitos y restricciones. 2. Definir contextos acotados. 3. Diseñar contenedores y comunicación. 4. Modelo de datos. 5. Seguridad y compliance. 6. Observabilidad. 7. CI/CD y deployment. 8. ADRs para decisiones clave.",
                    "acceptance": "Documento aprobado por tech lead y security. Diagramas renderizables. ADRs numerados.",
                    "expected": "Architecture Decision Record (ADR) + Diagramas C4 + Especificación de APIs + Plan de migración (si aplica)."
                }),
            },
            {
                "name": "Investigador Técnico",
                "description": "Investiga y sintetiza información técnica de múltiples fuentes",
                "template": SuperpromptTemplate(name="Investigador Técnico", data={
                    "title": "Investigador Técnico - Síntesis de Estado del Arte",
                    "objective": "Investigar un tema técnico específico, recopilar fuentes autoritativas, sintetizar hallazgos y presentar conclusiones accionables.",
                    "context": "Tema emergente o decisión tecnológica pendiente. Fuentes: papers, docs oficiales, blogs de ingeniería, RFCs, código abierto.",
                    "scope": "Revisión bibliográfica técnica. Comparativa de alternativas. Recomendación con justificación.",
                    "restrictions": "Citar fuentes con URLs/DOIs. Distinguir hechos de opiniones. Indicar fecha de consulta (tecnología cambia rápido).",
                    "tools": "Google Scholar, Semantic Search, GitHub trending, release notes, changelogs",
                    "files": "Papeles PDF, documentación oficial, issues/discussions relevantes, benchmarks publicados",
                    "procedure": "1. Definir pregunta de investigación. 2. Búsqueda sistemática (últimos 2 años). 3. Filtrar por relevancia/autoridad. 4. Extraer claims clave. 5. Comparar alternativas (tabla). 6. Identificar gaps. 7. Formular recomendación.",
                    "acceptance": "Mínimo 5 fuentes primarias. Tabla comparativa. Recomendación con nivel de confianza. Riesgos identificados.",
                    "expected": "Informe técnico ejecutivo + anexo con fuentes completas + tabla comparativa."
                }),
            },
            {
                "name": "Response to Incident",
                "description": "Guía estructurada para respuesta a incidente de seguridad/operaciones",
                "template": SuperpromptTemplate(name="Response to Incident", data={
                    "title": "Playbook Respuesta a Incidente",
                    "objective": "Guiar la respuesta coordinada a un incidente de seguridad o interrupción de servicio, minimizando impacto y tiempo de resolución.",
                    "context": "Incidente activo confirmado. Equipo de respuesta reunido. Comunicación a stakeholders iniciada.",
                    "scope": "Detección → Análisis → Contención → Erradicación → Recuperación → Lecciones aprendidas (NIST 800-61).",
                    "restrictions": "No destruir evidencia. Documentar todo con timestamps. Escalar según matriz de severidad. Comunicar solo hechos confirmados.",
                    "tools": "SIEM, logs centralizados, forensic tools, runbooks, war room comms",
                    "files": "Alertas, logs relevantes, runbooks aplicables, contactos de escalación",
                    "procedure": "1. Confirmar y clasificar severidad (SEV-1/2/3). 2. Activar war room. 3. Contención inmediata (aislar, bloquear). 4. Análisis forense (causa raíz). 5. Erradicación (parche, rotar credenciales). 6. Recuperación verificada. 7. Post-mortem blameless en 48h.",
                    "acceptance": "Incidente resuelto sin recurrencia. Post-mortem publicado. Acciones correctivas asignadas con due dates.",
                    "expected": "Timeline incidente + Análisis causa raíz (5 Whys) + Plan acciones correctivas + Comunicación stakeholders."
                }),
            },
        ]

    # --- Gestión de plantillas ---

    def _load_templates(self):
        """Carga plantillas desde la base de datos (settings JSON)."""
        self.templates_list_widget.clear()
        self.templates_list = []
        data = db.get_setting("superprompt_templates", "[]")
        try:
            templates_data = json.loads(data)
            for t in templates_data:
                tmpl = SuperpromptTemplate(id=t.get("id"), name=t["name"], data=t["data"])
                self.templates_list.append(tmpl)
                self.templates_list_widget.addItem(QListWidgetItem(f"{tmpl.name}"))
        except Exception:
            pass
        # Actualizar combo en editor
        self._refresh_title_combo()

    def _save_templates(self):
        data = [{"id": t.id, "name": t.name, "data": t.data} for t in self.templates_list]
        db.set_setting("superprompt_templates", json.dumps(data, ensure_ascii=False))

    def _refresh_title_combo(self):
        current = self.title_field.currentText()
        self.title_field.blockSignals(True)
        self.title_field.clear()
        self.title_field.addItem("")  # Vacío para nuevo
        for t in self.templates_list:
            self.title_field.addItem(t.name)
        if current:
            idx = self.title_field.findText(current)
            if idx >= 0:
                self.title_field.setCurrentIndex(idx)
        self.title_field.blockSignals(False)

    def _on_template_clicked(self, item: QListWidgetItem):
        idx = self.templates_list_widget.row(item)
        if 0 <= idx < len(self.templates_list):
            tmpl = self.templates_list[idx]
            self.template_preview.setPlainText(tmpl.to_markdown())
            self.current_template = tmpl

    def _on_template_double_clicked(self, item: QListWidgetItem):
        self._load_selected_template()

    def _show_template_menu(self, pos):
        item = self.templates_list_widget.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        menu.setStyleSheet(f"QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; }} QMenu::item:selected {{ background: {RED_DARK}; color: {WHITE}; }}")
        edit = menu.addAction("Editar")
        dup = menu.addAction("Duplicar")
        exp = menu.addAction("Exportar Markdown")
        delete = menu.addAction("Eliminar")
        action = menu.exec(self.templates_list_widget.mapToGlobal(pos))
        idx = self.templates_list_widget.row(item)
        if action == edit:
            self._load_template_to_editor(idx)
        elif action == dup:
            self._duplicate_template_at(idx)
        elif action == exp:
            self._export_template_at(idx)
        elif action == delete:
            self._delete_template_at(idx)

    def _load_template_to_editor(self, idx: int):
        if 0 <= idx < len(self.templates_list):
            tmpl = self.templates_list[idx]
            self.current_template = tmpl
            self.title_field.setCurrentText(tmpl.name)
            for key, _ in SUPERPROMPT_FIELDS:
                if key == "title":
                    continue
                if key in self.fields:
                    self.fields[key].setPlainText(tmpl.data.get(key, ""))
            self.tabs.setCurrentIndex(1)  # Ir a editor

    def _load_selected_template(self):
        item = self.templates_list_widget.currentItem()
        if item:
            self._load_template_to_editor(self.templates_list_widget.row(item))

    def _new_template(self):
        self.current_template = None
        self.title_field.setCurrentText("")
        for key, _ in SUPERPROMPT_FIELDS:
            if key == "title":
                continue
            if key in self.fields:
                self.fields[key].clear()
        self.tabs.setCurrentIndex(1)

    def _save_template(self):
        name = self.title_field.currentText().strip() or self.title_field.itemText(0)
        if not name:
            name, ok = QInputDialog.getText(self, "Nueva plantilla", "Nombre de la plantilla:")
            if not ok or not name.strip():
                return
            name = name.strip()

        data = {key: (self.title_field.currentText().strip() if key == "title" else self.fields[key].toPlainText().strip())
                for key, _ in SUPERPROMPT_FIELDS}
        data["title"] = name

        if self.current_template in self.templates_list:
            # Actualizar existente
            self.current_template.name = name
            self.current_template.data = data
        else:
            # Nueva
            self.current_template = SuperpromptTemplate(name=name, data=data)
            self.templates_list.append(self.current_template)
            self.templates_list_widget.addItem(QListWidgetItem(name))

        self._save_templates()
        self._refresh_title_combo()
        QMessageBox.information(self, "Guardado", f"Plantilla '{name}' guardada.")

    def _duplicate_template(self):
        if self.current_template:
            self._duplicate_template_at(self.templates_list.index(self.current_template))

    def _duplicate_template_at(self, idx: int):
        if 0 <= idx < len(self.templates_list):
            src = self.templates_list[idx]
            new_name, ok = QInputDialog.getText(self, "Duplicar", "Nombre para la copia:", text=f"{src.name} (copia)")
            if not ok or not new_name.strip():
                return
            new_tmpl = SuperpromptTemplate(name=new_name.strip(), data=src.data.copy())
            self.templates_list.append(new_tmpl)
            self.templates_list_widget.addItem(QListWidgetItem(new_tmpl.name))
            self._save_templates()
            self._refresh_title_combo()

    def _export_template(self):
        item = self.templates_list_widget.currentItem()
        if item:
            self._export_template_at(self.templates_list_widget.row(item))

    def _export_template_at(self, idx: int):
        if 0 <= idx < len(self.templates_list):
            tmpl = self.templates_list[idx]
            path, _ = QFileDialog.getSaveFileName(self, "Exportar plantilla", f"{tmpl.name}.md", "Markdown (*.md)")
            if path:
                try:
                    Path(path).write_text(tmpl.to_markdown(), encoding="utf-8")
                    QMessageBox.information(self, "Exportado", f"Plantilla exportada a:\n{path}")
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")

    def _import_template(self):
        path, _ = QFileDialog.getOpenFileName(self, "Importar plantilla", "", "Markdown (*.md);;Texto (*.txt)")
        if path:
            try:
                content = Path(path).read_text(encoding="utf-8")
                tmpl = SuperpromptTemplate.from_markdown(content, Path(path).stem)
                self.templates_list.append(tmpl)
                self.templates_list_widget.addItem(QListWidgetItem(tmpl.name))
                self._save_templates()
                self._refresh_title_combo()
                QMessageBox.information(self, "Importado", f"Plantilla '{tmpl.name}' importada.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo importar: {e}")

    def _delete_template_at(self, idx: int):
        if 0 <= idx < len(self.templates_list):
            tmpl = self.templates_list[idx]
            reply = QMessageBox.question(self, "Confirmar", f"¿Eliminar plantilla '{tmpl.name}'?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.templates_list.pop(idx)
                self.templates_list_widget.takeItem(idx)
                self._save_templates()
                self._refresh_title_combo()

    def _preview(self):
        text = self._build_markdown()
        self.template_preview.setPlainText(text)
        self.tabs.setCurrentIndex(0)

    def _build_markdown(self) -> str:
        title = self.title_field.currentText().strip() or "Superprompt sin título"
        lines = [f"# {title}"]
        for key, label in SUPERPROMPT_FIELDS:
            if key == "title":
                continue
            value = self.fields[key].toPlainText().strip()
            lines.append(f"\n## {label}\n\n{value or '—'}")
        return "\n".join(lines)

    def _insert_to_composer(self):
        text = self._build_markdown()
        if self.composer:
            self.composer.append_text(text)
        self.template_loaded.emit(text)
        self.accept()

    def _insert_preview_to_composer(self):
        text = self.template_preview.toPlainText()
        if text.strip() and self.composer:
            self.composer.append_text(text)
        self.template_loaded.emit(text)
        self.accept()

    def _load_example(self, item: QListWidgetItem):
        tmpl: SuperpromptTemplate = item.data(Qt.ItemDataRole.UserRole)
        self.current_template = tmpl
        self.title_field.setCurrentText(tmpl.name)
        for key, _ in SUPERPROMPT_FIELDS:
            if key == "title":
                continue
            if key in self.fields:
                self.fields[key].setPlainText(tmpl.data.get(key, ""))
        self.tabs.setCurrentIndex(1)
