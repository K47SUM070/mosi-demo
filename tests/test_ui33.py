"""UI integration with simulated transport: consent, streaming, cancellation."""
import isolation
import asyncio
import time
import unittest
from unittest.mock import Mock
from PyQt6.QtCore import QSettings, QTimer, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from run_demo_v2 import Window, SETTINGS_ORG, SETTINGS_APP
from providers.base import ProviderConfig, ProviderStatus, CompletionResponse
from providers.nvidia_provider import NVIDIAProvider
from providers.conversation import RequestState
from mosi_security.guardian import guardian
from test_transport33 import Content, Response, Session


class SlowContent(Content):
    async def readline(self):
        await asyncio.sleep(0.06)
        return await super().readline()


class UI33(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP).clear()
        guardian.clear_session_allowances()
        self.w = Window("workspace", 0)
        self.w.show()
        QTest.qWait(20)
        self.addCleanup(self.dispose)
        self.response = Response()
        self.response.content = SlowContent(
            b'data: {"model":"actual/server-model","choices":[{"delta":{"content":"primero "}}]}\n\n'
            b'data: {"choices":[{"delta":{"content":"segundo"}}]}\n\n'
            b'data: {"choices":[],"usage":{"total_tokens":7}}\n\ndata: [DONE]\n\n', self.response)
        self.session = Session(self.response)
        self.factory = Mock(return_value=self.session)
        self.key = Mock(return_value="synthetic-ui-secret")
        self.p = NVIDIAProvider(ProviderConfig("nim-ui", "NIM", "nvidia", model="catalog/test"),
                                self.factory, self.key)
        self.p._models = [{"id": "catalog/test", "name": "test", "cost_status": "unknown"},
                          {"id": "catalog/other", "name": "other", "cost_status": "unknown"}]
        self.p.set_status(ProviderStatus.CONNECTED)
        self.w.router.registry._providers[self.p.config.id] = self.p
        self.w._update_model_lists()
        self.w.ai_center.modality_combo.setCurrentIndex(self.w.ai_center.modality_combo.findData("manual"))
        self.w._on_model_change("nim-ui::catalog/test")

    def dispose(self):
        self.w.close()
        self.wait(lambda: not any(w.isRunning() for w in self.w.ai.workers))
        self.w.close()
        self.w.deleteLater()
        self.app.processEvents()

    def wait(self, condition, timeout=3000):
        end = time.monotonic() + timeout / 1000
        while not condition() and time.monotonic() < end:
            QTest.qWait(10)
        self.assertTrue(condition(), "Qt/worker did not reach expected state")

    def authorize(self):
        dialog = self.w._authorization_dialog
        self.assertIsNotNone(dialog)
        self.assertFalse(dialog.buttons["once"].isEnabled())
        dialog.cost_confirmation.setChecked(True)
        dialog.buttons["once"].click()

    def test_shared_router_registry_all_selectors_and_center(self):
        self.assertIs(self.w.ai_center.router, self.w.router)
        self.assertIs(self.w.controller.router, self.w.router)
        self.assertIs(self.w.controller.guardian, guardian)
        for combo in (self.w.topbar.model_selector, self.w.composer.model_combo,
                      self.w.inspector.model_panel.combo):
            self.assertEqual(combo.currentData(), "nim-ui::catalog/test")
        self.w.inspector.model_panel.combo.setCurrentIndex(2)
        for combo in (self.w.topbar.model_selector, self.w.composer.model_combo):
            self.assertEqual(combo.currentData(), "nim-ui::catalog/other")

    def test_denial_and_cancellation_before_io(self):
        self.w.send("do not send")
        self.assertEqual(self.w.ai.state, RequestState.AWAITING_AUTHORIZATION)
        self.factory.assert_not_called()
        self.key.assert_not_called()
        self.w._authorization_dialog.buttons["deny"].click()
        self.assertEqual(self.w.ai.state, RequestState.DENIED)
        self.w.send("cancel this")
        self.w._on_cancel()
        self.assertEqual(self.w.ai.state, RequestState.CANCELLED)
        self.factory.assert_not_called()

    def test_stream_does_not_block_qt_and_no_duplicate_reply(self):
        pulses = []
        timer = QTimer()
        timer.timeout.connect(lambda: pulses.append(1))
        timer.start(10)
        self.addCleanup(timer.stop)
        self.w.send("message")
        request_id = self.w._request.id
        self.assertEqual(self.w._request.operation.request_id, request_id)
        self.authorize()
        self.wait(lambda: not self.w._processing)
        self.assertGreater(len(pulses), 20)
        replies = [m for m in self.w.chat._messages if m["emitter"].startswith("MOSI · nvidia")]
        self.assertEqual(len(replies), 1)
        self.assertEqual(replies[0]["raw_body"], "primero segundo")
        self.assertIn("actual/server-model", replies[0]["widget"].emitter_label.text())
        self.assertEqual(self.w._last_usage, {"total_tokens": 7})
        self.assertNotIn("DEMO OFFLINE", self.w.ai_status.text())
        self.assertTrue(self.response.closed)
        self.assertEqual(self.factory.call_count, 1)

    def test_cancel_discards_queued_late_events_and_closes_connection(self):
        self.w.send("cancel stream")
        request_id = self.w._request.id
        self.authorize()
        self.wait(lambda: self.w._stream_message is not None)
        self.w._on_cancel()
        count = len(self.w.chat._messages)
        self.w.ai._on_event("response", request_id, CompletionResponse("LATE", "x", "nvidia"))
        self.wait(lambda: not any(w.isRunning() for w in self.w.ai.workers))
        QTest.qWait(100)
        self.assertTrue(self.response.closed)
        self.assertEqual(len(self.w.chat._messages), count)
        self.assertNotIn("LATE", self.w.chat.plain_text())
        self.assertNotIn("segundo", self.w.chat._messages[-2]["raw_body"])

    def test_long_prompt_not_truncated_and_explicit_limit_rejects(self):
        text = "superprompt " * 1500
        self.w.composer.set_text(text)
        self.assertEqual(self.w.composer.edit.toPlainText(), text)
        self.w.send(text)
        self.assertIn(text, self.w._request.operation.payload)
        self.w._on_cancel()
        oversized = "x" * 256001
        self.w.send(oversized)
        self.assertFalse(self.w._processing)
        self.assertEqual(self.w.composer.text(), oversized)
        self.assertIn("no se envió ni recortó", self.w.chat.plain_text())
        self.factory.assert_not_called()

    def test_demo_offline_and_commands_do_not_consume_provider(self):
        self.w.send("/help")
        self.wait(lambda: not self.w._processing)
        self.assertIn("COMANDOS DISPONIBLES", self.w.chat.plain_text())
        self.w.ai_center.modality_combo.setCurrentIndex(0)
        self.w.send("offline")
        self.wait(lambda: not self.w._processing)
        self.assertIn("DEMO OFFLINE", self.w.chat.plain_text())
        self.factory.assert_not_called()
        self.assertIsNone(self.w._authorization_dialog)

    def test_mode_change_revokes_pending_operation(self):
        self.w.send("pending")
        self.w.ai_center.modality_combo.setCurrentIndex(0)
        self.assertIsNone(self.w.ai.current)
        self.assertIsNone(self.w._authorization_dialog)
        self.factory.assert_not_called()
        self.assertEqual(self.w._current_model, "demo")

    def test_safe_close_during_stream(self):
        self.w.send("close")
        self.authorize()
        self.wait(lambda: self.response.open)
        self.w.close()
        self.wait(lambda: not self.w.isVisible())
        self.assertTrue(self.response.closed)
        self.assertFalse(any(worker.isRunning() for worker in self.w.ai.workers))

    def test_connection_menu_keeps_pending_discovery(self):
        self.p.set_status(ProviderStatus.DISCONNECTED)
        self.w.ai_center._toggle_connection(self.p)
        self.assertIsNotNone(self.w._authorization_dialog)
        self.assertEqual(self.w._request.action, "discovery")
        self.factory.assert_not_called()
        self.w._on_cancel()

    def test_revoke_pending_and_next_request_needs_new_consent(self):
        self.w.send("pending revoke")
        self.w._revoke_permissions()
        self.w.send("new pending request")
        self.assertIsNotNone(self.w._authorization_dialog)
        self.assertEqual(self.w.ai.state, RequestState.AWAITING_AUTHORIZATION)
        self.factory.assert_not_called()

    def test_render_budget_preserves_complete_copy_and_export(self):
        text = "x" * 40000
        self.w.chat.append_exchange("USUARIO", text)
        message = self.w.chat._messages[-1]
        self.assertIn("VISTA COMPACTA", message["widget"].browser.toPlainText())
        self.assertEqual(message["raw_body"], text)
        message["widget"].copy_btn.click()
        self.assertEqual(self.app.clipboard().text(), text)
        self.assertIn(text, self.w.chat.to_json())

    def test_repeated_send_close_does_not_leave_owned_threads(self):
        for _ in range(4):
            window = Window("workspace", 0)
            window.show()
            window.send("hola")
            window.close()
            self.wait(lambda: not window.isVisible())
            self.assertFalse(any(worker.isRunning() for worker in window.ai.workers))
            window.deleteLater()
            QTest.qWait(10)

    def test_guardian_panel_observes_and_denies_same_pending_request(self):
        self.w.send("solicitud visible en Guardian")
        panel = self.w.guardian_panel
        self.assertEqual(guardian.get_pending_count(), 1)
        self.assertEqual(panel.pending_badge.text(), "PENDIENTES: 1")
        self.assertEqual(panel.pending_list.count(), 1)
        panel.pending_list.setCurrentRow(0)
        panel._resolve_pending(deny=True)
        self.assertEqual(self.w.ai.state, RequestState.DENIED)
        self.assertIsNone(self.w._authorization_dialog)
        self.assertEqual(guardian.get_pending_count(), 0)
        self.factory.assert_not_called()

    def test_composer_preserves_whitespace_in_authorized_wire_payload(self):
        import json
        text = "    contexto con indentación\n\n"
        self.w.composer.set_text(text)
        self.w.composer._on_send()
        payload = json.loads(self.w._request.operation.payload)
        self.assertEqual(payload["messages"][-1]["content"], text)
        self.assertEqual(self.w.chat._messages[-1]["raw_body"], text)
        self.factory.assert_not_called()
