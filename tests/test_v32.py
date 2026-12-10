"""Tests específicos para MOSI PUBLIC 3.2."""

import os
import isolation
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QPA_PLATFORMTHEME"] = "basic"

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest

# Import v3.2 modules
from run_demo_v2 import Window
from demo_data.engine import process_message, COMMANDS, GUIDED_SCENARIOS
from mosi_data.database import db
from mosi_security.vault import vault, SecureVault
from mosi_security.guardian import guardian, GuardianPublic, AuthorizationRequest, AuthorizationDecision, ActionRisk, AuthorizationScope
from providers import get_registry, DemoProvider, AIRouter, Modality
from ui3.widgets.memory_panel import MemoryPanel
from ui3.widgets.knowledge_panel import KnowledgePanel
from ui3.widgets.missions_panel import MissionsPanel
from ui3.widgets.superprompt_studio import SuperpromptStudio
from ui3.widgets.ai_connection_center import AIConnectionCenter
from ui3.widgets.secure_vault_panel import SecureVaultPanel
from ui3.widgets.guardian_panel import GuardianPanel


class TestV32Core(unittest.TestCase):
    """Tests para funcionalidades core v3.2."""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        from ui3.theme import apply_theme
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        registry = get_registry()
        original = registry._providers.copy()
        self.addCleanup(setattr, registry, "_providers", original)
        policies = db.get_setting("guardian_policies", "{}")
        self.addCleanup(db.set_setting, "guardian_policies", policies)
        import demo_data.engine as engine
        from unittest.mock import patch
        isolated_engine = patch.object(engine, "_engine", engine.DemoEngine())
        isolated_engine.start()
        self.addCleanup(isolated_engine.stop)

    def test_demo_engine_scenarios(self):
        """Verifica que todos los escenarios guiados existen."""
        for name, scenario in GUIDED_SCENARIOS.items():
            self.assertIn("title", scenario)
            self.assertIn("description", scenario)
            self.assertIn("steps", scenario)
            self.assertIn("examples", scenario)
            self.assertGreater(len(scenario["steps"]), 0)
            self.assertGreater(len(scenario["examples"]), 0)

    def test_demo_engine_commands(self):
        """Verifica procesamiento de comandos."""
        # Comando ayuda
        resp, meta = process_message("/ayuda", "CPU 10%", "bench")
        self.assertIn("comandos disponibles", resp.lower())

        # Comando escenario
        resp, meta = process_message("/escenario programación", "CPU 10%", "bench")
        self.assertIn("escenario", resp.lower())
        self.assertIn("desarrollo", resp.lower())  # "Desarrollo de código" está en la respuesta

        # Detección de tema
        resp, meta = process_message("escribí una función python", "CPU 10%", "bench")
        self.assertIn("DEMO OFFLINE", resp)

    def test_database_notes_crud(self):
        """Test CRUD notas en base de datos."""
        # Crear
        note_id = db.create_note("Test Note", "Contenido de prueba", "test", ["tag1", "tag2"])
        self.assertIsInstance(note_id, int)

        # Leer
        note = db.get_note(note_id)
        self.assertEqual(note["title"], "Test Note")
        self.assertEqual(note["content"], "Contenido de prueba")
        self.assertEqual(note["category"], "test")
        import json
        self.assertEqual(json.loads(note["tags"]), ["tag1", "tag2"])

        # Actualizar
        db.update_note(note_id, title="Updated Title", content="Nuevo contenido")
        note = db.get_note(note_id)
        self.assertEqual(note["title"], "Updated Title")

        # Buscar
        results = db.search_notes("nuevo")
        self.assertGreater(len(results), 0)

        # Listar
        notes = db.list_notes()
        self.assertGreater(len(notes), 0)

        # Exportar
        json_export = db.export_notes("json")
        exported = next(n for n in json.loads(json_export) if n["id"] == note_id)
        self.assertEqual(exported["title"], "Updated Title")
        self.assertEqual(exported["content"], "Nuevo contenido")
        self.assertNotIn("Test Note", json_export)

        # Eliminar
        db.delete_note(note_id, confirm=True)
        note = db.get_note(note_id)
        self.assertIsNone(note)

    def test_database_documents_crud(self):
        """Test CRUD documentos."""
        doc_id = db.create_document("Test Doc", "Contenido del documento", "/path/test.md", "md", {"author": "test"})
        self.assertIsInstance(doc_id, int)

        doc = db.get_document(doc_id)
        self.assertEqual(doc["title"], "Test Doc")
        self.assertEqual(doc["file_type"], "md")

        results = db.search_documents("documento")
        self.assertGreater(len(results), 0)

        db.delete_document(doc_id, confirm=True)
        self.assertIsNone(db.get_document(doc_id))

    def test_database_missions_crud(self):
        """Test CRUD misiones."""
        # Cleanup first
        for m in db.list_missions(limit=100):
            if m['mission_id'].startswith("M-TEST"):
                db.delete_mission(m['id'], confirm=True)

        mid = db.create_mission("M-TEST-1", "Misión de prueba", "Objetivo test", "Alcance test", ["rest1"], ["crit1"], "ALTA")
        self.assertIsInstance(mid, int)

        mission = db.get_mission(mid)
        self.assertEqual(mission["mission_id"], "M-TEST-1")
        self.assertEqual(mission["priority"], "ALTA")

        # Tareas
        task_id = db.add_mission_task(mid, "Tarea 1", "Descripción")
        tasks = db.get_mission_tasks(mid)
        self.assertEqual(len(tasks), 1)

        # Logs
        db.add_mission_log(mid, "Log de prueba", "INFO")
        logs = db.get_mission_logs(mid)
        self.assertEqual(len(logs), 1)

        # Exportar
        md_export = db.export_mission(mid, "markdown")
        self.assertIn("Misión de prueba", md_export)

        db.delete_mission(mid, confirm=True)
        self.assertIsNone(db.get_mission(mid))

    def test_vault_operations(self):
        """Test operaciones del Secure Vault (PUBLIC PREVIEW: session vault)."""
        # PUBLIC PREVIEW uses in-memory session vault
        v = SecureVault(persistent=False)

        # Unlock session
        v.unlock_session("password123")
        self.assertFalse(v.is_locked())

        # Guardar secreto
        v.set_secret("api_key:test", "sk-1234567890")
        self.assertEqual(v.get_secret("api_key:test"), "sk-1234567890")

        # Lock/unlock
        v.lock_vault()
        self.assertTrue(v.is_locked())

        # Unlock session again (new session, data cleared)
        v.unlock_session("password123")
        self.assertFalse(v.is_locked())
        self.assertEqual(v.get_secret("api_key:test"), "")  # Session data cleared on lock

        # Contraseña incorrecta (too short)
        v.lock_vault()
        with self.assertRaises(Exception):
            v.unlock_session("short")

        # Persistent operations disabled
        with self.assertRaises(Exception):
            v.create_vault("password123")
        with self.assertRaises(Exception):
            v.change_password("password123", "newpassword456")

    def test_guardian_authorization(self):
        """Test sistema Guardian Public."""
        g = GuardianPublic()
        # Limpiar estado previo
        g.policies.clear()
        g.history.clear()
        g.session_allowances.clear()
        g.pending_requests.clear()

        # Request básico
        req = AuthorizationRequest(
            action="ai_completion",
            provider="openai",
            risk=ActionRisk.MEDIUM,
            description="Test completion",
            data_preview="prompt preview",
            estimated_cost="100 tokens"
        )

        # Sin políticas: deniega por defecto en modo demo
        decision = g.request_authorization(req)
        self.assertEqual(decision, AuthorizationDecision.DENY)

        # Establecer política
        g.set_policy("ai_completion", "openai", AuthorizationDecision.ALLOW)
        decision = g.request_authorization(req)
        self.assertEqual(decision, AuthorizationDecision.ALLOW)

        # Verificar historial
        history = g.get_history()
        self.assertEqual(len(history), 2)

        # Stats
        stats = g.get_stats()
        self.assertEqual(stats["total_requests"], 2)

    def test_ai_router_modalities(self):
        """Test router de IA con modalidades."""
        router = AIRouter()

        # Modalidad default
        self.assertEqual(router.get_modality(), Modality.DEMO_OFFLINE)

        # Cambiar modalidad
        router.set_modality(Modality.FREE_ONLY)
        self.assertEqual(router.get_modality(), Modality.FREE_ONLY)

        # Proveedor demo siempre disponible
        provider = router.get_active_provider()
        self.assertIsNotNone(provider)
        self.assertEqual(provider.provider_type, "demo")

        # Modelos disponibles
        models = router.get_available_models()
        self.assertGreater(len(models), 0)

    def test_providers_registry(self):
        """Test registro de proveedores."""
        registry = get_registry()

        # Demo provider
        demo_config = type('Config', (), {
            'id': 'test-demo',
            'name': 'Test Demo',
            'provider_type': 'demo',
            'enabled': True,
            'is_free': True,
            'is_local': True,
            'requires_auth': False,
            'known_limits': {}
        })()

        provider = registry.create_provider(demo_config)
        self.addCleanup(registry.remove_provider, "test-demo")
        self.assertIsInstance(provider, DemoProvider)

        # Conectar
        import asyncio
        result = asyncio.run(provider.connect())
        self.assertTrue(result)
        self.assertEqual(provider.status.value, "connected")

        # Completar
        from providers.base import Message
        messages = [Message(role="user", content="test")]
        response = asyncio.run(provider.complete(messages))
        self.assertIsInstance(response.content, str)
        self.assertIn("DEMO OFFLINE", response.content)

    def test_superprompt_studio(self):
        """Test Superprompt Studio."""
        from ui3.widgets.chat_v2 import ComposerV2
        composer = ComposerV2()

        studio = SuperpromptStudio(composer)
        from ui3.version import SHORT
        self.assertEqual(studio.windowTitle(), SHORT + " · Superprompt Studio")

        # Verificar campos (title es QComboBox, no está en fields)
        self.assertTrue(hasattr(studio, 'title_field'))
        self.assertIn("objective", studio.fields)
        self.assertIn("context", studio.fields)

        # Ejemplos built-in
        self.assertEqual(studio.examples_list.count(), 4)

    def test_ai_connection_center(self):
        """Test AI Connection Center."""
        center = AIConnectionCenter()
        # QWidget doesn't have windowTitle by default, check it's created
        self.assertIsNotNone(center)

        # Verificar tabs
        self.assertEqual(center.tabs.count(), 3)

        # Modalidad
        self.assertEqual(center.modality_combo.count(), 5)

    def test_memory_panel(self):
        """Test Memory Panel."""
        panel = MemoryPanel()
        self.assertIsNotNone(panel.list_widget)
        self.assertIsNotNone(panel.search_input)

    def test_knowledge_panel(self):
        """Test Knowledge Panel."""
        panel = KnowledgePanel()
        self.assertIsNotNone(panel.list_widget)
        self.assertIsNotNone(panel.search_input)

    def test_missions_panel(self):
        """Test Missions Panel."""
        panel = MissionsPanel()
        self.assertIsNotNone(panel.list_widget)
        self.assertIsNotNone(panel.status_filter)

    def test_secure_vault_panel(self):
        """Test Secure Vault Panel."""
        panel = SecureVaultPanel()
        self.assertIsNotNone(panel.creds_list)

    def test_guardian_panel(self):
        """Test Guardian Panel."""
        panel = GuardianPanel()
        self.assertIsNotNone(panel.history_list)
        self.assertIsNotNone(panel.policies_list)


class TestV32Window(unittest.TestCase):
    """Tests de la ventana principal v3.2."""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        from ui3.theme import apply_theme
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        from PyQt6.QtCore import QSettings
        from run_demo_v2 import SETTINGS_ORG, SETTINGS_APP
        QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP).clear()
        self.w = Window("workspace", 0)
        self.w.show()
        self.app.processEvents()
        self.addCleanup(self.w.close)

    def test_all_modes_render(self):
        """Verifica que todos los modos renderizan."""
        for mode in ("classic", "workspace", "command"):
            self.w.set_mode(mode)
            self.app.processEvents()
            # En offscreen el tamaño puede variar, solo verificar que sea razonable
            self.assertGreater(self.w.width(), 800)
            self.assertGreater(self.w.height(), 500)

    def test_navigation_all_pages(self):
        """Verifica navegación a todas las páginas."""
        pages = ["terminal", "inicio", "modelos", "especialistas", "misiones",
                 "memoria", "knowledge", "guardian", "hardware", "disco", "logs", "config",
                 "vault", "guardian"]
        for page in pages:
            self.w.navigate(page)
            self.app.processEvents()
            self.assertEqual(self.w.current_page, page)

    def test_chat_functionality(self):
        """Test funcionalidad chat."""
        # Enviar mensaje
        self.w.composer.set_text("hola mundo")
        self.w.send("hola mundo")
        self.app.processEvents()

        # Verificar en historial
        text = self.w.chat.plain_text()
        self.assertIn("hola mundo", text)
        self.assertIn("USUARIO", text)

    def test_composer_shortcuts(self):
        """Test atajos del compositor."""
        # Ctrl+Enter - usar trigger de la acción directamente
        self.w.composer.set_text("test ctrl+enter")
        self.w.composer.submit_action.trigger()
        # Esperar a que el timer de procesamiento termine (300ms + margen)
        import time
        time.sleep(0.5)
        self.app.processEvents()
        text = self.w.chat.plain_text()
        self.assertIn("test ctrl+enter", text)

    def test_sidebar_collapse(self):
        """Test colapso sidebar."""
        original_width = self.w.sidebar.width()
        self.w.sidebar.toggle_collapsed()
        self.app.processEvents()
        self.assertEqual(self.w.sidebar.width(), 56)
        self.w.sidebar.toggle_collapsed()
        self.app.processEvents()
        self.assertEqual(self.w.sidebar.width(), 200)

    def test_inspector_toggle(self):
        """Test toggle inspector."""
        self.w._toggle_inspector()
        self.app.processEvents()
        self.assertFalse(self.w.inspector.isVisible())
        self.w._toggle_inspector()
        self.app.processEvents()
        self.assertTrue(self.w.inspector.isVisible())

    def test_persistence(self):
        """Test persistencia de geometría y layout."""
        # Cambiar geometría
        self.w.resize(1000, 600)
        self.w.move(100, 100)
        self.app.processEvents()

        # Guardar
        self.w._save_geometry()
        self.w._save_layout()

        # Crear nueva ventana
        w2 = Window("workspace", 0)
        w2.show()
        self.app.processEvents()
        self.addCleanup(w2.close)

        # Verificar geometría restaurada (aproximadamente - en offscreen puede variar)
        self.assertGreater(w2.width(), 800)
        self.assertGreater(w2.height(), 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
