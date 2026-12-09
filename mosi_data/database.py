"""Base de datos SQLite MOSI PUBLIC 3.2 — Memoria, Knowledge, Misiones."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, Optional

from mosi_data import DB_PATH


# Esquema de la base de datos
SCHEMA = """
-- Optional chat archive. Opt-in only: public SQLite is not an encrypted vault.
CREATE TABLE IF NOT EXISTS conversation_turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    request_id TEXT NOT NULL UNIQUE,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt TEXT NOT NULL,
    response TEXT NOT NULL,
    usage TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
-- Auditoría pública independiente de misiones; nunca guardar prompts/secretos.
CREATE TABLE IF NOT EXISTS authorization_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    action TEXT NOT NULL,
    provider TEXT NOT NULL,
    risk TEXT NOT NULL,
    decision TEXT NOT NULL,
    scope TEXT NOT NULL,
    cost TEXT NOT NULL
);

-- Notas de memoria local
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT DEFAULT 'general',
    tags TEXT DEFAULT '[]',  -- JSON array
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN DEFAULT 0
);

-- Índices para búsqueda
CREATE INDEX IF NOT EXISTS idx_notes_title ON notes(title);
CREATE INDEX IF NOT EXISTS idx_notes_category ON notes(category);
CREATE INDEX IF NOT EXISTS idx_notes_created ON notes(created_at);

-- Tabla virtual FTS5 para búsqueda full-text en notas
CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
    title, content, category, tags,
    content='notes', content_rowid='id'
);

-- Triggers para mantener FTS sincronizado
CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
    INSERT INTO notes_fts(rowid, title, content, category, tags)
    VALUES (new.id, new.title, new.content, new.category, new.tags);
END;

CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, content, category, tags)
    VALUES ('delete', old.id, old.title, old.content, old.category, old.tags);
END;

CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, content, category, tags)
    VALUES ('delete', old.id, old.title, old.content, old.category, old.tags);
    INSERT INTO notes_fts(rowid, title, content, category, tags)
    VALUES (new.id, new.title, new.content, new.category, new.tags);
END;

-- Documentos (Knowledge Engine)
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    source_path TEXT,  -- ruta original si se importó
    file_type TEXT,    -- md, txt, log, json, etc.
    metadata TEXT DEFAULT '{}',  -- JSON: author, date, tags, etc.
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_documents_title ON documents(title);
CREATE INDEX IF NOT EXISTS idx_documents_type ON documents(file_type);
CREATE INDEX IF NOT EXISTS idx_documents_created ON documents(created_at);

-- FTS5 para documentos
CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
    title, content, metadata,
    content='documents', content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS docs_ai AFTER INSERT ON documents BEGIN
    INSERT INTO documents_fts(rowid, title, content, metadata)
    VALUES (new.id, new.title, new.content, new.metadata);
END;

CREATE TRIGGER IF NOT EXISTS docs_ad AFTER DELETE ON documents BEGIN
    INSERT INTO documents_fts(documents_fts, rowid, title, content, metadata)
    VALUES ('delete', old.id, old.title, old.content, old.metadata);
END;

CREATE TRIGGER IF NOT EXISTS docs_au AFTER UPDATE ON documents BEGIN
    INSERT INTO documents_fts(documents_fts, rowid, title, content, metadata)
    VALUES ('delete', old.id, old.title, old.content, old.metadata);
    INSERT INTO documents_fts(rowid, title, content, metadata)
    VALUES (new.id, new.title, new.content, new.metadata);
END;

-- Misiones y encomiendas
CREATE TABLE IF NOT EXISTS missions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mission_id TEXT UNIQUE NOT NULL,  -- ej: M-001, E-001
    title TEXT NOT NULL,
    objective TEXT,
    scope TEXT,
    constraints TEXT DEFAULT '[]',  -- JSON array
    acceptance_criteria TEXT DEFAULT '[]',  -- JSON array
    priority TEXT DEFAULT 'NORMAL',  -- BAJA, NORMAL, ALTA, CRÍTICA
    status TEXT DEFAULT 'PENDIENTE',  -- PENDIENTE, PLANIFICADA, EN CURSO, REVISIÓN, BLOQUEADA, COMPLETADA, ARCHIVADA
    progress_done INTEGER DEFAULT 0,
    progress_total INTEGER DEFAULT 0,
    tags TEXT DEFAULT '[]',  -- JSON array
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    is_deleted BOOLEAN DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_missions_status ON missions(status);
CREATE INDEX IF NOT EXISTS idx_missions_priority ON missions(priority);
CREATE INDEX IF NOT EXISTS idx_missions_mission_id ON missions(mission_id);

-- Tareas/subtareas de misiones
CREATE TABLE IF NOT EXISTS mission_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mission_id INTEGER NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'PENDIENTE',  -- PENDIENTE, EN CURSO, REVISIÓN, COMPLETADA, BLOQUEADA
    order_index INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mission_tasks_mission ON mission_tasks(mission_id);
CREATE INDEX IF NOT EXISTS idx_mission_tasks_status ON mission_tasks(status);

-- Avances/log de misiones
CREATE TABLE IF NOT EXISTS mission_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mission_id INTEGER NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    log_type TEXT DEFAULT 'INFO',  -- INFO, PROGRESS, BLOCKER, DECISION, NOTE
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mission_logs_mission ON mission_logs(mission_id);

-- Configuración de usuario
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


class Database:
    """Gestor de base de datos SQLite thread-safe."""

    def __init__(self, path: Path = DB_PATH):
        self.path = Path(path)
        self._conn: Optional[sqlite3.Connection] = None
        self._lock = threading.RLock()
        self._init_db()

    def _init_db(self):
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self):
        with self._lock:
            self._conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Cursor]:
        """Context manager para transacciones."""
        with self._lock:
            cursor = self._conn.cursor()
            try:
                yield cursor
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        with self._lock:
            cursor = self._conn.execute(query, params)
            self._conn.commit()
            return cursor

    def fetchone(self, query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(query, params).fetchone()

    def fetchall(self, query: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(query, params).fetchall()

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    # --- Notas (Memoria) ---
    def save_conversation(self, session_id, request, response):
        self.execute(
            "INSERT OR IGNORE INTO conversation_turns "
            "(session_id,request_id,provider,model,prompt,response,usage) VALUES (?,?,?,?,?,?,?)",
            (session_id, request.id, response.provider, response.model,
             request.turns[-1][1], response.content, json.dumps(response.usage)))

    def load_conversation(self, session_id):
        return [dict(row) for row in self.fetchall(
            "SELECT * FROM conversation_turns WHERE session_id=? ORDER BY id", (session_id,))]

    def delete_conversation(self, session_id):
        self.execute("DELETE FROM conversation_turns WHERE session_id=?", (session_id,))

    def create_note(self, title: str, content: str, category: str = "general", tags: list[str] | None = None) -> int:
        tags_json = json.dumps(tags or [], ensure_ascii=False)
        with self.transaction() as cur:
            cur.execute(
                "INSERT INTO notes (title, content, category, tags) VALUES (?, ?, ?, ?)",
                (title, content, category, tags_json)
            )
            return cur.lastrowid

    def get_note(self, note_id: int) -> Optional[dict]:
        row = self.fetchone("SELECT * FROM notes WHERE id = ? AND is_deleted = 0", (note_id,))
        return dict(row) if row else None

    def update_note(self, note_id: int, **fields) -> bool:
        allowed = {"title", "content", "category", "tags"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        if "tags" in updates:
            updates["tags"] = json.dumps(updates["tags"], ensure_ascii=False)
        updates["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        with self.transaction() as cur:
            cur.execute(f"UPDATE notes SET {set_clause} WHERE id = ? AND is_deleted = 0",
                       (*updates.values(), note_id))
            return cur.rowcount > 0

    def delete_note(self, note_id: int, confirm: bool = False) -> bool:
        if not confirm:
            return False
        with self.transaction() as cur:
            cur.execute("UPDATE notes SET is_deleted = 1, updated_at = ? WHERE id = ?",
                       (datetime.now().isoformat(), note_id))
            return cur.rowcount > 0

    def list_notes(self, category: str | None = None, limit: int = 100, offset: int = 0) -> list[dict]:
        if category:
            rows = self.fetchall(
                "SELECT * FROM notes WHERE category = ? AND is_deleted = 0 ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (category, limit, offset)
            )
        else:
            rows = self.fetchall(
                "SELECT * FROM notes WHERE is_deleted = 0 ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
        return [dict(r) for r in rows]

    def search_notes(self, query: str, limit: int = 50) -> list[dict]:
        """Búsqueda full-text usando FTS5."""
        rows = self.fetchall(
            """SELECT n.* FROM notes n
               JOIN notes_fts f ON n.id = f.rowid
               WHERE notes_fts MATCH ? AND n.is_deleted = 0
               ORDER BY rank LIMIT ?""",
            (query, limit)
        )
        return [dict(r) for r in rows]

    def get_categories(self) -> list[str]:
        rows = self.fetchall("SELECT DISTINCT category FROM notes WHERE is_deleted = 0")
        return [r["category"] for r in rows]

    def export_notes(self, format: str = "json") -> str:
        notes = self.list_notes(limit=10000)
        if format == "json":
            return json.dumps(notes, ensure_ascii=False, indent=2)
        elif format == "markdown":
            lines = ["# Notas MOSI PUBLIC", f"Exportado: {datetime.now().isoformat()}", ""]
            for n in notes:
                lines.append(f"## {n['title']}")
                lines.append(f"**Categoría:** {n['category']}  ")
                lines.append(f"**Tags:** {n['tags']}  ")
                lines.append(f"**Creado:** {n['created_at']}  ")
                lines.append(f"**Actualizado:** {n['updated_at']}  ")
                lines.append("")
                lines.append(n['content'])
                lines.append("")
            return "\n".join(lines)
        return ""

    def import_notes(self, data: str, format: str = "json") -> int:
        count = 0
        if format == "json":
            notes = json.loads(data)
            for n in notes:
                self.create_note(n["title"], n["content"], n.get("category", "general"), json.loads(n.get("tags", "[]")))
                count += 1
        return count

    # --- Documentos (Knowledge) ---
    def create_document(self, title: str, content: str, source_path: str | None = None,
                       file_type: str = "txt", metadata: dict | None = None) -> int:
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)
        with self.transaction() as cur:
            cur.execute(
                "INSERT INTO documents (title, content, source_path, file_type, metadata) VALUES (?, ?, ?, ?, ?)",
                (title, content, source_path, file_type, meta_json)
            )
            return cur.lastrowid

    def get_document(self, doc_id: int) -> Optional[dict]:
        row = self.fetchone("SELECT * FROM documents WHERE id = ? AND is_deleted = 0", (doc_id,))
        return dict(row) if row else None

    def update_document(self, doc_id: int, **fields) -> bool:
        allowed = {"title", "content", "metadata", "file_type"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        if "metadata" in updates:
            updates["metadata"] = json.dumps(updates["metadata"], ensure_ascii=False)
        updates["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        with self.transaction() as cur:
            cur.execute(f"UPDATE documents SET {set_clause} WHERE id = ? AND is_deleted = 0",
                       (*updates.values(), doc_id))
            return cur.rowcount > 0

    def delete_document(self, doc_id: int, confirm: bool = False) -> bool:
        if not confirm:
            return False
        with self.transaction() as cur:
            cur.execute("UPDATE documents SET is_deleted = 1, updated_at = ? WHERE id = ?",
                       (datetime.now().isoformat(), doc_id))
            return cur.rowcount > 0

    def list_documents(self, file_type: str | None = None, limit: int = 100, offset: int = 0) -> list[dict]:
        if file_type:
            rows = self.fetchall(
                "SELECT * FROM documents WHERE file_type = ? AND is_deleted = 0 ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (file_type, limit, offset)
            )
        else:
            rows = self.fetchall(
                "SELECT * FROM documents WHERE is_deleted = 0 ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
        return [dict(r) for r in rows]

    def search_documents(self, query: str, limit: int = 50) -> list[dict]:
        rows = self.fetchall(
            """SELECT d.* FROM documents d
               JOIN documents_fts f ON d.id = f.rowid
               WHERE documents_fts MATCH ? AND d.is_deleted = 0
               ORDER BY rank LIMIT ?""",
            (query, limit)
        )
        return [dict(r) for r in rows]

    def export_documents_inventory(self, format: str = "json") -> str:
        docs = self.list_documents(limit=10000)
        if format == "json":
            return json.dumps(docs, ensure_ascii=False, indent=2)
        elif format == "markdown":
            lines = ["# Inventario Documentos MOSI PUBLIC", f"Exportado: {datetime.now().isoformat()}", ""]
            for d in docs:
                lines.append(f"- **{d['title']}** ({d['file_type']}) - {d['created_at']}")
            return "\n".join(lines)
        return ""

    # --- Misiones ---
    def create_mission(self, mission_id: str, title: str, objective: str = "",
                      scope: str = "", constraints: list[str] | None = None,
                      acceptance: list[str] | None = None, priority: str = "NORMAL",
                      tags: list[str] | None = None) -> int:
        constraints_json = json.dumps(constraints or [], ensure_ascii=False)
        acceptance_json = json.dumps(acceptance or [], ensure_ascii=False)
        tags_json = json.dumps(tags or [], ensure_ascii=False)
        with self.transaction() as cur:
            cur.execute(
                """INSERT INTO missions (mission_id, title, objective, scope, constraints,
                   acceptance_criteria, priority, tags) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (mission_id, title, objective, scope, constraints_json, acceptance_json, priority, tags_json)
            )
            return cur.lastrowid

    def get_mission(self, mission_id: int) -> Optional[dict]:
        row = self.fetchone("SELECT * FROM missions WHERE id = ? AND is_deleted = 0", (mission_id,))
        return dict(row) if row else None

    def get_mission_by_id(self, mission_id: str) -> Optional[dict]:
        row = self.fetchone("SELECT * FROM missions WHERE mission_id = ? AND is_deleted = 0", (mission_id,))
        return dict(row) if row else None

    def update_mission(self, mission_id: int, **fields) -> bool:
        allowed = {"title", "objective", "scope", "constraints", "acceptance_criteria",
                   "priority", "status", "progress_done", "progress_total", "tags"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        for json_field in ("constraints", "acceptance_criteria", "tags"):
            if json_field in updates:
                updates[json_field] = json.dumps(updates[json_field], ensure_ascii=False)
        if "status" in updates and updates["status"] == "COMPLETADA":
            updates["completed_at"] = datetime.now().isoformat()
        updates["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        with self.transaction() as cur:
            cur.execute(f"UPDATE missions SET {set_clause} WHERE id = ? AND is_deleted = 0",
                       (*updates.values(), mission_id))
            return cur.rowcount > 0

    def delete_mission(self, mission_id: int, confirm: bool = False) -> bool:
        if not confirm:
            return False
        with self.transaction() as cur:
            cur.execute("UPDATE missions SET is_deleted = 1, updated_at = ? WHERE id = ?",
                       (datetime.now().isoformat(), mission_id))
            return cur.rowcount > 0

    def list_missions(self, status: str | None = None, limit: int = 100, offset: int = 0) -> list[dict]:
        if status:
            rows = self.fetchall(
                "SELECT * FROM missions WHERE status = ? AND is_deleted = 0 ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (status, limit, offset)
            )
        else:
            rows = self.fetchall(
                "SELECT * FROM missions WHERE is_deleted = 0 ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
        return [dict(r) for r in rows]

    def add_mission_task(self, mission_id: int, title: str, description: str = "") -> int:
        with self.transaction() as cur:
            cur.execute(
                "INSERT INTO mission_tasks (mission_id, title, description) VALUES (?, ?, ?)",
                (mission_id, title, description)
            )
            return cur.lastrowid

    def get_mission_tasks(self, mission_id: int) -> list[dict]:
        rows = self.fetchall(
            "SELECT * FROM mission_tasks WHERE mission_id = ? ORDER BY order_index, created_at",
            (mission_id,)
        )
        return [dict(r) for r in rows]

    def update_mission_task(self, task_id: int, **fields) -> bool:
        allowed = {"title", "description", "status", "order_index"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        if "status" in updates and updates["status"] == "COMPLETADA":
            updates["completed_at"] = datetime.now().isoformat()
        updates["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        with self.transaction() as cur:
            cur.execute(f"UPDATE mission_tasks SET {set_clause} WHERE id = ?",
                       (*updates.values(), task_id))
            return cur.rowcount > 0

    def add_mission_log(self, mission_id: int, message: str, log_type: str = "INFO") -> int:
        with self.transaction() as cur:
            cur.execute(
                "INSERT INTO mission_logs (mission_id, message, log_type) VALUES (?, ?, ?)",
                (mission_id, message, log_type)
            )
            return cur.lastrowid

    def get_mission_logs(self, mission_id: int, limit: int = 100) -> list[dict]:
        rows = self.fetchall(
            "SELECT * FROM mission_logs WHERE mission_id = ? ORDER BY created_at DESC LIMIT ?",
            (mission_id, limit)
        )
        return [dict(r) for r in rows]

    def export_mission(self, mission_id: int, format: str = "markdown") -> str:
        mission = self.get_mission(mission_id)
        if not mission:
            return ""
        tasks = self.get_mission_tasks(mission_id)
        logs = self.get_mission_logs(mission_id)

        if format == "markdown":
            lines = [
                f"# Misión: {mission['title']} ({mission['mission_id']})",
                f"**Estado:** {mission['status']}  ",
                f"**Prioridad:** {mission['priority']}  ",
                f"**Progreso:** {mission['progress_done']}/{mission['progress_total']}  ",
                f"**Creada:** {mission['created_at']}  ",
                f"**Actualizada:** {mission['updated_at']}  ",
                ""
            ]
            if mission['objective']:
                lines.append("## Objetivo")
                lines.append(mission['objective'])
                lines.append("")
            if mission['scope']:
                lines.append("## Alcance")
                lines.append(mission['scope'])
                lines.append("")
            if mission['constraints']:
                lines.append("## Restricciones")
                for c in json.loads(mission['constraints']):
                    lines.append(f"- {c}")
                lines.append("")
            if mission['acceptance_criteria']:
                lines.append("## Criterios de aceptación")
                for c in json.loads(mission['acceptance_criteria']):
                    lines.append(f"- {c}")
                lines.append("")
            if tasks:
                lines.append("## Tareas")
                for t in tasks:
                    status_icon = "✅" if t['status'] == "COMPLETADA" else "⬜"
                    lines.append(f"- {status_icon} {t['title']} ({t['status']})")
                    if t['description']:
                        lines.append(f"  {t['description']}")
                lines.append("")
            if logs:
                lines.append("## Registro de avances")
                for log in reversed(logs):
                    lines.append(f"- [{log['created_at']}] [{log['log_type']}] {log['message']}")
            return "\n".join(lines)
        elif format == "json":
            return json.dumps({
                "mission": mission,
                "tasks": tasks,
                "logs": logs
            }, ensure_ascii=False, indent=2)
        return ""

    # --- Configuración ---
    def set_setting(self, key: str, value: str) -> None:
        with self.transaction() as cur:
            cur.execute(
                "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
                (key, value, datetime.now().isoformat())
            )

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.fetchone("SELECT value FROM settings WHERE key = ?", (key,))
        return row["value"] if row else default


# Instancia global
db = Database()
