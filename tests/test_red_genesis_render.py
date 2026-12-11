"""Regresiones del render, aisladas de datos y servicios de producción."""
import isolation
import hashlib
import math
import unittest
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtCore import QPointF, QSettings
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

import run_demo_v2
from ui3.widgets.mini_pau import MASTER, MiniPau, MatrixColumn, transparent_character
from ui3.widgets.map import LOCAL_NODE, WorldMap


def changed_pixels(first, second):
    return sum(first.pixel(x, y) != second.pixel(x, y)
               for y in range(first.height()) for x in range(first.width()))


class RenderRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def widget(self, cls, *args, size=(220, 220), **kwargs):
        widget = cls(*args, **kwargs)
        widget.resize(*size)
        widget.show()
        self.app.processEvents()
        self.addCleanup(widget.close)
        return widget

    def still_character(self, variant="full"):
        widget = self.widget(MiniPau, variant)
        widget._anim_timer.stop()
        widget._matrix_columns = []
        widget._matrix_initialized = True
        widget._breath_phase = widget._sway_phase = widget._head_tilt = 0
        widget._blink_state = 0
        return widget

    def test_source_asset_is_untouched_and_character_has_transparency(self):
        before = hashlib.sha256(MASTER.read_bytes()).hexdigest()
        image = transparent_character(str(MASTER))
        self.assertTrue(image.hasAlphaChannel())
        self.assertEqual(image.pixelColor(0, 300).alpha(), 0)
        self.assertEqual(image.pixelColor(160, 300).alpha(), 255)
        self.assertIs(image, transparent_character(str(MASTER)))
        self.assertEqual(before, hashlib.sha256(MASTER.read_bytes()).hexdigest())

    def test_dim_red_background_does_not_survive_inside_opaque_rectangle(self):
        from PyQt6.QtGui import QImage
        source = QImage(str(MASTER))
        image = transparent_character(str(MASTER))
        checked = 0
        for y in range(100, 400):
            for x in range(25):
                color = source.pixelColor(x, y)
                if 36 < color.red() <= 60 and color.green() < 10 and color.blue() < 10:
                    self.assertEqual(image.pixelColor(x, y).alpha(), 0)
                    checked += 1
        self.assertGreater(checked, 5)

    def test_matrix_is_not_hidden_by_frame_or_opaque_sprite(self):
        widget = self.widget(MiniPau, "full", framed=True)
        widget.set_animations_enabled(False)
        column = MatrixColumn(16, widget.width(), widget.height())
        column.y = 170
        column.chars = list("MOSIMOSI")
        column.brightness = [255] * 8
        column.trail_length = 8
        widget._matrix_columns = [column]
        widget._matrix_initialized = True
        image = widget.grab().toImage()
        red = 0
        for y in range(20, 180):
            for x in range(6, 42):
                color = image.pixelColor(x, y)
                red += color.red() > 60 and color.red() > 2 * max(color.green(), color.blue())
        self.assertGreater(red, 20)

    def test_character_itself_moves_with_matrix_frozen(self):
        widget = self.still_character()
        before = widget.grab().toImage()
        widget._breath_phase = math.pi / 2
        widget._sway_phase = math.pi
        widget._head_tilt = .07
        after = widget.grab().toImage()
        self.assertGreater(changed_pixels(before, after), 100)
        self.assertEqual(before.pixel(10, 100), after.pixel(10, 100))

    def test_blink_is_drawn_above_portrait_and_finishes(self):
        widget = self.still_character("portrait")
        before = widget.grab().toImage()
        widget._blink_state = 2
        widget._blink_timer = .15
        after = widget.grab().toImage()
        self.assertGreater(changed_pixels(before, after), 20)
        self.assertLess(after.pixelColor(129, 99).green(), before.pixelColor(129, 99).green())
        widget._blink_state = 0
        widget._blink_timer = 0
        widget._next_blink = 0
        widget._animation_tick()
        self.assertEqual(widget._blink_state, 1)
        for _ in range(6):
            widget._animation_tick()
        self.assertEqual(widget._blink_state, 0)

    def test_hidden_reduced_and_disabled_widgets_do_not_run_timers(self):
        for cls, timer_name in ((MiniPau, "_anim_timer"), (WorldMap, "_pulse_timer")):
            with self.subTest(widget=cls.__name__):
                widget = self.widget(cls)
                timer = getattr(widget, timer_name)
                self.assertTrue(timer.isActive())
                widget.hide()
                self.assertFalse(timer.isActive())
                widget.show()
                self.assertTrue(timer.isActive())
                widget.set_reduced(True)
                self.assertFalse(timer.isActive())
                widget.set_reduced(False)
                self.assertTrue(timer.isActive())
                widget.set_animations_enabled(False)
                widget.set_reduced(True)
                widget.set_reduced(False)
                self.assertFalse(timer.isActive())

    def test_map_pulses_without_rebuilding_land_cache(self):
        widget = self.widget(WorldMap, size=(420, 180))
        widget._pulse_timer.stop()
        widget._phase = 0
        first = widget.grab().toImage()
        cache = widget._base.cacheKey()
        widget._phase = .4
        second = widget.grab().toImage()
        self.assertEqual(cache, widget._base.cacheKey())
        self.assertGreater(changed_pixels(first, second), 20)
        self.assertEqual(first.pixel(10, 30), second.pixel(10, 30))

    def test_reduced_map_keeps_green_argentina_core(self):
        widget = self.widget(WorldMap, size=(420, 180))
        widget.set_reduced(True)
        image = widget.grab().toImage()
        point = widget._project(*LOCAL_NODE, widget._plot())
        color = image.pixelColor(round(point.x()), round(point.y()))
        self.assertGreater(color.green(), 2 * color.red())
        self.assertGreater(color.green(), 2 * color.blue())
        self.assertFalse(widget._pulse_timer.isActive())

    def test_land_micropoints_are_present_in_cached_africa(self):
        widget = self.widget(WorldMap, size=(520, 240))
        widget.set_reduced(True)
        widget.grab()
        image = widget._base.toImage()
        africa = widget._continent_paths["africa"]
        dots = 0
        for y in range(image.height()):
            for x in range(image.width()):
                if africa.contains(QPointF(x, y)) and image.pixelColor(x, y).red() > 40:
                    dots += 1
        self.assertGreater(dots, 40)

    def test_thermal_pause_resumes_on_cooling_and_demo_stays_internal(self):
        QSettings(run_demo_v2.SETTINGS_ORG, run_demo_v2.SETTINGS_APP).clear()
        values = {"temperature": 60, "cpu_percent": 0}
        with patch.object(run_demo_v2, "sample", return_value=values):
            window = run_demo_v2.Window("command", 0)
            window.show()
            self.app.processEvents()
            try:
                self.assertTrue(window.pau._anim_timer.isActive())
                values["temperature"] = 75
                window.refresh()
                self.assertTrue(window.pau._reduced)
                self.assertFalse(window.pau._anim_timer.isActive())
                self.assertFalse(window.map._pulse_timer.isActive())
                values["temperature"] = 60
                window.refresh()
                self.assertFalse(window.pau._reduced)
                self.assertTrue(window.pau._anim_timer.isActive())
                self.assertTrue(window.map._pulse_timer.isActive())
                values["temperature"] = None
                window.refresh()
                self.assertEqual(window.pau._anim_timer.interval(), 250)
                self.assertEqual(window.map._pulse_timer.interval(), 250)
                self.assertFalse(window.pau._reduced)
                self.assertTrue(window.pau._anim_timer.isActive())
                self.assertEqual(window._current_model, "demo")
                self.assertNotIn("\ndemo", window.inspector.model_panel.detail.text().lower())
                self.assertIn("NO IA GENERATIVA", window.inspector.model_panel.detail.text())
                self.assertEqual(window.composer.model_combo.currentData(), "demo")
            finally:
                window.close()
                window.deleteLater()
                self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
