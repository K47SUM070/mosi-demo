# MOSI ASSIST 4.0.1 PUBLIC RED GENESIS
**OPERACIÓN: RED GENESIS** — EDICIÓN K47SUM070

Estado y límites de la nueva entrega: [README](README.md#estado-de-esta-versión).
Los nombres 4.0 siguientes corresponden a la entrega anterior conservada.
Los paquetes 4.0.1 se identifican con `4.0.1-red-genesis` y solo se adjuntan
si pasan las pruebas nativas de su sistema.

Offline utiliza respuestas simuladas, no un modelo generativo.
PC INFO no transmite datos: revisar hostname, IP y MAC antes de compartir capturas.
Sin sensores se informa N/D y se reduce la animación a 4 FPS.

[English](README.md) · [Comandos](COMANDOS.md) · [Seguridad](SECURITY.md) · [Privacidad](PRIVACY.md) · [Licencia](LICENSE)

---

## DESCARGA RÁPIDA

### Windows x64 (Portable)
1. Descarga **MOSI-4.0-Windows-x64.zip** desde [GitHub Releases](https://github.com/K47SUM070/mosi-demo/releases)
2. Descomprime en cualquier carpeta (ej. `C:\MOSI-DEMO`)
3. Ejecuta `MOSI-DEMO.cmd` o `MOSI-DEMO.ps1`
4. ¡Listo! **No requiere instalar Python**

### Linux x86_64 (Portable)
1. Descarga **MOSI-4.0-Linux-x64.tar.gz** desde [GitHub Releases](https://github.com/K47SUM070/mosi-demo/releases)
2. Descomprime: `tar -xzf MOSI-4.0-Linux-x64.tar.gz`
3. Ejecuta: `./run-linux.sh`
4. ¡Listo! Incluye todas las dependencias Qt6

---

## VERIFICACIÓN DE INTEGRIDAD

Verifica la descarga con SHA256:
```bash
# Windows (PowerShell)
Get-FileHash MOSI-4.0-Windows-x64.zip -Algorithm SHA256

# Linux/macOS
sha256sum MOSI-4.0-Linux-x64.tar.gz
```
Compara con el archivo `SHA256SUMS.txt` incluido en la release.

---

## QUÉ ES MOSI ASSIST

MOSI ASSIST es un asistente de IA **local-first**, multiplataforma y enfocado en **privacidad**:

- **100% Offline por defecto** — Motor demostrativo local sin conexión a red
- **IA opcional** — NVIDIA NIM (con tu API Key) · OpenCode (solo descubrimiento de modelos)
- **Sin telemetría obligatoria** — Tú controlas qué sale de tu máquina
- **Vault de sesión** — Credenciales solo en memoria (RAM) durante la sesión
- **Guardian** — Autorización explícita **antes** de cada acción externa
- **Memoria/Conocimiento/Misiones** — SQLite local con FTS5, sin nube

> **IMPORTANTE**: El motor demostrativo (DEMO OFFLINE) **NO es una IA generativa real**. Es un simulador local con 9 escenarios guiados y respuestas contextuales predefinidas. Para IA real, configura NVIDIA NIM con tu API Key.

---

## CARACTERÍSTICAS PRINCIPALES

| Módulo | Descripción |
|--------|-------------|
| **Chat Terminal** | Interfaz tipo terminal con historial, búsqueda, exportación |
| **Modos Visuales** | Classic / Workspace / Command Center (Ctrl+1/2/3) |
| **Motor Demo Offline** | 9 escenarios guiados, 26 comandos, respuestas contextuales |
| **AI Connection Center** | Gestión de proveedores, modalidades, catálogos |
| **Secure Vault (Sesión)** | API Keys solo en memoria (RAM) durante la sesión |
| **Guardian Public** | Autorización por capacidad, alcance, riesgo, expiración |
| **Memoria** | Notas con categorías, tags, búsqueda full-text (FTS5) |
| **Knowledge Engine** | Importar documentos (MD/TXT/JSON/LOG), búsqueda textual |
| **Misiones** | CRUD completo, tareas, avances, exportación Markdown/JSON |
| **Superprompt Studio** | Editor estructurado 10 campos, plantillas persistentes |
| **Control Center** | Consola de comandos interna (F12) |

---

## PROVEEDORES DE IA SOPORTADOS

| Proveedor | Estado | Qué funciona | Requiere |
|-----------|--------|--------------|----------|
| **DEMO OFFLINE** | ✅ Funcional | Motor local completo (9 escenarios, 26 comandos) | Nada |
| **OpenCode** | 🔍 Solo descubrimiento | Listar modelos (13 free verificados) | CLI `opencode` instalado aparte |
| **NVIDIA NIM** | ✅ Inferencia | Chat con modelos NVIDIA (tu API Key) | API Key propia en Vault de sesión |
| OpenAI / Anthropic / Ollama | 🔒 Solo detección | No implementado | — |

### OpenCode — Solo Descubrimiento (Inference DESHABILITADA)
```
Modelos gratuitos verificados (13):
opencode/big-pickle
opencode/deepseek-v4.1-flash-free   ← Candidato de prueba
opencode/flint-40b-free
opencode/hy4-flash-free
opencode/iceman-free
opencode/mimo-v2.6-flash-free
opencode/muse-ember-1.1-free
opencode/nemotron-3.5-lightning-free
opencode/nemotron-3.5-super-vl-free
opencode/seaglass-alpha-free
opencode/subq-savant-1.4-free
opencode/tidepool-alpha-free
opencode/tinsel-alpha-free
```

> **⚠ LIMITACIÓN**: En PUBLIC PREVIEW 4.0, la **inferencia (chat) con OpenCode está DESHABILITADA**. El aislamiento `--standalone` no ha sido verificado independientemente. Solo funciona el **descubrimiento de modelos** (`opencode --standalone models`).
> 
> **Requisito**: Debes tener `opencode` instalado en tu sistema (`opencode --version` → v2.3.2+).
> 
> Para IA real usa: **DEMO OFFLINE** (local) o **NVIDIA NIM** (con tu API Key).

### NVIDIA NIM — Inferencia Completa (Tu API Key)
- Catálogo oficial: 33+ modelos en `https://integrate.api.nvidia.com/v1/models`
- **FREE ONLY**: Solo modelos con evidencia verificable de gratuidad vigente
- **MANUAL**: Modelos sin confirmar precio (bajo tu responsabilidad)
- Límites locales: 256 KB entrada, 4096 tokens salida

---

## MODALIDADES DE OPERACIÓN

| Modalidad | Comportamiento | Red | Guardian |
|-----------|----------------|-----|----------|
| **DEMO_OFFLINE** (default) | Solo motor local | ❌ Nunca | ❌ No requerido |
| **MANUAL** | Tú eliges proveedor/modelo | ✅ Bajo demanda | ✅ Por operación |
| **FREE_ONLY** | Solo modelos free verificados | ✅ Bajo demanda | ✅ Por operación |
| **AUTO** | ❌ Deshabilitado | — | — |
| **COUNCIL** | ❌ Deshabilitado | — | — |

---

## GUÍA PASO A PASO PARA PRINCIPIANTES (INCLUYE A MI HERMANO)

### 1. DESCARGAR
- Ve a **GitHub Releases**: https://github.com/K47SUM070/mosi-demo/releases
- Descarga el archivo para tu sistema:
  - **Windows**: `MOSI-4.0-Windows-x64.zip`
  - **Linux**: `MOSI-4.0-Linux-x64.tar.gz`
- También descarga `SHA256SUMS.txt` para verificar integridad

### 2. DESCOMPRIMIR
**Windows:**
- Click derecho en el ZIP → "Extraer todo..."
- Elige una carpeta (ej. `C:\MOSI-DEMO`)
- **No** lo pongas en `Program Files` (requiere admin)

**Linux:**
```bash
tar -xzf MOSI-4.0-Linux-x64.tar.gz
cd MOSI-4.0-Linux-x64
```

### 3. EJECUTAR EN WINDOWS
**Opción A — CMD (doble click):**
- Abre la carpeta descomprimida
- Doble click en `MOSI-DEMO.cmd`

**Opción B — PowerShell:**
- Click derecho en la carpeta → "Abrir en Terminal"
- Escribe: `.\MOSI-DEMO.ps1 --mode workspace --intro 2`

**Opción C — Desde otra carpeta:**
```cmd
"C:\MOSI-DEMO\MOSI-DEMO.cmd" --mode classic --intro 0
```

### 4. EJECUTAR EN LINUX
```bash
# Desde la carpeta descomprimida
./run-linux.sh --mode workspace --intro 2

# O directamente el ejecutable
./k47sum070 --mode classic --intro 0
```

### 5. PRIMER INICIO (Cinematic Boot)
- Verás una pantalla de carga de **7 segundos** (configurable con `--intro 0` a `--intro 15`)
- Verifica: Python, Qt, Tema, Catálogo, Métricas, Assets, Ventana
- Al terminar, se abre la ventana principal en modo **Workspace**

### 6. MODO OFFLINE (Por defecto — YA FUNCIONA)
- **Sin internet**: Todo funciona localmente
- Prueba comandos: `/ayuda`, `/estado`, `/modelos`
- Prueba escenarios: `/escenario programación`, `/escenario diagnóstico`
- Escribe en lenguaje natural: "escribe una función python para fibonacci"

### 7. COMANDOS REALES (Escritura natural + /comandos)
| Comando | Alias | Qué hace |
|---------|-------|----------|
| `/ayuda` | `/help` | Lista todos los comandos |
| `/acerca` | `/about` | Info de versión |
| `/estado` | `/status` | Estado del sistema + métricas |
| `/modelos` | `/models` | Modelos disponibles |
| `/especialistas` | `/specialists` | Ver especialistas locales |
| `/equipo` | `/hardware` | Info CPU/RAM/Disco/Temp |
| `/memoria` | `/memory` | Acceso a notas (panel Memoria) |
| `/conocimiento` | `/knowledge` | Documentos importados |
| `/misiones` | `/missions` | Gestión de misiones |
| `/guardian` | `/guardian` | Panel de autorizaciones |
| `/herramientas` | `/tools` | Herramientas locales seguras |
| `/logs` | `/logs` | Logs de telemetría |
| `/rendimiento` | `/benchmark` | Benchmark de arranque |
| `/configuracion` | `/settings` | Configuración QSettings |
| `/tema` | `/theme` | Temas: Classic/Workspace/Command |
| `/nuevo` | `/new` | Nueva sesión (limpia chat) |
| `/exportar` | `/export` | Exportar conversación |
| `/limpiar` | `/clear` | Limpiar historial visual |
| `/salir` | `/exit` | Cerrar MOSI |
| `/escenario <nombre>` | `/scenario` | Iniciar escenario guiado |
| `/guia <tema>` | `/guide` | Ver guía de escenario |

**Ejemplos de escritura natural (motor demo):**
```
escribe una función python para parsear JSON seguro
analiza estos logs de error de base de datos
diagnostica por qué el CPU está al 90%
crea un plan para migración a PostgreSQL
resume este documento técnico en 5 puntos
organiza mis tareas: revisar PR, escribir tests, actualizar deps
```

### 8. CONFIGURAR NVIDIA (Tu API Key — Para IA Real)
1. Consigue tu API Key en https://integrate.api.nvidia.com
2. Abre **VAULT** (sidebar) → Click **DESBLOQUEAR VAULT DE SESIÓN**
3. Introduce contraseña de sesión (mín. 8 chars) → **DESBLOQUEAR**
4. Click **AÑADIR API KEY** → Proveedor: `nvidia` → Pega tu API Key → **Guardar**
5. Ve a **MODELOS IA** (Ctrl+2) → Proveedor **NVIDIA NIM** → **DESCUBRIR**
6. Autoriza en Guardian → Verás catálogo NVIDIA
7. **Importante**: Los modelos NVIDIA NO tienen gratuidad confirmada por defecto
8. Para usar **FREE_ONLY**: registra **EVIDENCIA DE GRATUIDAD** (botón en AI Center) con prueba de cuota gratuita vigente
9. Cambia modalidad a **FREE_ONLY** → Solo modelos con evidencia pasarán

> **Sin evidencia = bloqueado en FREE_ONLY**. Usa **MANUAL** si aceptas posible costo.

### 9. OPENCODE (Solo Descubrimiento — Inference Deshabilitada)
1. **Requisito previo**: Instala OpenCode en tu sistema (https://opencode.ai)
   - Verifica: `opencode --version` → debe ser v2.3.2+
2. Abre **MODELOS IA** (Ctrl+2) → Proveedor **OpenCode** → **DESCUBRIR**
3. Autoriza en Guardian → Verás 102 modelos, 13 marcados **FREE**
4. **Inference (chat) NO disponible en PUBLIC PREVIEW 4.0**
5. Usa esta info para saber qué modelos free existen

### 10. VAULT DE SESIÓN (Solo Memoria RAM)
- **Qué guarda**: Solo tus API Keys durante la sesión actual
- **Cifrado**: Fernet (AES-128-CBC + HMAC-SHA256) + PBKDF2 (600,000 iteraciones)
- **Dónde**: **SOLO EN MEMORIA (RAM)** — No hay archivo `vault.enc` en disco
- **Autobloqueo**: 5 min por defecto (configurable en panel VAULT)
- **Al cerrar MOSI**: Se borra todo automáticamente
- **Nunca** se envían claves a proveedores automáticamente
- **Nunca** se guardan en prompts, notas, chats, ni logs

### 11. GUARDIAN (Autorización Externa)
- **Antes de cada acción externa**: Pide tu autorización explícita
- **Muestra**: Proveedor, modelo, destino, payload completo, modalidad, límites
- **Capacidades**: Un solo uso, ligadas a UUID, expiran, revocables
- **Registro**: Solo metadatos (nunca payload ni claves) en `guardian_audit.db`
- **Revocar**: Click "REVOCAR PERMISOS" en AI Center → nuevas acciones piden autorización

### 12. EXPORTAR DIAGNÓSTICOS (Para reportar problemas SIN secretos)
1. **Chat**: Click derecho en mensaje → "Exportar" → Guarda `.md` o `.json`
2. **Historial completo**: MODELOS IA → "Historial local" → Exportar sesión
3. **Diagnóstico conexión**: MODELOS IA → "Diagnóstico" → Copia reporte
4. **Vault**: Panel VAULT → "Exportar diagnóstico" (solo metadatos, sin claves)
5. **Guardian**: Panel GUARDIAN → "Exportar auditoría" (solo metadatos)
6. **Sistema**: `/estado` o `/rendimiento` → Copia salida

**Nunca** incluas: API Keys, passwords, recovery keys, prompts privados, headers HTTP.

### 13. CERRAR MOSI
- **Menú**: Click en "X" de la ventana
- **Comando**: `/salir` o `/exit` en el chat
- **Atajo**: `Ctrl+Q` (si configurado)
- **Al cerrar**: Guarda geometría, layout, borrador, especialista, misión activa
- **Vault**: Se bloquea y borra credenciales de memoria automáticamente
- **Guardian**: Permisos de sesión se limpian

---

## ALMACENAMIENTO DE DATOS (Solo SQLite + QSettings)

| Plataforma | Directorio |
|------------|------------|
| Linux | `~/.local/share/mosi-public-demo/` |
| Windows | `%LOCALAPPDATA%\mosi-public-demo\` |

Contiene:
- `mosi_public_demo.db` — SQLite (memoria, conocimiento, misiones, chats opt-in)
- `guardian_audit.db` — Registro de autorizaciones (solo metadatos)
- `settings.ini` — QSettings (preferencias UI, geometría, layout)

**NO hay**: `vault.enc` (vault persistente deshabilitado), credenciales en disco, datos personales del desarrollador.

---

## REQUISITOS MÍNIMOS

| Componente | Windows | Linux |
|------------|---------|-------|
| OS | Windows 10/11 x64 | Ubuntu 20.04+, Debian 11+, Fedora 35+, Arch |
| RAM | 2 GB | 2 GB |
| Disco | 500 MB | 500 MB |
| GPU | Cualquier (software rasterizer) | Mesa / NVIDIA / AMD |
| Red | Opcional (solo para IA externa) | Opcional |
| **OpenCode (opcional)** | Instalar desde opencode.ai | Instalar desde opencode.ai |

---

## COMPILACIÓN DESDE FUENTE

```bash
# Clonar
git clone https://github.com/K47SUM070/mosi-demo.git
cd mosi-demo

# Entorno virtual (recomendado)
python3 -m venv .venv
source .venv/bin/activate  # Linux
.venv\Scripts\activate     # Windows

# Dependencias
pip install -r requirements.txt

# Ejecutar
python run_demo_v2.py --mode workspace --intro 2

# Tests
python -m unittest discover -s tests -v
```

### Compilar ejecutable (PyInstaller)
```bash
pip install pyinstaller==6.10.0
python -m PyInstaller --clean MOSI-DEMO.spec
# Ejecutable en ./dist/k47sum070(.exe)
```

---

## ESTRUCTURA DEL PROYECTO

```
mosi-demo/
├── run_demo_v2.py          # Punto de entrada principal
├── MOSI-DEMO.spec          # Configuración PyInstaller
├── requirements.txt        # PyQt6, aiohttp, psutil, cryptography
├── providers/              # Proveedores de IA (demo, opencode, nvidia, ...)
├── mosi_control/           # Control Center (comandos internos)
├── mosi_data/              # Base de datos SQLite + FTS5
├── mosi_security/          # Vault (sesión) + Guardian
├── mosi_perf/              # Métricas de rendimiento
├── platforms/              # Métricas multiplataforma (psutil)
├── ui3/                    # Interfaz PyQt6 (widgets, paneles, temas)
├── demo_data/              # Motor demostrativo offline
├── docs/                   # Documentación técnica pública
├── tests/                  # Suite de pruebas unitarias e integración
├── .github/workflows/      # CI/CD: build-release.yml
└── LEEME.md, COMANDOS.md, SECURITY.md, PRIVACY.md, CHANGELOG.md, LICENSE
```

---

## ENLACES

- **Repositorio**: https://github.com/K47SUM070/mosi-demo
- **Releases**: https://github.com/K47SUM070/mosi-demo/releases
- **Issues**: https://github.com/K47SUM070/mosi-demo/issues
- **Seguridad**: Ver [SECURITY.md](SECURITY.md) y [PRIVACY.md](PRIVACY.md)

---

## LICENCIA

Ver [LICENSE](LICENSE) y [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

---

**MOSI ASSIST 4.0 PUBLIC PREVIEW**  
EDICIÓN K47SUM070  
*Tus modelos. Tu conocimiento. Tu inteligencia.*  
**Cooperación sobre competición.**

### Icono K47SUM070
Windows: abrir `k47sum070.exe` desde el paquete extraído.
Linux: ejecutar `./run-linux.sh`; opcionalmente `./install-shortcut.sh` desde el paquete extraído para añadir un acceso al menú del usuario. No requiere sudo.
