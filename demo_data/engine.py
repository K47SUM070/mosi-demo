"""Motor demostrativo mejorado MOSI 3.2 — ejemplos interactivos offline."""

from __future__ import annotations

import hashlib
import json
import random
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from ui3.version import SHORT


# --- Escenarios guiados ------------------------------------------------------

GUIDED_SCENARIOS = {
    "programación": {
        "title": "ESCENARIO: Desarrollo de código",
        "description": "MOSI te guía para escribir, revisar y depurar código.",
        "steps": [
            "Pedí un ejemplo: 'escribí una función Python para parsear JSON'",
            "Pedí pruebas: 'generá tests unitarios para esa función'",
            "Pedí revisión: 'revisá este código por errores comunes'",
            "Pedí refactor: 'optimizá la función para rendimiento'",
        ],
        "examples": [
            "def parse_json_safe(text: str) -> dict | None:\n    import json\n    try:\n        return json.loads(text)\n    except json.JSONDecodeError as e:\n        print(f'JSON inválido: {e}')\n        return None",
            "import unittest\nclass TestParseJSON(unittest.TestCase):\n    def test_valid(self):\n        self.assertEqual(parse_json_safe('{\"a\":1}'), {'a': 1})\n    def test_invalid(self):\n        self.assertIsNone(parse_json_safe('{invalid}'))",
        ],
    },
    "análisis de logs": {
        "title": "ESCENARIO: Análisis de logs ficticios",
        "description": "MOSI analiza logs simulados para detectar patrones y anomalías.",
        "steps": [
            "Cargá logs: 'analizá estos logs de servidor web'",
            "Filtrá errores: 'mostrá solo líneas con ERROR o CRITICAL'",
            "Contá eventos: 'contá cuántos 404 hay por IP'",
            "Detectá anomalías: 'identificá picos de tráfico inusuales'",
        ],
        "examples": [
            "2024-01-15 10:23:45 INFO  Request GET /api/users 200 12ms\n2024-01-15 10:23:46 ERROR DB connection failed: timeout\n2024-01-15 10:23:47 WARN  Retry attempt 1/3\n2024-01-15 10:23:48 INFO  Request POST /api/login 401 45ms\n2024-01-15 10:23:49 CRITICAL Disk usage 98% on /var",
        ],
    },
    "diagnóstico": {
        "title": "ESCENARIO: Diagnóstico del sistema",
        "description": "MOSI ayuda a diagnosticar problemas de rendimiento y configuración.",
        "steps": [
            "Revisá CPU: '¿por qué el CPU está al 90%?'",
            "Revisá memoria: '¿qué proceso usa más RAM?'",
            "Revisá disco: '¿qué directorios ocupan más espacio?'",
            "Revisá red: '¿hay conexiones sospechosas?'",
        ],
        "examples": [
            "PID 1234  python3  CPU 85%  RAM 1.2G  - servidor web\nPID 5678  node     CPU 12%  RAM 800M  - build frontend\nPID 9012  postgres CPU 5%   RAM 2.1G  - base de datos",
        ],
    },
    "proyectos": {
        "title": "ESCENARIO: Administración de proyectos",
        "description": "MOSI asiste en planificación, seguimiento y documentación de proyectos.",
        "steps": [
            "Creá plan: 'generá un plan para migración a PostgreSQL'",
            "Definí tareas: 'desglosá en tareas con dependencias'",
            "Asigná recursos: 'estimá esfuerzo y asigná responsables'",
            "Seguimiento: 'mostrá dashboard de avance semanal'",
        ],
        "examples": [
            "# Plan Migración PostgreSQL\n## Fases\n1. Auditoría esquema actual (3d)\n2. Scripts migración datos (5d)\n3. Pruebas integridad (4d)\n4. Cutover producción (1d)\n## Riesgos\n- Downtime > 2h → Mitigación: réplica sincrónica\n- Pérdida datos → Mitigación: backup punto-en-tiempo",
        ],
    },
    "investigación": {
        "title": "ESCENARIO: Investigación y análisis documental",
        "description": "MOSI ayuda a sintetizar información de múltiples fuentes.",
        "steps": [
            "Resumí: 'resumí este documento técnico en 5 puntos'",
            "Compará: 'compará las ventajas de Rust vs Go para CLI'",
            "Extraé datos: 'extraé todas las métricas de rendimiento mencionadas'",
            "Generá informe: 'creá un informe ejecutivo con hallazgos clave'",
        ],
        "examples": [
            "## Hallazgos clave: Rust vs Go\n1. **Rendimiento**: Rust ~5-10% más rápido en CPU-bound\n2. **Memoria**: Rust usa 30-50% menos RAM\n3. **Curva aprendizaje**: Go significativamente más suave\n4. **Ecosistema**: Go maduro para web/services; Rust creciendo\n5. **Compilación**: Go <1s típicos; Rust 10-60s\n\n**Recomendación**: Go para microservicios; Rust para CLI de alto rendimiento.",
        ],
    },
    "tareas": {
        "title": "ESCENARIO: Organización de tareas personales",
        "description": "MOSI actúa como gestor de tareas y productividad personal.",
        "steps": [
            "Capturá: 'añadí tarea: revisar PR #247 antes del viernes'",
            "Organizá: 'agrupá tareas por proyecto y prioridad'",
            "Planificá: 'sugerí qué hacer hoy según energía y plazos'",
            "Revisá: 'mostrá resumen semanal completado/pendiente'",
        ],
        "examples": [
            "📋 TAREAS HOY (2024-01-15)\n🔴 URGENTE: Revisar PR #247 (vence viernes)\n🟡 IMPORTANTE: Escribir tests módulo auth\n🟢 NORMAL: Actualizar dependencias frontend\n⚪ BAJA: Leer RFC 9110 HTTP semantics\n\n⏰ Bloques sugeridos:\n09-11h: PR #247 (foco profundo)\n11-12h: Tests auth\n14-15h: Deps frontend\n15-16h: Lectura RFC",
        ],
    },
    "ciberseguridad": {
        "title": "ESCENARIO: Ciberseguridad defensiva",
        "description": "MOSI asiste en análisis de seguridad, hardening y respuesta a incidentes.",
        "steps": [
            "Escaneá: 'verificá puertos abiertos en localhost'",
            "Auditoría: 'revisá configuración SSH para hardening'",
            "Detección: 'analizá logs de auth por fuerza bruta'",
            "Respuesta: 'generá plan de contención para incidente'",
        ],
        "examples": [
            "## Hardening SSH - Verificación\n✅ Port 2222 (no estándar)\n✅ PermitRootLogin no\n✅ PasswordAuthentication no\n✅ PubkeyAuthentication yes\n✅ MaxAuthTries 3\n✅ ClientAliveInterval 300\n✅ AllowUsers solo usuarios necesarios\n\n⚠️ FALTANTE:\n- PermitEmptyPasswords no (verificar)\n- Banner /etc/issue.net (configurar)\n- Fail2Ban / SSHGuard (instalar)",
        ],
    },
    "documentos": {
        "title": "ESCENARIO: Análisis documental",
        "description": "MOSI procesa y extrae información de documentos técnicos y legales.",
        "steps": [
            "Clasificá: 'identificá el tipo de documento y su estructura'",
            "Extraé entidades: 'listá todas las fechas, montos y partes'",
            "Buscá cláusulas: 'encontrá cláusulas de terminación y penalidades'",
            "Compará versiones: 'mostrá diff entre v1.2 y v1.3 del contrato'",
        ],
        "examples": [
            "## Análisis Contrato v1.3\n**Partes**: Acme Corp (proveedor) · GlobalTech (cliente)\n**Vigencia**: 2024-01-01 a 2026-12-31\n**Monto**: USD 240,000/año + variables\n\n**Cláusulas clave**:\n§4.2 Terminación: 90 días aviso, penalidad 3 meses\n§7.1 SLA: 99.9% uptime, créditos por incumplimiento\n§12.3 Confidencialidad: 5 años post-terminación\n§15.4 Jurisdicción: CABA, Argentina\n\n**Cambios vs v1.2**: SLA 99.5%→99.9%, penalidad 2→3 meses",
        ],
    },
    "informes": {
        "title": "ESCENARIO: Elaboración de informes",
        "description": "MOSI genera informes estructurados a partir de datos y hallazgos.",
        "steps": [
            "Estructurá: 'creá esquema para informe técnico post-mortem'",
            "Rellená: 'completá secciones con estos datos de incidente'",
            "Formateá: 'aplicá estilo corporativo con tablas y gráficos'",
            "Exportá: 'generá versión PDF y Markdown para distribución'",
        ],
        "examples": [
            "# INFORME POST-MORTEM: INC-2024-0042\n## Resumen ejecutivo\nInterrupción servicio API pagos 2024-01-15 14:22-14:47 UTC (25 min)\nImpacto: 1,247 transacciones fallidas ~ USD 47,300\nCausa raíz: Deadlock BD por índice faltante en tabla `transactions`\n\n## Cronología\n14:22 - Alerta P99 latency > 5s\n14:24 - Escalado a on-call DBA\n14:30 - Identificado deadlock en pg_locks\n14:35 - Índice creado CONCURRENTLY\n14:47 - Latency normalizada\n\n## Acciones correctivas\n1. Añadir índice `idx_transactions_account_status` (HECHO)\n2. Implementar circuit breaker en cliente pagos (PENDIENTE)\n3. Añadir alerta deadlock count > 0 (PENDIENTE)\n4. Revisar todos los FK sin índice (EN PROGRESO)",
        ],
    },
}


# --- Respuestas simuladas por tema -------------------------------------------

DEMO_RESPONSES = {
    "programación": [
        "```python\ndef fibonacci(n: int) -> list[int]:\n    '''Genera secuencia Fibonacci hasta n términos.'''\n    if n <= 0:\n        return []\n    seq = [0, 1]\n    for _ in range(2, n):\n        seq.append(seq[-1] + seq[-2])\n    return seq[:n]\n\n# Uso\nprint(fibonacci(10))  # [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]\n```",
        "```python\nimport hashlib\n\ndef sha256_file(path: str) -> str:\n    '''Calcula SHA-256 de un archivo en chunks.'''\n    h = hashlib.sha256()\n    with open(path, 'rb') as f:\n        for chunk in iter(lambda: f.read(8192), b''):\n            h.update(chunk)\n    return h.hexdigest()\n```",
        "Patrón recomendado: usa `async/await` para I/O, `ThreadPoolExecutor` para CPU-bound, evita bloquear el event loop.",
    ],
    "análisis de logs": [
        "Análisis de muestra (logs ficticios):\n- Total líneas: 1,247\n- ERROR: 23 (1.8%)\n- WARN: 87 (7.0%)\n- Top error: 'DB connection timeout' (12 ocurrencias)\n- IP con más 404: 192.168.1.45 (34 requests)\n- Pico tráfico: 14:30-14:35 (340 req/min)",
        "Patrón detectado: reintentos de conexión cada 30s sugieren backoff exponencial mal configurado. Revisar config de pool de conexiones.",
    ],
    "diagnóstico": [
        "Diagnóstico rápido (simulado):\n- CPU: proceso `python3` (PID 1234) al 85% - posible loop infinito\n- RAM: `postgres` 2.1GB - revisar `shared_buffers` y `work_mem`\n- Disco: `/var/log` 12GB - rotación logs no configurada\n- Temp: 68°C - ventilador OK, pasta térmica puede necesitar reemplazo",
        "Herramientas sugeridas: `htop`, `iotop`, `ncdu`, `journalctl -u servicio --since '1 hour ago'`",
    ],
    "proyectos": [
        "Plantilla plan de proyecto:\n```markdown\n# {NOMBRE PROYECTO}\n## Objetivo\n## Alcance\n## Entregables\n## Hitos\n## Riesgos\n## Recursos\n## Cronograma\n## Criterios aceptación\n```\nCompletá cada sección y MOSI te ayuda a desglosar en tareas.",
    ],
    "investigación": [
        "Metodología investigación asistida:\n1. Definí pregunta clara\n2. Recopilá fuentes (MOSI puede resumir PDFs/TXT importados)\n3. Sintetizá hallazgos por tema\n4. Identificá gaps y contradicciones\n5. Generá conclusiones con evidencia citada",
    ],
    "tareas": [
        "Método GTD simplificado:\n1. **Capturar**: todo a inbox\n2. **Clarificar**: ¿acción? ¿proyecto? ¿referencia?\n3. **Organizar**: listas por contexto (@pc, @tel, @casa)\n4. **Reflexionar**: revisión semanal\n5. **Ejecutar**: siguiente acción física visible\n\nMOSI puede mantener tus listas en memoria local.",
    ],
    "ciberseguridad": [
        "Checklist hardening básico Linux:\n✅ Usuario no-root con sudo\n✅ SSH: clave pública, puerto no estándar, root login off\n✅ Firewall: deny incoming, allow outgoing, reglas explícitas\n✅ Actualizaciones automáticas seguridad\n✅ Auditd: reglas para cambios críticos\n✅ Fail2Ban: SSH, HTTP auth\n✅ Logrotate: retención 90 días\n✅ Backup: 3-2-1 strategy probada mensualmente",
    ],
    "documentos": [
        "Para analizar documentos:\n1. Importá con `/importar` o adjuntá en compositor\n2. MOSI extrae texto y metadatos\n3. Pedí: 'extraé todas las fechas y montos'\n4. Pedí: 'resumí cláusulas de responsabilidad'\n5. Pedí: 'compará con plantilla estándar'\n\nFormatos soportados: .md, .txt, .log, .json, .csv",
    ],
    "informes": [
        "Estructura informe técnico estándar:\n```markdown\n# {TÍTULO}\n## Resumen ejecutivo (≤5 líneas)\n## Contexto y alcance\n## Metodología\n## Hallazgos (por severidad: Crítico/Alto/Medio/Bajo)\n## Evidencia (logs, capturas, métricas)\n## Causa raíz (5 porqués)\n## Impacto (técnico, negocio, usuario)\n## Acciones correctivas (responsable, fecha)\n## Lecciones aprendidas\n## Anexos\n```",
    ],
}


# --- Comandos internos completos --------------------------------------------

COMMANDS = {
    # Navegación
    "help": "ayuda",
    "about": "acerca",
    # Estado
    "status": "estado",
    "models": "modelos",
    "connect": "conectar",
    "disconnect": "desconectar",
    # Especialistas y herramientas
    "specialists": "especialistas",
    "hardware": "equipo",
    "memory": "memoria",
    "knowledge": "conocimiento",
    "missions": "misiones",
    "guardian": "guardian",
    "tools": "herramientas",
    "logs": "logs",
    # Utilidades
    "benchmark": "rendimiento",
    "settings": "configuracion",
    "theme": "tema",
    # Sesión
    "new": "nuevo",
    "export": "exportar",
    "clear": "limpiar",
    "exit": "salir",
    # Motor demo
    "scenario": "escenario",
    "guide": "guia",
    # Memoria/Knowledge (preparado para Etapa D)
    "note": "nota",
    "notes": "notas",
    "import": "importar",
    # IA (preparado para Etapa F)
    "provider": "proveedor",
    "models": "modelos",
}


class DemoEngine:
    """Motor demostrativo mejorado con escenarios guiados y respuestas contextuales."""

    def __init__(self):
        self.current_scenario: str | None = None
        self.scenario_step = 0
        self.conversation_context: list[dict] = []

    def process(self, message: str, metrics_text: str, benchmark: str) -> tuple[str, dict | None]:
        """Procesa mensaje y devuelve (respuesta, metadata_opcional)."""
        self.conversation_context.append({"role": "user", "content": message, "time": time.time()})

        # Comandos internos
        cmd = self._parse_command(message)
        if cmd:
            response = self._execute_command(cmd, message, metrics_text, benchmark)
            self.conversation_context.append({"role": "assistant", "content": response, "time": time.time()})
            return response, {"command": cmd}

        # Escenarios guiados
        if self.current_scenario:
            response = self._continue_scenario(message)
            self.conversation_context.append({"role": "assistant", "content": response, "time": time.time()})
            return response, {"scenario": self.current_scenario, "step": self.scenario_step}

        # Detección de tema para respuesta contextual
        topic = self._detect_topic(message)
        if topic in DEMO_RESPONSES:
            response = random.choice(DEMO_RESPONSES[topic])
            response = f"[DEMO OFFLINE · {topic.upper()}]\n\n{response}"
            self.conversation_context.append({"role": "assistant", "content": response, "time": time.time()})
            return response, {"topic": topic}

        # Respuesta genérica con sugerencias
        response = self._generic_response(message)
        self.conversation_context.append({"role": "assistant", "content": response, "time": time.time()})
        return response, {}

    def _parse_command(self, message: str) -> str | None:
        word = message.strip().casefold().removeprefix("/")
        # Buscar por comando principal o alias (coincidencia exacta)
        for cmd, alias in COMMANDS.items():
            if word == cmd or word == alias:
                return cmd
        # Comandos con argumentos: /scenario programación o /escenario programación
        parts = word.split(maxsplit=1)
        if not parts:
            return None
        # Verificar si la primera parte es un comando o alias
        for cmd, alias in COMMANDS.items():
            if parts[0] == cmd or parts[0] == alias:
                return cmd
        return None

    def _execute_command(self, cmd: str, message: str, metrics: str, benchmark: str) -> str:
        parts = message.strip().split(maxsplit=1)
        arg = parts[1] if len(parts) > 1 else ""

        if cmd == "help":
            lines = [f"/{k} · /{v}" for k, v in COMMANDS.items()]
            return "COMANDOS DISPONIBLES:\n" + "\n".join(lines)

        if cmd == "about":
            return (f"{SHORT} © 2026 · UNIVERSAL INTELLIGENCE · K47SUM070\n"
                    "Cooperation over competition.\n"
                    "Modo: DEMO OFFLINE — Sin motor de IA real.\n"
                    "Tus modelos. Tu conocimiento. Tu inteligencia.")

        if cmd == "status":
            return f"{BANNER}\n{metrics}\n{benchmark}"

        if cmd == "models":
            return ("MODELOS DISPONIBLES (DEMO):\n"
                    "• OFFLINE · DEMO — Motor demostrativo local\n"
                    "• Conectá proveedores reales en MODELOS IA (Ctrl+2)")

        if cmd == "connect":
            return "[DEMO] Simulación de conexión. En versión completa: AI Connection Center."

        if cmd == "disconnect":
            return "[DEMO] Desconectado. Modo offline activo."

        if cmd == "specialists":
            return ("ESPECIALISTAS LOCALES:\n"
                    "• Lina — Análisis de datos ficticios\n"
                    "• Teo — Diagnóstico ilustrativo\n"
                    "• Más especialistas en desarrollo")

        if cmd == "hardware":
            return f"HARDWARE (LECTURA DIRECTA):\n{metrics}"

        if cmd == "memory":
            return ("MEMORIA LOCAL (DEMO):\n"
                    "• Funcionalidad completa en Etapa D\n"
                    "• SQLite con FTS5 para búsqueda\n"
                    "• Crear/editar/eliminar/buscar/exportar/importar")

        if cmd == "knowledge":
            return ("KNOWLEDGE ENGINE (DEMO):\n"
                    "• Importar Markdown/TXT\n"
                    "• Búsqueda textual FTS5\n"
                    "• Metadatos y organización\n"
                    "• Preparado para RAG futuro")

        if cmd == "missions":
            return ("MISIONES Y ENCOMIENDAS (DEMO):\n"
                    "• CRUD completo en Etapa D\n"
                    "• Estados: PENDIENTE→PLANIFICADA→EN CURSO→REVISIÓN→COMPLETADA\n"
                    "• Avances, archivado, export Markdown")

        if cmd == "guardian":
            return ("GUARDIAN PÚBLICO (DEMO):\n"
                    "• Autorización antes de acción externa\n"
                    "• Alcance limitado, registro sin secretos\n"
                    "• Preparado para Etapa G")

        if cmd == "tools":
            return ("HERRAMIENTAS LOCALES SEGURAS:\n"
                    "• Info sistema (CPU, RAM, Disco, Temp)\n"
                    "• SHA-256 archivos\n"
                    "• Inspección TXT/MD\n"
                    "• Análisis logs básicos\n"
                    "• Exportación informes\n"
                    "• Sin ejecución arbitraria ni red")

        if cmd == "logs":
            return ("LOGS LOCALES:\n"
                    "• Telemetría sistema (psutil)\n"
                    "• Logs de aplicación en ~/.local/share/mosi-public/logs/\n"
                    "• Análisis básico patrones/anomalías")

        if cmd == "benchmark":
            return benchmark

        if cmd == "settings":
            return ("CONFIGURACIÓN (QSettings):\n"
                    "• Tema, fuente, modo visual\n"
                    "• Duración intro, layout paneles\n"
                    "• Animaciones, idioma, directorio export\n"
                    "• Modalidad IA, privacidad, autorizaciones")

        if cmd == "theme":
            return ("TEMAS DISPONIBLES:\n"
                    "• CLASSIC — Terminal original (rojo/negro)\n"
                    "• WORKSPACE — Modo por defecto\n"
                    "• COMMAND CENTER — Operaciones completas\n"
                    "Cambio: Ctrl+1/2/3 o selector barra superior")

        if cmd == "new":
            return "✅ Nueva sesión iniciada. Historial limpiado."

        if cmd == "export":
            return "[DEMO] Exportar conversación: Ctrl+E o menú contextual en chat."

        if cmd == "clear":
            return "✅ Historial limpiado. Usá /nuevo para reiniciar sesión."

        if cmd == "exit":
            return f"👋 Cerrando {SHORT}. ¡Hasta la próxima!"

        if cmd == "scenario":
            return self._start_scenario(arg)

        if cmd == "guide":
            return self._show_guide(arg)

        if cmd == "note":
            return "[DEMO] Notas: funcionalidad completa en Etapa D (SQLite)."

        if cmd == "notes":
            return "[DEMO] Listar notas: funcionalidad completa en Etapa D."

        if cmd == "import":
            return "[DEMO] Importar documentos: funcionalidad completa en Etapa D."

        if cmd == "provider":
            return "[DEMO] Proveedores IA: AI Connection Center en MODELOS IA (Etapa F)."

        return f"Comando '/{cmd}' reconocido pero no implementado en DEMO."

    def _start_scenario(self, name: str) -> str:
        name = name.strip().lower()
        if name in GUIDED_SCENARIOS:
            self.current_scenario = name
            self.scenario_step = 0
            scenario = GUIDED_SCENARIOS[name]
            return (f"🎯 {scenario['title']}\n\n"
                    f"{scenario['description']}\n\n"
                    f"PASOS SUGERIDOS:\n" +
                    "\n".join(f"  {i+1}. {s}" for i, s in enumerate(scenario['steps'])) +
                    f"\n\nEJEMPLOS:\n" +
                    "\n\n".join(f"```\n{ex}\n```" for ex in scenario['examples'][:2]) +
                    f"\n\n--- Escribí algo para comenzar o /scenario para cambiar ---")
        available = ", ".join(GUIDED_SCENARIOS.keys())
        return f"Escenarios disponibles: {available}\nUso: /scenario <nombre>"

    def _continue_scenario(self, message: str) -> str:
        if not self.current_scenario:
            return ""
        scenario = GUIDED_SCENARIOS[self.current_scenario]
        self.scenario_step += 1

        if self.scenario_step <= len(scenario['steps']):
            step = scenario['steps'][self.scenario_step - 1]
            return (f"📍 Paso {self.scenario_step}/{len(scenario['steps'])}: {step}\n\n"
                    f"[DEMO OFFLINE · {self.current_scenario.upper()}]\n\n"
                    f"Continuá la conversación o pedí el siguiente paso.")
        else:
            self.current_scenario = None
            self.scenario_step = 0
            return f"✅ Escenario completado. Podés iniciar otro con /scenario o continuar libremente."

    def _show_guide(self, topic: str) -> str:
        topic = topic.strip().lower()
        if topic in GUIDED_SCENARIOS:
            s = GUIDED_SCENARIOS[topic]
            return (f"📖 GUÍA: {s['title']}\n\n"
                    f"{s['description']}\n\n"
                    f"PASOS:\n" + "\n".join(f"  {i+1}. {st}" for i, st in enumerate(s['steps'])) +
                    f"\n\nEJEMPLOS:\n" + "\n\n".join(f"```\n{ex}\n```" for ex in s['examples']))
        return "Temas de guía: " + ", ".join(GUIDED_SCENARIOS.keys())

    def _detect_topic(self, message: str) -> str | None:
        msg = message.casefold()
        # Palabras clave por tema
        keywords = {
            "programación": ["código", "función", "python", "javascript", "rust", "go", "programa", "script", "debug", "test", "refactor", "clase", "api"],
            "análisis de logs": ["log", "logs", "error", "warning", "exception", "stack trace", "servidor", "nginx", "apache"],
            "diagnóstico": ["diagnóstico", "diagnostico", "lento", "rendido", "cpu", "memoria", "ram", "disco", "temperatura", "proceso"],
            "proyectos": ["proyecto", "plan", "tarea", "hito", "sprint", "kanban", "roadmap", "cronograma", "entregable"],
            "investigación": ["investig", "compar", "resum", "analiz", "fuente", "paper", "artículo", "estudio", "benchmark"],
            "tareas": ["tarea", "todo", "pendiente", "hacer", "gtd", "productividad", "organizar", "planificar", "agenda"],
            "ciberseguridad": ["seguridad", "hardening", "firewall", "ssh", "puerto", "vulnerabilidad", "auditoría", "incidente", "fail2ban", "cifrado"],
            "documentos": ["documento", "contrato", "cláusula", "legal", "pdf", "entidad", "fecha", "monto", "parte", "firma"],
            "informes": ["informe", "reporte", "post-mortem", "postmortem", "incidente", "ejecutivo", "formato", "plantilla"],
        }
        for topic, kws in keywords.items():
            if any(kw in msg for kw in kws):
                return topic
        return None

    def _generic_response(self, message: str) -> str:
        if message.strip().casefold() in ("hola", "hola mosi", "hola mundo"):
            return (f"[DEMO OFFLINE]\n\nHola. Soy {SHORT}.\n"
                    "Este motor local ofrece respuestas simuladas, no IA generativa real.\n"
                    "Usá /help para comandos o /scenario para escenarios guiados.")
        return ("[DEMO OFFLINE]\n\n"
                f"Hola desde Aurora. Este es el motor demostrativo local de {SHORT}.\n\n"
                "PROBÁ ESTOS ESCENARIOS GUIADOS:\n"
                "  /scenario programación       — Escribir y revisar código\n"
                "  /scenario análisis de logs   — Analizar logs ficticios\n"
                "  /scenario diagnóstico        — Diagnosticar sistema\n"
                "  /scenario proyectos          — Administrar proyectos\n"
                "  /scenario investigación      — Investigar y sintetizar\n"
                "  /scenario tareas             — Organizar tareas personales\n"
                "  /scenario ciberseguridad     — Hardening y defensa\n"
                "  /scenario documentos         — Analizar documentos\n"
                "  /scenario informes           — Elaborar informes\n\n"
                "COMANDOS ÚTILES:\n"
                "  /ayuda        — Lista completa\n"
                "  /estado       — Estado sistema\n"
                "  /modelos      — Ver modelos\n"
                "  /exportar     — Exportar chat\n"
                "  /nuevo        — Nueva sesión\n\n"
                "Escribí en lenguaje natural: MOSI detecta el tema y responde contextual.")


# --- Instancia global ---
_engine = DemoEngine()


def process_message(message: str, metrics_text: str, benchmark: str) -> tuple[str, dict | None]:
    """Función de compatibilidad para run_demo_v2.py"""
    return _engine.process(message, metrics_text, benchmark)


# Para compatibilidad con código existente
def command(message: str) -> str | None:
    """Compatible con demo_data.catalog.command"""
    parts = message.strip().casefold().removeprefix("/").split(maxsplit=1)
    word = parts[0] if parts else ""
    return next((k for k, v in COMMANDS.items() if word in (k, v)), None)


def reply(message: str, metrics: str, benchmark: str) -> str:
    """Compatible con demo_data.catalog.reply"""
    response, _ = _engine.process(message, metrics, benchmark)
    return response


# Constantes para compatibilidad
BANNER = "DEMO EDITION — OFFLINE — NO AI ENGINE"
PAGES = {k: v["title"] for k, v in GUIDED_SCENARIOS.items()}
EXAMPLES = {k: v["examples"][0] for k, v in GUIDED_SCENARIOS.items()}
SPECIALISTS = [("lina", "Lina", "Análisis de datos ficticios"),
               ("teo", "Teo", "Diagnóstico ilustrativo")]

def model_rows():
    return [{"name": "demo", "label": "OFFLINE · DEMO", "detail": "Motor demostrativo local"}]


class Catalog:
    def common(self):
        return [dict(title=k.capitalize(), category="Escenario", text=k) for k in GUIDED_SCENARIOS]

    def profiles(self):
        return [dict(label="Analista Aurora", description="Análisis ilustrativo", name="aurora")]

    def read_profile(self, name):
        return "Superprompt de ejemplo para Aurora." if name == "aurora" else ""
