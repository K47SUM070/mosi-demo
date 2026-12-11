import isolation
import unittest
from unittest.mock import patch

from platforms import hardware, metrics


class HardwareFallbacks(unittest.TestCase):
    def setUp(self):
        hardware._static_hardware.cache_clear()
        self.addCleanup(hardware._static_hardware.cache_clear)

    def test_windows_does_not_read_linux_files_or_invent_gpu_memory(self):
        with patch.object(hardware.platform, "system", return_value="Windows"), \
                patch.object(hardware.shutil, "which", return_value=None), \
                patch.object(hardware.Path, "read_text", side_effect=AssertionError("Linux file")):
            info = hardware.hardware_info()
            self.assertEqual(hardware.zram_info(), "N/D")
            self.assertEqual(info["gpu_model"], "N/D")
            self.assertEqual(info["gpu_vram"], "N/D")
            self.assertEqual(info["gpu_type"], "N/D")

    def test_cim_command_is_fixed_noninteractive_and_cached(self):
        def which(name):
            return "powershell.exe" if name == "powershell" else None
        with patch.object(hardware.platform, "system", return_value="Windows"), \
                patch.object(hardware.shutil, "which", side_effect=which), \
                patch.object(hardware, "_run", return_value='{"cpu":"Test CPU","gpu":["Test GPU"]}') as run:
            info = hardware.hardware_info()
            self.assertEqual(info["cpu_model"], "Test CPU")
            self.assertEqual(info["gpu_model"], "Test GPU")
            self.assertEqual(info["gpu_vram"], "N/D")
            hardware.hardware_info()
            run.assert_called_once()
            self.assertIn("-NoProfile", run.call_args.args[0])
            self.assertIn("-NonInteractive", run.call_args.args[0])
            self.assertNotIn("-ComputerName", run.call_args.args[0][-1])

    def test_failed_cim_remains_unknown(self):
        with patch.object(hardware.platform, "system", return_value="Windows"), \
                patch.object(hardware.shutil, "which", return_value="powershell.exe"), \
                patch.object(hardware, "_run", return_value=""):
            self.assertEqual(hardware.hardware_info()["gpu_vram"], "N/D")

    def test_missing_windows_temperature_is_unknown(self):
        with patch.object(metrics.psutil, "sensors_temperatures", create=True,
                          side_effect=AttributeError("not available")):
            self.assertIsNone(metrics.sample()["temperature"])


class PCInfoRendering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_storage_network_refresh_replaces_rows_without_accumulation(self):
        from PyQt6.QtWidgets import QLabel, QProgressBar
        from ui3.widgets import inspector
        with patch.object(inspector, "psutil", None), \
                patch.object(hardware, "hardware_info", return_value={}):
            panel = inspector.PCInfoPanel()
        self.addCleanup(panel.close)
        part = dict(device="TEST", fstype="testfs", mountpoint="TEST-MOUNT",
                    used="1.0 GiB", total="2.0 GiB", free="1.0 GiB", percent="50.0%")
        iface = dict(name="TEST-NET", up=True, speed="N/D", addresses=["TEST-ADDR"])
        for _ in range(2):
            panel._update_storage_section({"partitions": [part]})
            panel._update_network_section({"interfaces": [iface]})
            from PyQt6.QtCore import QCoreApplication, QEvent
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        bars = panel.sections["storage"].findChildren(QProgressBar)
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0].value(), 500)
        texts = [label.text() for label in panel.sections["network"].findChildren(QLabel)]
        self.assertEqual(texts.count("TEST-ADDR"), 1)
        self.assertEqual(panel.sections["storage"].field_labels, {})
        self.assertEqual(panel.sections["network"].field_labels, {})
        # A full refresh AFTER deferred deletion used to dereference a stale
        # QLabel stored in a QVariant, crashing native Qt/Python 3.12.
        with patch.object(inspector, "psutil", None):
            for _ in range(3):
                panel.refresh()
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
