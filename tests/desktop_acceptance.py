"""Aceptación automatizada sobre XFCE/X11 real, no offscreen.

Ejecutar: python3 -B tests/desktop_acceptance.py
Usa exclusivamente un HOME de prueba, sin conexiones de IA ni datos privados.
No sustituye la aceptación visual humana del desarrollador.
"""

import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter

STARTED = perf_counter()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
HOME = Path(tempfile.mkdtemp(prefix="mosi-321-desktop-"))
os.environ.update(HOME=str(HOME), XDG_DATA_HOME=str(HOME / "data"),
                  XDG_CONFIG_HOME=str(HOME / "config"), QT_QPA_PLATFORM="xcb")


def guard(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "subprocess.Popen", "os.system"):
        raise AssertionError(f"Acción externa no autorizada: {event}")
    if event in ("open", "sqlite3.connect") and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if path.is_relative_to(Path("/home/kali/mosi")):
            raise AssertionError("CORE protegido")
        if event == "sqlite3.connect" and not path.is_relative_to(HOME):
            raise AssertionError("SQLite no aislado")


sys.addaudithook(guard)

from PyQt6.QtCore import QPoint, QRect, Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QMessageBox
import psutil

from run_demo_v2 import Window
from ui3.loading import LoadingScreen
from ui3.theme import apply_theme
from ui3.widgets.superprompt_studio import SuperpromptStudio
from mosi_data.database import db
from platforms.metrics import sample


def run():
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs)
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app)
    evidence = ROOT / "docs/evidence-321"
    evidence.mkdir(exist_ok=True)
    result = {"platform": app.platformName(), "home": str(HOME), "checks": [], "captures": []}

    def capture(widget, name):
        widget.raise_()
        widget.activateWindow()
        QTest.qWait(150)
        frame = widget.frameGeometry()
        assert widget.screen().availableGeometry().contains(frame), (name, frame)
        shot = widget.screen().grabWindow(0, frame.x(), frame.y(), frame.width(), frame.height())
        # isVisible() no detecta un screensaver negro sobre el escritorio.
        # No aceptar evidencia vacía aunque la interacción Qt haya pasado.
        image = shot.toImage()
        colors = {image.pixelColor(x, y).rgba()
                  for x in range(0, image.width(), 13)
                  for y in range(0, image.height(), 13)}
        assert len(colors) > 8, f"{name}: captura vacía/oculta; active el escritorio y repita"
        path = evidence / f"desktop-{name}.png"
        assert shot.save(str(path))
        result["captures"].append(str(path.relative_to(ROOT)))

    def visible(widget, window):
        assert widget.isVisible()
        assert window.rect().contains(QRect(widget.mapTo(window, QPoint()), widget.size()))

    boot = LoadingScreen(7)
    boot_started = perf_counter()
    boot.show()
    app.processEvents()
    for index, detail in enumerate(("Python activo", "Qt xcb", "Tema aplicado", "Catálogo local")):
        boot.set_stage_result(index, True, detail)
    snapshot = sample()
    boot.set_telemetry(snapshot)
    boot.set_stage_result(4, bool(snapshot), "Métricas locales")
    boot.set_stage_result(5, (ROOT / "ui3/assets/mini_pau_master.png").is_file(), "Pau P3")
    w = Window("workspace", 7)
    boot.set_stage_result(6, True, w.benchmark)
    boot.set_stage(7, "Esperando introducción")
    initialized = perf_counter()
    result["initialization_seconds_including_imports"] = initialized - STARTED
    result["window_benchmark"] = w.benchmark

    def opened():
        w.show()
        boot.set_stage_result(7, w.isVisible(), "Workspace visible")
        result["cinematic_until_ready_seconds"] = perf_counter() - boot_started
        boot.complete()

    boot.ready.connect(opened)
    boot.mark_initialization_done((initialized - STARTED) * 1000)
    QTest.qWait(600)
    capture(boot, "boot")
    while not boot._ready_emitted and perf_counter() - boot_started < 10:
        QTest.qWait(100)
    assert w.isVisible()
    QTest.qWait(500)
    assert w.screen().availableGeometry().contains(w.frameGeometry())
    result["available_geometry"] = [w.screen().availableGeometry().x(), w.screen().availableGeometry().y(),
                                    w.screen().availableGeometry().width(), w.screen().availableGeometry().height()]
    visible(w.composer.send_btn, w)
    result["checks"].append("Inicio xcb, área útil y compositor visibles")

    edit = w.composer.edit
    edit.setFocus()
    QTest.keyClicks(edit, "hola")
    QTest.mouseClick(w.composer.send_btn, Qt.MouseButton.LeftButton)
    QTest.qWait(220)
    assert "hola" in w.chat.plain_text() and "[DEMO OFFLINE]" in w.chat.plain_text()
    QTest.keyClicks(edit, "/help")
    QTest.keyClick(edit, Qt.Key.Key_Return)
    QTest.qWait(220)
    assert "COMANDOS DISPONIBLES" in w.chat.plain_text()
    result["checks"].append("Escribir hola, Enviar, leer respuesta y /help con Enter")

    # Capturar bienvenida + intercambio, sin inundar las capturas con /help.
    w.chat.clear()
    w.send("hola")
    QTest.qWait(220)
    for mode in ("classic", "workspace", "command"):
        w.set_mode(mode)
        QTest.qWait(100)
        visible(w.composer.send_btn, w)
        if mode == "command":
            assert w.bottom_widget.height() >= 100
        capture(w, mode)
    result["checks"].append("Classic, Workspace y Command Center; Pau/mapa y terminal")

    # Diálogos reales Qt con selección y aceptación automatizadas.
    pending_file = [None]
    modal_timer = QTimer()

    def handle_modal():
        dialog = app.activeModalWidget()
        if isinstance(dialog, QMessageBox):
            dialog.accept()
        elif isinstance(dialog, QFileDialog) and pending_file[0]:
            path = pending_file.pop()
            pending_file.append(None)
            dialog.selectFile(str(path))
            buttons = dialog.findChild(QDialogButtonBox)
            QTest.mouseClick(buttons.button(QDialogButtonBox.StandardButton.Open), Qt.MouseButton.LeftButton)

    modal_timer.timeout.connect(handle_modal)
    modal_timer.start(100)
    w.set_mode("workspace")
    if not w.inspector._collapsed:
        QTest.mouseClick(w.topbar.inspector_btn, Qt.MouseButton.LeftButton)
    assert not w.inspector.isVisible()
    w.navigate("memoria")
    QTest.mouseClick(w.memory_panel.new_btn, Qt.MouseButton.LeftButton)
    QTest.qWait(50)
    editor = w.memory_panel.editor
    QTest.keyClicks(editor.title_edit, "Nota de aceptacion 321")
    QTest.keyClicks(editor.content_edit, "Contenido publico de prueba")
    QTest.mouseClick(editor.save_btn, Qt.MouseButton.LeftButton)
    assert db.search_notes("aceptacion")
    capture(w, "memory")
    result["checks"].append("Crear y guardar nota mediante editor")

    doc = HOME / "documento-aceptacion.md"
    doc.write_text("# Documento publico\n\nPrueba documental xyz321.\n", encoding="utf-8")
    w.navigate("knowledge")
    pending_file[0] = doc
    QTest.mouseClick(w.knowledge_panel.import_btn, Qt.MouseButton.LeftButton)
    QTest.qWait(150)
    assert db.search_documents("xyz321")
    w.knowledge_panel.search_input.setFocus()
    QTest.keyClicks(w.knowledge_panel.search_input, "xyz321")
    QTest.keyClick(w.knowledge_panel.search_input, Qt.Key.Key_Return)
    capture(w, "knowledge")
    result["checks"].append("Importar MD mediante selector real y buscar documento")

    w.navigate("misiones")
    QTest.mouseClick(w.missions_panel.new_btn, Qt.MouseButton.LeftButton)
    QTest.qWait(50)
    mission_editor = w.missions_panel.editor
    QTest.keyClicks(mission_editor.mission_id_edit, "M-ACCEPT-321")
    QTest.keyClicks(mission_editor.title_edit, "Mision publica de prueba")
    QTest.mouseClick(mission_editor.save_btn, Qt.MouseButton.LeftButton)
    assert db.get_mission_by_id("M-ACCEPT-321")
    result["checks"].append("Crear misión, guardar y sincronizar inspector")

    w.navigate("modelos")
    capture(w, "ai-center")
    assert w.ai_center.providers_list.count() >= 1
    result["checks"].append("AI Connection Center renderiza sin consultas externas")
    w.navigate("terminal")
    studio = SuperpromptStudio(w.composer, w)
    studio.show()
    studio.tabs.setCurrentIndex(1)
    studio.title_field.setEditText("Superprompt publico 321")
    QTest.keyClicks(studio.fields["objective"], "Objetivo de aceptacion")
    QTest.mouseClick(studio.save_btn, Qt.MouseButton.LeftButton)
    capture(studio, "superprompt")
    QTest.mouseClick(studio.insert_btn, Qt.MouseButton.LeftButton)
    assert "Objetivo de aceptacion" in w.composer.text()
    result["checks"].append("Editar, guardar e insertar superprompt")
    w.config_panel.intro.setValue(0)
    w.composer.set_text("Borrador persistente 321")
    w.resize(1100, 650)
    QTest.qWait(100)
    visible(w.composer.send_btn, w)

    process = psutil.Process()
    modal_timer.stop()
    process.cpu_percent()
    QTest.qWait(5000)
    result["idle_cpu_percent_one_core"] = process.cpu_percent()
    result["rss_mib"] = process.memory_info().rss / 1024**2
    result["temperature_celsius"] = sample().get("temperature")
    w.close()
    w2 = Window(None, 0)
    w2.show()
    QTest.qWait(100)
    assert not w2.inspector.isVisible()
    assert w2.composer.text() == "Borrador persistente 321"
    assert w2.config_panel.intro.value() == 0
    assert w2.memory_panel.list_widget.count() >= 1
    assert w2.knowledge_panel.list_widget.count() >= 1
    assert w2.missions_panel.list_widget.count() >= 1
    visible(w2.composer.send_btn, w2)
    result["checks"].append("Redimensionar, cerrar, reabrir y recuperar preferencias/datos públicos")
    w2.close()
    modal_timer.stop()
    result["status"] = "PASS (automatizado X11; aceptación humana pendiente)"
    (evidence / "desktop-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    run()
