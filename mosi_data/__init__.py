"""MOSI PUBLIC 3.2 — Almacenamiento local de datos de usuario."""

from __future__ import annotations

from pathlib import Path
from mosi_app import APP, data_path

# Directorio de datos de la aplicación
def get_data_dir() -> Path:
    """Obtiene el directorio de datos multiplataforma."""
    data_dir = data_path()
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


DATA_DIR = get_data_dir()
DB_PATH = DATA_DIR / APP.db_name
