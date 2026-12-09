"""MOSI PUBLIC 3.2 — Monitoreo de rendimiento y benchmarks."""

from __future__ import annotations

import time
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Optional

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


@dataclass
class PerfSample:
    timestamp: float
    cpu_percent: float
    memory_mb: float
    memory_percent: float


class PerformanceMonitor:
    """Monitor de rendimiento en background thread."""

    def __init__(self, interval: float = 1.0):
        self.interval = interval
        self._samples: list[PerfSample] = []
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._process = psutil.Process() if HAS_PSUTIL else None

    def start(self):
        if self._running:
            return
        self._running = True
        self._samples.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> list[PerfSample]:
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        with self._lock:
            return list(self._samples)

    def _run(self):
        while self._running:
            sample = self._take_sample()
            with self._lock:
                self._samples.append(sample)
            time.sleep(self.interval)

    def _take_sample(self) -> PerfSample:
        if not HAS_PSUTIL or not self._process:
            return PerfSample(time.time(), 0.0, 0.0, 0.0)
        try:
            cpu = self._process.cpu_percent()
            mem = self._process.memory_info()
            mem_mb = mem.rss / (1024 * 1024)
            mem_pct = self._process.memory_percent()
            return PerfSample(time.time(), cpu, mem_mb, mem_pct)
        except Exception:
            return PerfSample(time.time(), 0.0, 0.0, 0.0)

    def get_summary(self) -> dict:
        with self._lock:
            samples = list(self._samples)
        if not samples:
            return {"cpu_avg": 0, "cpu_max": 0, "mem_avg_mb": 0, "mem_max_mb": 0, "mem_avg_pct": 0, "duration_s": 0}
        cpu_vals = [s.cpu_percent for s in samples]
        mem_vals = [s.memory_mb for s in samples]
        mem_pct_vals = [s.memory_percent for s in samples]
        return {
            "cpu_avg": sum(cpu_vals) / len(cpu_vals),
            "cpu_max": max(cpu_vals),
            "mem_avg_mb": sum(mem_vals) / len(mem_vals),
            "mem_max_mb": max(mem_vals),
            "mem_avg_pct": sum(mem_pct_vals) / len(mem_pct_vals),
            "duration_s": samples[-1].timestamp - samples[0].timestamp,
            "samples": len(samples),
        }


@dataclass
class BenchmarkResult:
    name: str
    duration_ms: float
    memory_delta_mb: float
    cpu_avg: float
    success: bool
    error: str = ""


class BenchmarkSuite:
    """Suite de benchmarks para MOSI PUBLIC."""

    def __init__(self):
        self.results: list[BenchmarkResult] = []
        self.monitor = PerformanceMonitor(interval=0.1)

    def run_benchmark(self, name: str, func, *args, **kwargs) -> BenchmarkResult:
        """Ejecuta un benchmark y mide rendimiento."""
        import gc
        gc.collect()

        if HAS_PSUTIL:
            process = psutil.Process()
            mem_before = process.memory_info().rss / (1024 * 1024)
        else:
            mem_before = 0

        self.monitor.start()
        start = time.perf_counter()
        error = ""
        success = True
        try:
            func(*args, **kwargs)
        except Exception as e:
            success = False
            error = str(e)
        end = time.perf_counter()
        duration_ms = (end - start) * 1000

        self.monitor.stop()

        if HAS_PSUTIL:
            mem_after = process.memory_info().rss / (1024 * 1024)
            mem_delta = mem_after - mem_before
        else:
            mem_delta = 0

        summary = self.monitor.get_summary()

        result = BenchmarkResult(
            name=name,
            duration_ms=duration_ms,
            memory_delta_mb=mem_delta,
            cpu_avg=summary.get("cpu_avg", 0),
            success=success,
            error=error,
        )
        self.results.append(result)
        return result

    def print_results(self):
        print("\n" + "=" * 60)
        print("BENCHMARK RESULTS - MOSI PUBLIC 3.2")
        print("=" * 60)
        for r in self.results:
            status = "OK" if r.success else "FAIL"
            print(f"{r.name:30s} | {r.duration_ms:8.1f} ms | "
                  f"Mem: {r.memory_delta_mb:+6.1f} MB | CPU: {r.cpu_avg:5.1f}% | {status}")
            if r.error:
                print(f"  Error: {r.error}")
        print("=" * 60)

    def get_results(self) -> list[BenchmarkResult]:
        return self.results


# Funciones de benchmark específicas
def benchmark_window_creation():
    """Benchmark: creación de ventana principal."""
    from ui3.widgets.chat_v2 import ChatHistoryV2, ComposerV2
    from ui3.widgets.sidebar_v2 import SidebarV2
    from ui3.widgets.topbar import TopBar
    from ui3.widgets.inspector import InspectorPanel
    from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QSplitter
    from PyQt6.QtCore import Qt

    app = QApplication.instance() or QApplication([])
    window = QWidget()
    layout = QVBoxLayout(window)
    topbar = TopBar()
    layout.addWidget(topbar)
    splitter = QSplitter(Qt.Orientation.Horizontal)
    sidebar = SidebarV2()
    chat = ChatHistoryV2()
    inspector = InspectorPanel()
    splitter.addWidget(sidebar)
    splitter.addWidget(chat)
    splitter.addWidget(inspector)
    layout.addWidget(splitter)
    window.show()
    app.processEvents()
    window.close()


def benchmark_chat_render(messages: int = 100):
    """Benchmark: renderizado de mensajes en chat."""
    from ui3.widgets.chat_v2 import ChatHistoryV2
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    chat = ChatHistoryV2()
    for i in range(messages):
        chat.append_exchange("USUARIO", f"Mensaje de prueba número {i} con algo de contenido.")
        chat.append_exchange("MOSI", f"Respuesta simulada {i} con **markdown** y `código`.")
    app.processEvents()


def benchmark_sidebar_navigation():
    """Benchmark: navegación sidebar."""
    from ui3.widgets.sidebar_v2 import SidebarV2
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    sidebar = SidebarV2()
    for _ in range(10):
        for key in ["inicio", "terminal", "modelos", "misiones", "memoria", "knowledge", "config"]:
            sidebar.set_active(key)
            app.processEvents()


# Benchmark runner
def run_all_benchmarks():
    """Ejecuta todos los benchmarks estándar."""
    suite = BenchmarkSuite()

    print("Running benchmarks...")

    suite.run_benchmark("Window Creation", benchmark_window_creation)
    suite.run_benchmark("Chat Render (100 msgs)", lambda: benchmark_chat_render(100))
    suite.run_benchmark("Sidebar Navigation", benchmark_sidebar_navigation)

    suite.print_results()
    return suite.get_results()


if __name__ == "__main__":
    run_all_benchmarks()