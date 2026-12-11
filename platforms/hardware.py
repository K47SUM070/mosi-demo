"""Read-only local hardware discovery; unavailable data remains N/D."""
from functools import lru_cache
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess


def system_disk():
    return Path.home().anchor or Path.cwd().anchor or os.sep


def _run(command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=4)
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError, AssertionError):
        return ""


def zram_info():
    if platform.system() != "Linux":
        return "N/D"
    try:
        for line in Path("/proc/swaps").read_text().splitlines()[1:]:
            fields = line.split()
            if len(fields) >= 3 and "zram" in fields[0]:
                return f"{int(fields[2]) / 1024**2:.1f} GiB"
    except (OSError, ValueError):
        pass
    return "N/D"


@lru_cache(maxsize=1)
def _static_hardware():
    info = {
        "hostname": platform.node() or "N/D",
        "os": f"{platform.system()} {platform.release()}",
        "kernel": platform.version() or "N/D", "arch": platform.machine() or "N/D",
        "cpu_model": "N/D",
        "gpu_model": "N/D", "gpu_vram": "N/D", "gpu_type": "N/D",
    }
    if platform.system() == "Windows":
        powershell = shutil.which("powershell") or shutil.which("pwsh")
        if powershell:
            script = (
                "$ErrorActionPreference='Stop'; "
                "$cpu=Get-CimInstance Win32_Processor|Select-Object -First 1 -ExpandProperty Name; "
                "$gpu=@(Get-CimInstance Win32_VideoController|Select-Object -ExpandProperty Name); "
                "@{cpu=$cpu;gpu=$gpu}|ConvertTo-Json -Compress"
            )
            try:
                data = json.loads(_run([powershell, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script]))
                if data.get("cpu"):
                    info["cpu_model"] = str(data["cpu"]).strip()
                names = data.get("gpu", [])
                if isinstance(names, str):
                    names = [names]
                info["gpu_model"] = " / ".join(str(n).strip() for n in names if n) or "N/D"
            except (ValueError, TypeError, AttributeError):
                pass
    elif platform.system() == "Linux":
        try:
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.startswith("model name"):
                    info["cpu_model"] = line.split(":", 1)[1].strip()
                    break
        except OSError:
            pass
        pci = shutil.which("lspci")
        if pci:
            for line in _run([pci, "-vnn"]).splitlines():
                if any(name in line for name in ("VGA", "3D controller", "Display controller")):
                    info["gpu_model"] = line.split(":", 2)[-1].strip()
                    break
    nvidia = shutil.which("nvidia-smi")
    if nvidia:
        output = _run([nvidia, "--query-gpu=memory.total", "--format=csv,noheader,nounits"])
        try:
            mib = int(output.splitlines()[0])
            if mib > 0:
                info["gpu_vram"] = f"{mib / 1024:.1f} GiB"
        except (ValueError, IndexError):
            pass
    return info


def hardware_info():
    return dict(_static_hardware())
