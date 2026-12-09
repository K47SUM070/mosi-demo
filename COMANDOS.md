# COMANDOS MOSI ASSIST 4.0 — REGISTRO REAL (PUBLIC PREVIEW)

> **Generado automáticamente desde `demo_data/engine.py:COMMANDS` y `demo_data/catalog.py:COMMANDS`**
> **Fecha:** 2026-12-09 | **Versión:** 4.0 PUBLIC PREVIEW

---

## TABLA COMPLETA DE COMANDOS

| Comando | Alias (ES) | Categoría | Descripción | Implementado |
|---------|------------|-----------|-------------|--------------|
| `/help` | `/ayuda` | Navegación | Lista completa de comandos con aliases | ✅ |
| `/about` | `/acerca` | Info | Información de versión, edición, modo | ✅ |
| `/status` | `/estado` | Estado | Estado del sistema + métricas + benchmark | ✅ |
| `/models` | `/modelos` | IA | Modelos disponibles (demo + conectados) | ✅ |
| `/connect` | `/conectar` | IA | Simulación conexión (demo) / AI Center (real) | ✅ |
| `/disconnect` | `/desconectar` | IA | Simulación desconexión (demo) | ✅ |
| `/specialists` | `/especialistas` | Especialistas | Lista especialistas locales (Lina, Teo) | ✅ |
| `/hardware` | `/equipo` | Sistema | Info hardware directa (CPU, RAM, Disco, Temp) | ✅ |
| `/memory` | `/memoria` | Memoria | Acceso a notas locales (SQLite + FTS5) | ✅ |
| `/knowledge` | `/conocimiento` | Knowledge | Documentos importados, búsqueda FTS5 | ✅ |
| `/missions` | `/misiones` | Misiones | CRUD misiones, tareas, avances, export | ✅ |
| `/guardian` | `/guardian` | Guardian | Panel autorizaciones, políticas, auditoría | ✅ |
| `/tools` | `/herramientas` | Herramientas | Herramientas locales seguras (SHA256, logs, etc.) | ✅ |
| `/logs` | `/logs` | Logs | Telemetría sistema, logs aplicación | ✅ |
| `/benchmark` | `/rendimiento` | Rendimiento | Benchmark de arranque y operación | ✅ |
| `/settings` | `/configuracion` | Config | QSettings: tema, fuente, modo, privacidad | ✅ |
| `/theme` | `/tema` | Temas | Cambio visual: CLASSIC/WORKSPACE/COMMAND | ✅ |
| `/new` | `/nuevo` | Sesión | Nueva sesión, limpia historial | ✅ |
| `/export` | `/exportar` | Export | Exportar conversación (MD/JSON) | ✅ |
| `/clear` | `/limpiar` | Sesión | Limpiar historial visual (no borra BD) | ✅ |
| `/exit` | `/salir` | Sesión | Cerrar MOSI completamente | ✅ |
| `/scenario` | `/escenario` | Demo | Iniciar escenario guiado (9 disponibles) | ✅ |
| `/guide` | `/guia` | Demo | Ver guía completa de un escenario | ✅ |
| `/note` | `/nota` | Memoria | Crear nota (funcionalidad completa en UI) | ✅ |
| `/notes` | `/notas` | Memoria | Listar notas (funcionalidad completa en UI) | ✅ |
| `/import` | `/importar` | Knowledge | Importar documentos (funcionalidad completa en UI) | ✅ |
| `/provider` | `/proveedor` | IA | Gestión proveedores (AI Connection Center) | ✅ |

---

## COMANDOS DE NAVEGACIÓN Y AYUDA

### `/ayuda` · `/help`
```
COMANDOS DISPONIBLES:
/help · /ayuda
/about · /acerca
/status · /estado
/models · /modelos
/connect · /conectar
/disconnect · /desconectar
/specialists · /especialistas
/hardware · /equipo
/memory · /memoria
/knowledge · /conocimiento
/missions · /misiones
/guardian · /guardian
/tools · /herramientas
/logs · /logs
/benchmark · /rendimiento
/settings · /configuracion
/theme · /tema
/new · /nuevo
/export · /exportar
/clear · /limpiar
/exit · /salir
/scenario · /escenario
/guide · /guia
/note · /nota
/notes · /notas
/import · /importar
/provider · /proveedor
```
**Uso:** Escribe `/ayuda` o `/help` en cualquier momento.

### `/acerca` · `/about`
```
MOSI ASSIST 4.0 PUBLIC PREVIEW © 2026 · UNIVERSAL INTELLIGENCE · K47SUM070
Cooperation over competition.
Modo: DEMO OFFLINE — Sin motor de IA real.
Tus modelos. Tu conocimiento. Tu inteligencia.
```

### `/estado` · `/status`
Muestra: Banner + métricas actuales (CPU, RAM, Disco, Temp) + benchmark de arranque.

---

## COMANDOS DE IA Y PROVEEDORES

### `/modelos` · `/models`
**En DEMO OFFLINE:**
```
MODELOS DISPONIBLES (DEMO):
• OFFLINE · DEMO — Motor demostrativo local
• Conectá proveedores reales en MODELOS IA (Ctrl+2)
```

**Con proveedores conectados:** Lista modelos de cada proveedor con proveedor, ID, estado de costo.

### `/conectar` · `/connect` · `/desconectar` · `/disconnect`
En demo: simulación. En versión real: abre AI Connection Center.

### `/proveedor` · `/provider`
Abre AI Connection Center (pestaña MODELOS IA).

---

## ESPECIALISTAS LOCALES

### `/especialistas` · `/specialists`
```
ESPECIALISTAS LOCALES:
• Lina — Análisis de datos ficticios
• Teo — Diagnóstico ilustrativo
• Más especialistas en desarrollo
```
**Cambio:** Click en inspector o `/specialists` → selecciona.

---

## SISTEMA Y HARDWARE

### `/equipo` · `/hardware`
Lectura directa de sensores (psutil):
```
HARDWARE (LECTURA DIRECTA):
CPU: 12.5% | RAM: 45.2% (3.2/7.1 GB) | Disco: 62% (120/194 GB) | Temp: 52°C
```
Valores no disponibles muestran `N/D`.

### `/rendimiento` · `/benchmark`
Muestra el benchmark de arranque guardado al inicio:
```
Construcción de ventana: 1247.3 ms.
Python 3.12.3 | Linux-6.8.0 | Qt 6.6.2 | Tema aplicado | Catálogo OK | Métricas OK | Assets OK
```

---

## MEMORIA, CONOCIMIENTO, MISIONES

> **Nota**: Funcionalidad completa (CRUD, búsqueda, import/export) disponible en paneles UI correspondientes.
> Los comandos `/nota`, `/notas`, `/importar` muestran mensajes informativos en demo.

### `/memoria` · `/memory`
```
MEMORIA LOCAL:
• Funcionalidad completa en panel MEMORIA (sidebar)
• SQLite con FTS5 para búsqueda full-text
• Crear/editar/eliminar/buscar/exportar/importar
```

### `/conocimiento` · `/knowledge`
```
KNOWLEDGE ENGINE:
• Importar Markdown/TXT/LOG/JSON/CSV
• Búsqueda textual FTS5
• Metadatos y organización
```

### `/misiones` · `/missions`
```
MISIONES Y ENCOMIENDAS:
• CRUD completo en panel MISIONES
• Estados: PENDIENTE→PLANIFICADA→EN CURSO→REVISIÓN→COMPLETADA
• Avances, archivado, export Markdown/JSON
```

---

## GUARDIAN Y HERRAMIENTAS

### `/guardian` · `/guardian`
```
GUARDIAN PÚBLICO:
• Autorización antes de acción externa
• Alcance limitado, registro sin secretos
• Panel GUARDIAN: políticas, permisos, auditoría
```

### `/herramientas` · `/tools`
```
HERRAMIENTAS LOCALES SEGURAS:
• Info sistema (CPU, RAM, Disco, Temp)
• SHA-256 archivos
• Inspección TXT/MD
• Análisis logs básicos
• Exportación informes
• Sin ejecución arbitraria ni red
```

### `/logs` · `/logs`
```
LOGS LOCALES:
• Telemetría sistema (psutil)
• Logs de aplicación en ~/.local/share/mosi-public-demo/logs/
• Análisis básico patrones/anomalías
```

---

## CONFIGURACIÓN Y TEMAS

### `/configuracion` · `/settings`
```
CONFIGURACIÓN (QSettings):
• Tema, fuente, modo visual
• Duración intro, layout paneles
• Animaciones, idioma, directorio export
• Modalidad IA, privacidad, autorizaciones
```

### `/tema` · `/theme`
```
TEMAS DISPONIBLES:
• CLASSIC — Terminal original (rojo/negro)
• WORKSPACE — Modo por defecto
• COMMAND CENTER — Operaciones completas
Cambio: Ctrl+1/2/3 o selector barra superior
```

---

## GESTIÓN DE SESIÓN

### `/nuevo` · `/new`
```
✅ Nueva sesión iniciada. Historial limpiado.
```
Limpia chat, nuevo `session_id` en BD.

### `/exportar` · `/export`
```
Exportar conversación: Ctrl+E o menú contextual en chat.
```
En UI: Click derecho en mensaje → Exportar → `.md` o `.json`.

### `/limpiar` · `/clear`
```
✅ Historial limpiado. Usá /nuevo para reiniciar sesión.
```
Solo limpia visual, no borra BD.

### `/salir` · `/exit`
```
👋 Cerrando MOSI ASSIST 4.0 PUBLIC PREVIEW. ¡Hasta la próxima!
```
Guarda geometría, layout, borrador, especialista, misión. Bloquea Vault. Limpia Guardian.

---

## ESCENARIOS GUIADOS (Motor Demo)

### `/escenario <nombre>` · `/scenario <name>`
Inicia escenario interactivo paso a paso.

**Escenarios disponibles:**
| Nombre | Título | Descripción |
|--------|--------|-------------|
| `programación` | Desarrollo de código | Escribir, revisar, depurar, testear, refactorizar |
| `análisis de logs` | Análisis de logs ficticios | Cargar, filtrar errores, contar eventos, detectar anomalías |
| `diagnóstico` | Diagnóstico del sistema | CPU, RAM, Disco, Red, temperatura |
| `proyectos` | Administración de proyectos | Plan, tareas, recursos, seguimiento, dashboard |
| `investigación` | Investigación documental | Resumir, comparar, extraer datos, generar informe |
| `tareas` | Organización tareas personales | Capturar, organizar, planificar, revisar semanal |
| `ciberseguridad` | Ciberseguridad defensiva | Escanear, auditar SSH, detectar fuerza bruta, respuesta incidente |
| `documentos` | Análisis documental | Clasificar, extraer entidades, buscar cláusulas, comparar versiones |
| `informes` | Elaboración de informes | Estructurar, rellenar, formatear, exportar PDF/MD |

**Ejemplo:**
```
/escenario programación
```
Luego sigue los pasos sugeridos escribiendo en lenguaje natural.

### `/guia <tema>` · `/guide <topic>`
Muestra guía completa con todos los pasos y ejemplos del escenario.

---

## ESCRITURA NATURAL (Sin comando `/`)

El motor demo detecta temas automáticamente:

| Tema | Palabras clave | Respuesta ejemplo |
|------|----------------|-------------------|
| programación | código, función, python, javascript, debug, test, refactor | Código Python con Fibonacci, SHA256, patrón async |
| análisis de logs | log, error, warning, exception, stack trace, servidor | Análisis muestra: líneas, errores, top error, IP, pico |
| diagnóstico | lento, cpu, memoria, ram, disco, temperatura, proceso | Diagnóstico simulado: procesos, RAM, disco, temp |
| proyectos | proyecto, plan, tarea, hito, sprint, roadmap, entregable | Plantilla plan markdown con fases, riesgos, recursos |
| investigación | investigar, comparar, resumir, analizar, paper, estudio | Metodología 5 pasos: pregunta, fuentes, síntesis, gaps, conclusiones |
| tareas | tarea, todo, pendiente, gtd, productividad, organizar | Método GTD simplificado: capturar, clarificar, organizar, reflexionar, ejecutar |
| ciberseguridad | seguridad, hardening, firewall, ssh, puerto, vulnerabilidad | Checklist hardening Linux: usuario, SSH, firewall, updates, auditd, fail2ban, logrotate, backup |
| documentos | documento, contrato, cláusula, legal, pdf, entidad, fecha | Pasos: importar, extraer fechas/montos, resumir cláusulas, comparar |
| informes | informe, reporte, post-mortem, incidente, ejecutivo | Estructura estándar: resumen, contexto, metodología, hallazgos, evidencia, causa raíz, impacto, acciones, lecciones, anexos |

**Ejemplos:**
```
escribe una función python para parsear JSON seguro
analiza estos logs de error de base de datos
diagnostica por qué el CPU está al 90%
crea un plan para migración a PostgreSQL
resume este documento técnico en 5 puntos
organiza mis tareas: revisar PR, escribir tests, actualizar deps
```

---

## ATACOS DE TECLADO (SHORTCUTS)

| Atajo | Acción |
|-------|--------|
| `Enter` | Enviar mensaje |
| `Ctrl+Enter` | Enviar mensaje |
| `Shift+Enter` | Nueva línea en compositor |
| `Ctrl+1` | Modo CLASSIC |
| `Ctrl+2` | Modo WORKSPACE |
| `Ctrl+3` | Modo COMMAND CENTER |
| `Ctrl+B` | Colapsar/expandir sidebar |
| `Ctrl+I` | Colapsar/expandir inspector |
| `F11` | Pantalla completa |
| `F12` | Abrir/cerrar Control Center |
| `Ctrl+E` | Exportar conversación (en chat) |
| `Ctrl+L` | Limpiar chat (en chat) |
| `↑/↓` | Historial compositor (en compositor) |

---

## MODALIDADES IA (Selector barra superior)

| Modalidad | Tecla | Comportamiento |
|-----------|-------|----------------|
| `DEMO_OFFLINE` | — | Solo motor local (default) |
| `MANUAL` | — | Tú eliges proveedor/modelo; Guardian autoriza cada envío |
| `FREE_ONLY` | — | Solo modelos con gratuidad verificada; bloquea desconocidos |
| `AUTO` | — | ❌ Deshabilitado |
| `COUNCIL` | — | ❌ Deshabilitado |

**Cambio:** Click en chip de conectividad (barra superior) → selecciona modalidad.

---

## FLUJO TÍPICO: PRIMERA VEZ CON IA REAL

### NVIDIA (Tu API Key, requiere evidencia gratis para FREE_ONLY)
```
1. Ctrl+2 → MODELOS IA
2. VAULT (sidebar) → DESBLOQUEAR VAULT DE SESIÓN → contraseña
3. VAULT → AÑADIR API KEY → nvidia → pega tu API Key
4. MODELOS IA → NVIDIA NIM → DESCUBRIR
5. Guardian: AUTORIZAR (descubrimiento)
6. Selecciona modelo → AI Center: REGISTRAR EVIDENCIA GRATUIDAD (si gratis)
7. Barra superior: Modalidad → FREE_ONLY (solo con evidencia) o MANUAL
8. Chatea normalmente
```

### OpenCode (Solo Descubrimiento — Inference DESHABILITADA en 4.0)
```
1. Requisito: Instala OpenCode en tu sistema (https://opencode.ai)
2. Verifica: opencode --version → v2.3.2+
3. Ctrl+2 → MODELOS IA → OpenCode → DESCUBRIR
4. Guardian: AUTORIZAR (descubrimiento)
5. Verás 13 modelos FREE (ej. opencode/deepseek-v4.1-flash-free)
6. ⚠ INFERENCIA DESHABILITADA en PUBLIC PREVIEW 4.0
   (aislamiento --standalone no verificado independientemente)
```

---

## NOTAS IMPORTANTES

1. **Comandos con argumentos**: `/escenario programación`, `/guia diagnóstico`
2. **Case-insensitive**: `/AYUDA`, `/Ayuda`, `/ayuda` funcionan igual
3. **Aliases en español**: Todos los comandos principales tienen alias ES
4. **Sin comandos inventados**: Esta lista refleja el registro real en `demo_data/engine.py`
5. **UI completa**: Memoria, Knowledge, Misiones, Vault, Guardian tienen paneles gráficos completos
6. **Control Center (F12)**: Consola interna con comandos de sistema
7. **Motor Demo ≠ IA Real**: El motor OFFLINE es un simulador local con respuestas predefinidas
8. **OpenCode**: Requiere instalación independiente (`opencode` CLI). Solo descubrimiento disponible.
9. **NVIDIA**: Requiere tu API Key propia. FREE ONLY = evidencia obligatoria.

---

**MOSI ASSIST 4.0 PUBLIC PREVIEW**  
*Your models. Your knowledge. Your intelligence.*  
**Cooperation over competition.**