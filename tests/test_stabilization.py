"""Regresiones 3.2.1: geometría, contratos, aislamiento e interacción real Qt."""

import isolation
import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QPoint, QRect, QSettings, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox

from run_demo_v2 import Window, SETTINGS_APP, SETTINGS_ORG
from demo_data.engine import COMMANDS, DemoEngine, command
from mosi_data import DB_PATH
from mosi_data.database import Database, db
from mosi_security.vault import SecureVault, VaultError
from providers.base import ProviderConfig, ProviderStatus, Message
from providers.registry import ProviderRegistry
from providers.router import AIRouter, Modality
from ui3.theme import apply_theme
from ui3.widgets.ai_connection_center import ProviderListItem, ProviderConfigDialog
from ui3.widgets.superprompt_studio import SuperpromptStudio, SuperpromptTemplate
from ui3.widgets.tools_panel import public_file


class GeometryAndInteraction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP).clear()
        self.w = Window("workspace", 0)
        self.w.show()
        QTest.qWait(30)
        self.addCleanup(self.dispose, self.w)

    def dispose(self, window):
        window.close()
        window.deleteLater()
        self.app.processEvents()

    def assert_inside(self, widget, parent=None):
        parent = parent or self.w
        self.assertTrue(widget.isVisible(), widget.objectName() or type(widget).__name__)
        rect = QRect(widget.mapTo(parent, QPoint()), widget.size())
        self.assertTrue(parent.rect().contains(rect), f"{type(widget).__name__}: {rect}, {parent.rect()}")

    def test_geometry_matrix(self):
        for width, height in ((1280, 720), (1366, 733), (1920, 1080)):
            for mode in ("classic", "workspace", "command"):
                with self.subTest(size=(width, height), mode=mode):
                    self.w.set_mode(mode)
                    self.w.resize(width, height)
                    QTest.qWait(20)
                    self.assertEqual((self.w.width(), self.w.height()), (width, height))
                    self.assert_inside(self.w.composer)
                    self.assert_inside(self.w.composer.send_btn)
                    self.assert_inside(self.w.status_bar)
                    self.assert_inside(self.w.chat.scroll)
                    self.assertGreater(self.w.chat.scroll.height(), 150)
                    self.assertLess(self.w.minimumSizeHint().height(), 500)
                    if mode != "classic":
                        self.assert_inside(self.w.inspector.scroll)
                    if mode == "command":
                        self.assert_inside(self.w.bottom_widget)
                        self.assertGreaterEqual(self.w.bottom_widget.height(), 100)
                        self.assert_inside(self.w.pau)
                        self.assert_inside(self.w.map)

    def test_composer_stays_visible_on_all_pages(self):
        self.w.resize(1280, 720)
        for page in self.w._page_widgets:
            self.w.navigate(page)
            QTest.qWait(10)
            self.assert_inside(self.w.composer.send_btn)
            self.assert_inside(self.w.center_stack)

    def test_markdown_code_table_long_response_height(self):
        text = "## Título\n" + "\n".join(f"Línea {i}: " + "contenido " * 15 for i in range(60))
        text += "\n```python\nprint('seguro')\n```\n| A | B |\n|---|---|\n| uno | dos |\nFIN"
        self.w.chat.append_exchange("MOSI", text)
        QTest.qWait(60)
        message = self.w.chat._messages[-1]["widget"]
        browser = message.browser
        rendered = browser.toPlainText()
        self.assertNotIn("<p", rendered)
        for part in ("Título", "Línea 59", "print('seguro')", "uno", "dos", "FIN"):
            self.assertIn(part, rendered)
        self.assertLess(rendered.index("Línea 59"), rendered.index("print("))
        self.assertGreater(browser.height(), 800)
        self.assertGreaterEqual(browser.height(), browser.document().size().height())
        self.assertGreater(self.w.chat.scroll.verticalScrollBar().maximum(), 100)
        self.assert_inside(self.w.composer.send_btn)
        self.w.resize(1000, 600)
        QTest.qWait(40)
        self.assertGreaterEqual(browser.height(), browser.document().size().height())
        QTest.mouseClick(message.copy_btn, Qt.MouseButton.LeftButton)
        self.assertEqual(self.app.clipboard().text(), text)
        self.assertEqual(json.loads(self.w.chat.to_json())[-1]["body"], text)

    def test_modes_preserve_conversation_draft_model_mission_specialist(self):
        self.w.chat.append_exchange("USUARIO", "conversación conservada")
        self.w.composer.set_text("borrador\nmultilínea")
        self.w._current_specialist = "teo"
        self.w._active_mission = 123
        for mode in ("command", "classic", "workspace"):
            self.w.set_mode(mode)
            self.assertIn("conversación conservada", self.w.chat.plain_text())
            self.assertEqual(self.w.composer.text(), "borrador\nmultilínea")
            self.assertEqual(self.w._current_model, "demo")
            self.assertEqual(self.w._current_specialist, "teo")
            self.assertEqual(self.w._active_mission, 123)

    def test_inspector_scroll_hide_restore_and_preference_per_mode(self):
        self.w.resize(1280, 720)
        self.assertGreater(self.w.inspector.scroll.verticalScrollBar().maximum(), 0)
        self.w._toggle_inspector()
        self.assertFalse(self.w.inspector.isVisible())
        self.w.set_mode("classic")
        self.w.set_mode("workspace")
        self.assertFalse(self.w.inspector.isVisible())
        self.w._toggle_inspector()
        self.assertTrue(self.w.inspector.isVisible())
        self.assert_inside(self.w.composer.send_btn)

    def test_splitter_resizes_panels_without_hiding_composer(self):
        self.w.resize(1366, 733)
        self.w.main_splitter.setSizes([260, 700, 390])
        QTest.qWait(20)
        self.assertGreater(self.w.sidebar.width(), 200)
        self.assertGreater(self.w.inspector.width(), 300)
        self.assert_inside(self.w.composer.send_btn)
        self.w.sidebar.setFocus()
        QTest.keyClick(self.w.sidebar, Qt.Key.Key_Down)
        self.assertTrue(self.w.sidebar.buttons[self.w.sidebar._active].isChecked())
        self.assertGreaterEqual(self.w.sidebar.scroll.verticalScrollBar().maximum(), 0)

    def test_keyboard_enter_ctrl_enter_shift_enter_and_cancel(self):
        edit = self.w.composer.edit
        edit.setFocus()
        self.w.composer.set_text("hola")
        QTest.keyClick(edit, Qt.Key.Key_Return)
        QTest.qWait(150)
        self.assertIn("DEMO OFFLINE", self.w.chat.plain_text())
        self.assertIn("hola", self.w.chat.plain_text())
        self.w.composer.set_text("línea uno")
        QTest.keyClick(edit, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(edit.toPlainText(), "línea uno\n")
        self.w.composer.set_text("/help")
        QTest.keyClick(edit, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
        QTest.qWait(150)
        self.assertIn("COMANDOS DISPONIBLES", self.w.chat.plain_text())
        count = len(self.w.chat._messages)
        self.w.composer.set_text("cancelar respuesta")
        QTest.mouseClick(self.w.composer.send_btn, Qt.MouseButton.LeftButton)
        QTest.mouseClick(self.w.composer.cancel_btn, Qt.MouseButton.LeftButton)
        QTest.qWait(180)
        self.assertFalse(self.w._processing)
        self.assertEqual(len(self.w.chat._messages), count + 2)  # usuario y aviso, sin respuesta tardía
        self.assertIn("cancelado", self.w.chat.plain_text().lower())

    def test_navigation_commands_and_aliases(self):
        pages = {"models": "modelos", "memory": "memoria", "knowledge": "knowledge",
                 "missions": "misiones", "guardian": "guardian", "tools": "herramientas",
                 "settings": "config", "hardware": "hardware"}
        for key, page in pages.items():
            for token in (key, COMMANDS[key]):
                self.w.send("/" + token)
                QTest.qWait(140)
                self.assertEqual(self.w.current_page, page)
                self.assert_inside(self.w.composer.send_btn)

    def test_shortcuts_modes_and_fullscreen(self):
        for index, mode in enumerate(("classic", "workspace", "command"), 1):
            QTest.keyClick(self.w, getattr(Qt.Key, f"Key_{index}"), Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(self.w._mode, mode)
        QTest.keyClick(self.w, Qt.Key.Key_F11)
        self.assertTrue(self.w.isFullScreen())
        QTest.keyClick(self.w, Qt.Key.Key_F11)
        self.assertFalse(self.w.isFullScreen())

    def test_preferences_close_reopen(self):
        self.w._toggle_inspector()
        self.w.composer.set_text("borrador persistente")
        self.w.config_panel.enter_sends.setChecked(False)
        self.w.config_panel.intro.setValue(2)
        self.w.close()
        w2 = Window(None, 0)
        w2.show()
        self.addCleanup(self.dispose, w2)
        self.app.processEvents()
        self.assertEqual(w2.composer.text(), "borrador persistente")
        self.assertFalse(w2.inspector.isVisible())
        self.assertFalse(w2.composer._enter_sends)
        self.assertEqual(w2.config_panel.intro.value(), 2)
        self.assertEqual(w2._mode, "workspace")

    def test_corrupt_or_oversized_geometry_clamped_to_available(self):
        self.w.resize(4000, 3000)
        self.w.move(8000, 8000)
        # El backend offscreen anuncia 800×800; simular el área útil objetivo.
        available = QRect(0, 0, 1366, 733)
        self.w._fit_available(available)
        self.assertTrue(available.contains(self.w.frameGeometry()))
        self.assert_inside(self.w.composer.send_btn)

    def test_memory_note_editor_saves_actual_data(self):
        panel = self.w.memory_panel
        self.w.navigate("memoria")
        panel.new_btn.click()
        panel.editor.title_edit.setText("Nota UI 321")
        panel.editor.content_edit.setPlainText("Contenido verificable")
        panel.editor.save_btn.click()
        note_id = panel.editor.note_id
        self.addCleanup(db.delete_note, note_id, confirm=True)
        self.assertEqual(db.get_note(note_id)["content"], "Contenido verificable")

    def test_mission_editor_save_list_and_inspector(self):
        panel = self.w.missions_panel
        self.w.navigate("misiones")
        panel.new_btn.click()
        panel.editor.mission_id_edit.setText("M-UI-321")
        panel.editor.title_edit.setText("Misión UI")
        panel.editor.save_btn.click()
        QTest.qWait(30)
        mission = db.get_mission_by_id("M-UI-321")
        self.addCleanup(db.delete_mission, mission["id"], confirm=True)
        self.assertEqual(self.w._active_mission, mission["id"])
        self.assertIn("Misión UI", panel.list_widget.item(0).text())
        self.assertEqual(self.w.inspector.mission_panel.title_label.text(), "Misión UI")

    def test_import_md_txt_search_and_viewer(self):
        panel = self.w.knowledge_panel
        self.w.navigate("knowledge")
        with tempfile.TemporaryDirectory(dir=isolation.HOME) as tmp:
            paths = []
            for suffix in ("md", "txt"):
                path = Path(tmp) / f"Documento321.{suffix}"
                path.write_text("Contenido documental verificable xyz321", encoding="utf-8")
                paths.append(str(path))
            with patch.object(QFileDialog, "getOpenFileNames", return_value=(paths, "")), \
                 patch.object(QMessageBox, "information"):
                panel._import_files()
            results = db.search_documents("xyz321")
            self.assertEqual(len(results), 2)
            for doc in results:
                self.addCleanup(db.delete_document, doc["id"], confirm=True)
            panel._show_viewer(results[0]["id"])
            self.assertIn("xyz321", panel.viewer.content_view.toPlainText())

    def test_superprompt_scroll_markdown_roundtrip(self):
        studio = SuperpromptStudio(self.w.composer, self.w)
        self.addCleanup(studio.close)
        studio.show()
        studio.tabs.setCurrentIndex(1)
        QTest.qWait(20)
        self.assertGreater(studio.editor_scroll.verticalScrollBar().maximum(), 0)
        self.assertTrue(studio.rect().contains(QRect(studio.insert_btn.mapTo(studio, QPoint()), studio.insert_btn.size())))
        template = SuperpromptTemplate(name="321", data={"title": "Título único", "objective": "Objetivo de prueba"})
        parsed = SuperpromptTemplate.from_markdown(template.to_markdown())
        self.assertEqual(parsed.data["title"], "Título único")
        self.assertEqual(parsed.data["objective"], "Objetivo de prueba")


class ContractsAndIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_config_migration_and_all_disconnected_provider_types(self):
        registry = ProviderRegistry()
        AIRouter(registry)
        legacy = type("Config", (), {"id": "legacy", "name": "Legacy", "provider_type": "demo"})()
        provider = registry.create_provider(legacy)
        self.assertIsInstance(provider.config, ProviderConfig)
        self.assertEqual(provider.config.model, "")
        self.assertIn("Modelo: —", ProviderListItem(provider).toolTip())
        for kind in registry._provider_classes:
            p = registry.create_provider({"id": "test-" + kind, "name": kind, "provider_type": kind})
            p.set_status(ProviderStatus.DISCONNECTED)
            self.assertIn("disconnected", ProviderListItem(p).toolTip())
            dialog = ProviderConfigDialog(p)
            self.assertTrue(hasattr(dialog, "exec"))
            dialog.close()
        with self.assertRaises(TypeError):
            registry.create_provider({"id": "invalid", "name": "Invalid"})
        with self.assertRaises(TypeError):
            registry.create_provider({"id": "invalid", "name": "Invalid", "provider_type": "demo", "model": 3})

    def test_registry_independent_and_router_initialization_idempotent(self):
        first, second = ProviderRegistry(), ProviderRegistry()
        AIRouter(first)
        demo = first.get_provider("demo-default")
        AIRouter(first)
        self.assertIs(first.get_provider("demo-default"), demo)
        self.assertEqual(second.get_all_providers(), [])

    def test_external_modes_cannot_consume_credits(self):
        router = AIRouter(ProviderRegistry())
        for modality in Modality:
            router.set_modality(modality)
            response = asyncio.run(router.complete([Message("user", "hola")]))
            if modality != Modality.DEMO_OFFLINE:
                self.assertEqual(response.metadata["error"], "external_providers_disabled")
            else:
                self.assertIn("DEMO OFFLINE", response.content)

    def test_commands_all_tokens_and_empty_input(self):
        self.assertGreaterEqual(len(COMMANDS), 26)
        for key, alias in COMMANDS.items():
            for token in (key, alias):
                self.assertEqual(command("/" + token), key)
                response, meta = DemoEngine().process("/" + token, "CPU N/D", "No medido")
                self.assertTrue(response)
                self.assertEqual(meta["command"], key)
        self.assertIsNone(command(""))
        self.assertTrue(DemoEngine().process("", "", "")[0])

    def test_database_and_qsettings_real_isolation(self):
        self.assertTrue(DB_PATH.resolve().is_relative_to(isolation.HOME))
        settings = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP)
        self.assertTrue(Path(settings.fileName()).resolve().is_relative_to(isolation.HOME))
        self.assertFalse(public_file("/tmp/opencode/public.md").is_relative_to(Path("/home/kali/mosi")))
        with self.assertRaises(ValueError):
            public_file("/home/kali/mosi/cli/mosi.py")
        with self.assertRaises(AssertionError):
            Path("/home/kali/mosi/cli/version.py").read_text()

    def test_independent_engines_do_not_share_scenarios(self):
        first, second = DemoEngine(), DemoEngine()
        first.process("/scenario programación", "", "")
        self.assertEqual(first.current_scenario, "programación")
        self.assertIsNone(second.current_scenario)

    def test_vault_wrong_old_password_cannot_change_key(self):
        # PUBLIC PREVIEW: test with in-memory session vault
        # Locking clears session data; test that change_password is disabled and wrong password rejected
        vault = SecureVault(persistent=False)
        vault.unlock_session("test-only")
        vault.set_secret("synthetic", "synthetic-value")
        with self.assertRaises(VaultError):
            vault.change_password("incorrect", "new")
        vault.lock_vault()
        # After lock, session data is cleared (session-only mode)
        self.assertTrue(vault.is_locked())
        vault.unlock_session("test-only")
        self.assertEqual(vault.get_secret("synthetic"), "")  # Session data cleared on lock


class IndependentNotesContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=isolation.HOME)
        self.addCleanup(self.tmp.cleanup)
        self.db = Database(Path(self.tmp.name) / "public-test.db")
        self.addCleanup(self.db.close)

    def test_creation(self):
        note_id = self.db.create_note("Test Note", "Original")
        self.assertIsInstance(note_id, int)
        self.assertEqual(len(self.db.list_notes()), 1)

    def test_reading(self):
        note_id = self.db.create_note("Test Note", "Original")
        self.assertEqual(self.db.get_note(note_id)["content"], "Original")

    def test_update(self):
        note_id = self.db.create_note("Test Note", "Original")
        self.db.update_note(note_id, title="Updated Title", content="Nuevo contenido")
        self.assertEqual(self.db.get_note(note_id)["content"], "Nuevo contenido")

    def test_search_updated_index(self):
        note_id = self.db.create_note("Test Note", "Original")
        self.db.update_note(note_id, title="Updated Title", content="Nuevo contenido")
        self.assertEqual(self.db.search_notes("Nuevo")[0]["id"], note_id)
        self.assertEqual(self.db.search_notes("Original"), [])

    def test_export_current_state_not_history(self):
        note_id = self.db.create_note("Test Note", "Original")
        self.db.update_note(note_id, title="Updated Title", content="Nuevo contenido")
        exported = json.loads(self.db.export_notes("json"))
        self.assertEqual(exported[0]["title"], "Updated Title")
        self.assertEqual(exported[0]["content"], "Nuevo contenido")

    def test_delete_excluded_from_search_and_export(self):
        note_id = self.db.create_note("Test Note", "Original")
        self.db.delete_note(note_id, confirm=True)
        self.assertIsNone(self.db.get_note(note_id))
        self.assertEqual(self.db.search_notes("Original"), [])
        self.assertEqual(json.loads(self.db.export_notes("json")), [])

    def test_guardian_metadata_persists_without_prompt_or_secrets(self):
        from mosi_security.guardian import GuardianPublic, AuthorizationRequest, AuthorizationDecision
        first = GuardianPublic(self.db)
        request = AuthorizationRequest(action="ai_completion", provider="test-only",
                                       data_preview="synthetic-private-prompt", metadata={"api_key": "synthetic-key"})
        self.assertEqual(first.request_authorization(request), AuthorizationDecision.DENY)
        second = GuardianPublic(self.db)
        self.assertEqual(second.get_stats()["denied"], 1)
        self.assertNotIn("synthetic-private-prompt", second.export_log())
        self.assertNotIn("synthetic-key", second.export_log())
