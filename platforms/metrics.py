from platforms.hardware import system_disk
try:
    import psutil
except ImportError:
    psutil = None

_cpu_primed = False

def sample():
    global _cpu_primed
    if psutil is None:
        return {}
    queries = {
        "cpu_percent": lambda: psutil.cpu_percent(interval=None),
        "ram_percent": lambda: psutil.virtual_memory().percent,
        "swap_percent": lambda: psutil.swap_memory().percent,
        "disk_percent": lambda: psutil.disk_usage(system_disk()).percent,
    }
    result = {}
    for name, query in queries.items():
        try:
            result[name] = query()
        except (OSError, RuntimeError, psutil.Error, NotImplementedError):
            result[name] = None
    if not _cpu_primed:
        result["cpu_percent"] = None  # Primera muestra no tiene intervalo previo.
        _cpu_primed = True
    result.update(temperature=None, temp_high=72.0, temp_critical=90.0)
    try:
        readings = psutil.sensors_temperatures()
        cpu_readings = [entry.current for key, entries in readings.items()
                        if any(name in key.lower() for name in ("coretemp", "k10temp", "cpu", "acpitz"))
                        for entry in entries if entry.current is not None]
        if cpu_readings:
            result["temperature"] = max(cpu_readings)
    except (AttributeError, OSError, RuntimeError, psutil.Error, NotImplementedError):
        pass  # Sensor no expuesto: N/D, nunca una temperatura inventada.
    return result

def summary(values):
    labels = {"cpu": "CPU", "ram": "RAM", "disk": "Disco"}
    parts = []
    for key, label in labels.items():
        value = values.get(key + "_percent")
        parts.append(label + " " + ("N/D" if value is None else f"{value:.0f}%"))
    return "   ".join(parts)
