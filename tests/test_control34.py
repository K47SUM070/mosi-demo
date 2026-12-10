import isolation
import unittest
from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from run_demo_v2 import Window, SETTINGS_ORG, SETTINGS_APP
from mosi_data.database import db


class Selector34(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP).clear()
        db.set_setting("provider_configs", "[]")
        self.w = Window("workspace", 0)
        self.w.show()
        self.w.navigate("modelos")
        QTest.qWait(30)
        self.addCleanup(self.w.close)

    def test_manual_pointer_release_selects_clicked_row_without_hover(self):
        c = self.w.ai_center.modality_combo
        QTest.mouseClick(c, Qt.MouseButton.LeftButton, pos=c.rect().center())
        QTest.qWait(20)
        self.assertTrue(c.view().isVisible())
        index = c.model().index(c.findData("manual"), 0)
        QTest.mouseClick(c.view().viewport(), Qt.MouseButton.LeftButton,
                         pos=c.view().visualRect(index).center())
        self.assertEqual(c.currentData(), "manual")
        self.assertEqual(self.w.router.modality.value, "manual")
        self.assertIn("MANUAL", self.w.ai_status.text())

    def test_modality_keyboard_and_offline_pointer(self):
        c = self.w.ai_center.modality_combo
        c.setFocus()
        QTest.keyClick(c, Qt.Key.Key_Down)
        QTest.keyClick(c, Qt.Key.Key_Down)
        self.assertEqual(c.currentData(), "manual")
        QTest.mouseClick(c, Qt.MouseButton.LeftButton)
        QTest.qWait(20)
        index = c.model().index(0, 0)
        QTest.mouseClick(c.view().viewport(), Qt.MouseButton.LeftButton,
                         pos=c.view().visualRect(index).center())
        self.assertEqual(self.w.router.modality.value, "demo_offline")

    def test_manual_from_composer_and_console_share_gui_state(self):
        self.w.send("/manual")
        self.assertEqual(self.w.router.modality.value, "manual")
        self.assertEqual(self.w.ai_center.modality_combo.currentData(), "manual")
        self.assertIn("MANUAL", self.w.inspector.model_panel.detail.text())
        self.w.console.entry.setText("mode offline")
        self.w.console.submit()
        self.assertEqual(self.w.router.modality.value, "demo_offline")
        self.assertIn("[OK]", self.w.console.output.toPlainText())

    def test_unknown_and_invalid_commands_never_go_to_chat_engine(self):
        from unittest.mock import patch
        with patch.object(self.w.controller, "prepare", side_effect=AssertionError("must not call AI")):
            self.w.send("/does-not-exist")
            self.w.send("/mode manual extra")
            self.w.send("/vault add nvidia super-secret-value")
        self.assertNotIn("super-secret-value", self.w.chat.plain_text())
        self.assertNotIn("super-secret-value", str(self.w.control.events))

    def test_console_completion_history_search_and_float(self):
        self.w.show_control("dock")
        entry = self.w.console.entry
        entry.setText("/man")
        QTest.keyClick(entry, Qt.Key.Key_Tab)
        self.assertTrue(entry.text().startswith("/manual"))
        entry.setText("/status")
        QTest.keyClick(entry, Qt.Key.Key_Return)
        QTest.keyClick(entry, Qt.Key.Key_Up)
        self.assertEqual(entry.text(), "/status")
        count = len(self.w.console.entries)
        self.w.show_control("float")
        self.assertTrue(self.w._console_dialog.isVisible())
        self.w.show_control("dock")
        self.assertEqual(len(self.w.console.entries), count)
        self.assertTrue(self.w.composer.send_btn.isVisible())
        self.w.console.search.setText("not-present")
        self.assertEqual(self.w.console.output.toPlainText(), "")

    def test_provider_first_contact_requires_authorization(self):
        self.w.control.run("/manual")
        self.w.control.run("/provider add nvidia")
        result = self.w.control.run("/connect nvidia")
        self.assertEqual(result.status, "AUTH")
        self.assertIsNotNone(self.w._authorization_dialog)
        self.assertEqual(self.w.ai.state.value, "AWAITING_AUTHORIZATION")
        self.w._on_cancel()

    def test_profile_selection_updates_controller_and_instructions_without_io(self):
        self.w.control.run('/profile select Python')
        self.assertEqual(self.w._current_profile, "Python")
        self.assertIn("Python", self.w.controller.profile_instructions)
        self.assertEqual(self.w.router.modality.value, "demo_offline")
        self.assertIsNone(self.w._authorization_dialog)
        self.w.control.run("/specialists")
        self.assertEqual(self.w.current_page, "especialistas")

    def test_optional_providers_fail_explicitly_and_no_online_auto_connect(self):
        for kind in ("gemini", "codex", "openrouter"):
            self.assertEqual(self.w.control.run("/provider add " + kind).status, "BLOCKED")
        self.assertEqual(self.w.control.run("/online").status, "BLOCKED")
        self.w.control.run("/provider add openai")
        self.w.control.run("/manual")
        self.assertEqual(self.w.control.run("/connect openai").status, "BLOCKED")
        self.assertIsNone(self.w._authorization_dialog)

    def test_nvidia_complete_command_sequence_with_simulated_transport(self):
        import time
        from unittest.mock import Mock
        from test_transport33 import Response, Session
        def wait(condition):
            end = time.monotonic() + 3
            while not condition() and time.monotonic() < end:
                QTest.qWait(10)
            self.assertTrue(condition())
        self.w.control.run("/manual")
        self.w.control.run("/provider add nvidia")
        p = self.w.control.provider("nvidia")
        p._key_getter = Mock(return_value="synthetic-key")
        factory = Mock(return_value=Session(Response(b'{"data":[{"id":"catalog/nvidia-test"}]}')))
        p._session_factory = factory
        self.w.control.run("/providers")
        self.w.control.run("/connect nvidia")
        self.assertEqual(factory.call_count, 0)
        self.w._authorization_dialog.buttons["once"].click()
        wait(lambda: not self.w._processing)
        models = self.w.control.run("/models nvidia")
        self.assertIn("catalog/nvidia-test", str(models.data))
        self.w.control.run("/model catalog/nvidia-test")
        self.w.control.run("/free")
        self.w.send("synthetic request")
        self.assertIsNone(self.w._authorization_dialog)
        self.w.control.availability.record(p, "catalog/nvidia-test", "https://build.nvidia.com/", 40, 60, True)
        wire = (b'data: {"model":"catalog/nvidia-test","choices":[{"delta":{"content":"SYNTHETIC SSE"}}]}\n\n'
                b'data: {"choices":[],"usage":{"total_tokens":4}}\n\ndata: [DONE]\n\n')
        factory.return_value = Session(Response(wire))
        self.w.send("synthetic request")
        self.assertEqual(self.w._request.operation.cost, "free")
        self.w._authorization_dialog.buttons["once"].click()
        wait(lambda: not self.w._processing)
        self.assertIn("SYNTHETIC SSE", self.w.chat.plain_text())
        self.assertEqual(self.w._last_usage, {"total_tokens": 4})
        self.assertEqual(factory.call_count, 2)


class Parser34(unittest.TestCase):
    def test_conversation_not_command(self):
        from mosi_control.parser import parse
        self.assertEqual(parse("manual de programación").kind, "generative")
        self.assertEqual(parse("mode manual", console=True).name, "mode")
        self.assertEqual(parse("/manual").name, "manual")
        self.assertEqual(parse("/desconocido").kind, "unknown")
        self.assertEqual(parse('/model "').kind, "invalid")

    def test_secrets_in_args_rejected_without_echo(self):
        from mosi_control.parser import parse
        parsed = parse("/vault add nvidia nvapi-synthetic")
        self.assertEqual(parsed.kind, "invalid")
        self.assertNotIn("nvapi-synthetic", parsed.error)
